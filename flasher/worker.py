"""USB worker for the Windows release. The GUI starts one operation per process."""
import contextlib, datetime, hashlib, io, json, os, re, sys, time
from pathlib import Path
import serial
from serial.tools.list_ports import comports
import esptool
from esptool.targets.esp8266 import ESP8266ROM
from segno.helpers import make_wifi
from image import provision, new_keys, need

HERE=Path(__file__).resolve().parent
DATA=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"esp01s-dht22"
PACKAGE=HERE/"sensor.dat"
SIZE=1024*1024
PORTS={(0x1a86,0x7523):"CH340", (0x1a86,0x5523):"CH341",
       (0x1a86,0x55d4):"CH9102", (0x10c4,0xea60):"CP210x", (0x0403,0x6001):"FT232"}
OUT=sys.stdout
def emit(*values):
    print("|".join(map(str,values)),file=OUT,flush=True)

def devices():
    return {p.device:PORTS[p.vid,p.pid] for p in comports()
            if (p.vid,p.pid) in PORTS and re.fullmatch(r"COM\d+",p.device)}

class RetryPort(serial.Serial):
    # Some CH340 versions intermittently reject a redundant baud rate change.
    def _reconfigure_port(self):
        if getattr(self,"configured",None)==self.baudrate:
            return
        for i in range(6):
            try:
                super()._reconfigure_port()
                self.configured=self.baudrate
                return
            except serial.SerialException as exc:
                if "Cannot configure port" not in str(exc) or i==5:
                    raise
                if i>=2 and sys.platform=="win32":
                    import ctypes as c
                    from serial import win32 as w
                    d=w.DCB()
                    d.DCBlength=c.sizeof(d)
                    if (w.GetCommState(self._port_handle,c.byref(d)) and
                        (d.BaudRate,d.ByteSize,d.Parity,d.StopBits)==(115200,8,0,0) and
                        not any([d.fOutxCtsFlow,d.fOutxDsrFlow,d.fInX,d.fOutX])):
                        self.configured=self.baudrate
                        return
                time.sleep(.12)

def connect(port):
    if port not in devices():
        raise ValueError("串口已变化，刷新列表后重新选择。")
    s=RetryPort(baudrate=115200,timeout=2.0)
    s.port=port
    s.rts=s.dtr=False
    try:
        s.open()
        chip=ESP8266ROM(s,115200)
        chip.connect(mode="default-reset",attempts=4)
        if chip.read_reg(chip.CHIP_DETECT_MAGIC_REG_ADDR)!=chip.MAGIC_VALUE or chip.get_chip_description()!="ESP8266EX":
            raise ValueError("不是 ESP8266EX，未写入。")
        chip.flash_spi_attach(0)
        if chip.flash_id()>>16!=0x14:
            raise ValueError("仅支持 1 MB Flash 的 ESP-01S，未写入。")
        mac=bytes(chip.read_mac())
        if len(mac)!=6 or mac in (bytes(6),b"\xff"*6):
            raise ValueError("无法识别模块编号，未写入。")
        stub=esptool.run_stub(chip)
        if not stub.IS_STUB:
            raise ValueError("未能启动 ESP8266 下载程序，未写入。")
        esptool.attach_flash(stub)
        return s,stub,mac
    except BaseException:
        s.close()
        raise

def setup_files(folder,mac):
    folder.mkdir(parents=True,exist_ok=True)
    cfg=folder/"keys.json"
    if not cfg.exists():
        with cfg.open("x",encoding="utf-8") as f:
            json.dump(new_keys(),f)
    keys=json.loads(cfg.read_text(encoding="utf-8"))
    fw,ssid,name=provision(PACKAGE,mac,keys)
    make_wifi(ssid=ssid,password=None,security="nopass").save(str(folder/"wifi.png"),scale=8,border=4)
    (folder/"连接说明.txt").write_text(
        f"温湿度传感器   {ssid}\n请勿共享本目录的密钥、二维码和备份文件。\n\n"
        f"配网热点  {ssid}（开放，直接连接，无需密码）\n配网页面  http://192.168.4.1/\n"
        "也可扫描同目录的 wifi.png。若手机记住了旧热点，请先忽略该网络再连接。\n"
        "请在可信环境中配网。保持连接，选择家中 2.4 GHz 网络，加密网络填写家庭 Wi-Fi 密码。\n"
        "每次使用本工具刷入都会清空旧配网信息。重新联网后热点自动关闭。\n\n"
        f"局域网面板  http://{name}.local/\n用户名  sensor\n网页密码  {keys['web']}\n"
        f"Home Assistant / ESPHome   {name}.local:6053\n加密密钥  {keys['ha']}\n"
        "若 .local 无法解析，请在路由器中查找设备 IP。\n",encoding="utf-8-sig")
    return fw,ssid

def matches_flash(stub,offset,data):
    # ESP8266 stub's built-in transfer checksum, not a security signature.
    return stub.flash_md5sum(offset,len(data)).lower()==hashlib.md5(data,usedforsecurity=False).hexdigest()

def perform(stub,mac,folder):
    fw,ssid=setup_files(folder,mac)
    emit("STEP",8,"芯片已核对，正在备份原固件…")
    def progress(n,length,_):
        emit("STEP",8+n*43//length,"正在备份原固件  %d%%"%(n*100//length))
    data=stub.read_flash(0,SIZE,progress)
    if len(data)!=SIZE:
        raise ValueError("备份不完整，未写入。")
    backup=folder/datetime.datetime.now().strftime("backup-%Y%m%d-%H%M%S-%f.bin")
    with backup.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if backup.read_bytes()!=data:
        raise ValueError("备份保存失败，未写入。")
    emit("STEP",52,"正在核对备份与芯片内容…")
    if not matches_flash(stub,0,data):
        raise ValueError("备份与芯片不一致，未擦除设备。")
    # Preferences live outside the binary. A normal write leaves them intact.
    emit("STEP",55,"备份已核对，正在全片擦除旧固件和 Wi-Fi 设置…")
    try:
        esptool.erase_flash(stub)
        if not matches_flash(stub,0,b'\xff'*SIZE):
            raise ValueError("全片擦除校验失败，未写入新固件。请重新刷写。")
        emit("STEP",65,"全片擦除已验证，正在写入固件，请勿拔出…")
        esptool.write_flash(stub,[(0,fw)],flash_size="keep",compress=True,no_progress=True)
        emit("STEP",90,"正在校验固件和剩余空间…")
        esptool.verify_flash(stub,[(0,fw)],flash_size="keep")
        if stub.read_flash(0,4096)!=fw[:4096]:
            raise ValueError("引导区回读不一致，请重新刷写。")
        if not matches_flash(stub,len(fw),b'\xff'*(SIZE-len(fw))):
            raise ValueError("固件以外的空间未清空，请重新刷写。")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("擦除或写入未完成，原备份已保留。请重新进入下载模式再刷。") from exc
    try:
        stub.hard_reset()
    except Exception:
        pass
    emit("DONE",ssid,mac.hex())

def main(args):
    if args==["ports"]:
        for port,kind in sorted(devices().items()):
            emit("PORT",port,kind)
    elif args==["check"]:
        provision(PACKAGE,bytes.fromhex("02000000a123"),new_keys())
        from esptool.loader import StubFlasher
        StubFlasher(ESP8266ROM)
        emit("OK","template")
    elif len(args)==2 and args[0]=="write":
        emit("STEP",2,"正在连接 ESP-01S 并核对芯片…")
        s,stub,mac=connect(args[1])
        try:
            perform(stub,mac,DATA/mac.hex())
        finally:
            s.close()
    else:
        raise ValueError("参数错误。")

if __name__=="__main__":
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            main(sys.argv[1:])
    except (ValueError,FileNotFoundError,PermissionError) as e:
        emit("ERROR",str(e).replace("|"," ")[:170])
        sys.exit(1)
    except Exception as e:
        emit("ERROR","操作失败（%s），检查模块方向、下载模式、驱动或串口占用。"%type(e).__name__)
        sys.exit(1)

