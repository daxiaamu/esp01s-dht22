"""Exercise the complete offline workflow with a fake board, never open a USB port."""
import base64, hashlib, json, sys, tempfile, unittest
from segno.helpers import make_wifi_data
from pathlib import Path
from unittest.mock import patch, Mock
import worker as w
from image import provision,new_keys,validate
MAC=bytes.fromhex("0200aacce502")
if len(sys.argv)>1:
    w.PACKAGE=Path(sys.argv.pop(1)).resolve()

class FlashTests(unittest.TestCase):
    def test_identities(self):
        a,b=new_keys(),new_keys()
        fw,ssid,name=provision(w.PACKAGE,MAC,a)
        self.assertTrue(ssid.endswith('E502') and name.endswith('e502'))
        self.assertIn(a["web"].encode(),fw)
        self.assertEqual(set(a),{"web","ha"})
        self.assertIn(base64.b64decode(a["ha"]),fw)
        self.assertNotEqual(fw,provision(w.PACKAGE,MAC,b)[0])
        self.assertEqual(fw,provision(w.PACKAGE,MAC,a)[0])
        damaged=bytearray(fw);damaged[20000]^=1
        with self.assertRaises(ValueError):validate(damaged)

    def test_open_ap_upgrade(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)
            keys=new_keys()
            legacy=dict(keys,setup="obsolete-password")
            cfg=folder/"keys.json"
            cfg.write_text(json.dumps(legacy),encoding="utf8")
            with patch.object(w,"make_wifi",wraps=w.make_wifi) as qr:
                fw,ssid=w.setup_files(folder,MAC)
            self.assertEqual(fw,provision(w.PACKAGE,MAC,keys)[0])
            self.assertEqual(json.loads(cfg.read_text(encoding="utf8")),legacy)
            self.assertNotIn(legacy["setup"].encode(),fw)
            self.assertEqual(make_wifi_data(**qr.call_args.kwargs),f"WIFI:T:nopass;S:{ssid};;")
            self.assertTrue((folder/"wifi.png").is_file())
            guide=(folder/"连接说明.txt").read_text(encoding="utf-8-sig")
            self.assertIn("无需密码",guide)
            self.assertNotIn(legacy["setup"],guide)
            self.assertIn(keys["web"],guide)
            self.assertIn(keys["ha"],guide)

    def test_reject(self):
        for bad in ("id","chip","size"):
            with patch.object(w,"devices",return_value={"COM1":"CH340"}),patch.object(w,"RetryPort") as serial,patch.object(w,"ESP8266ROM") as cls,patch.object(w.esptool,"run_stub") as stub:
                chip=cls.return_value
                chip.MAGIC_VALUE=1
                chip.read_reg.return_value=0 if bad=="id" else 1
                chip.get_chip_description.return_value="ESP32" if bad=="chip" else "ESP8266EX"
                chip.flash_id.return_value=0x164068 if bad=="size" else 0x144068
                with self.assertRaises(ValueError):w.connect("COM1")
                stub.assert_not_called()
                serial.return_value.close.assert_called_once()

    def test_steps(self):
        for case in ("normal","short","disk","badbackup","erase_error","dirty","unplugged","invalid","badboot","tail"):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                self.exercise(Path(td),case)

    def exercise(self,folder,case):
        fw,ssid=w.setup_files(folder,MAC)
        keys=(folder/"keys.json").read_bytes()
        stub=Mock(CHIP_NAME="ESP8266",IS_STUB=True)
        memory=bytearray(b"X"*w.SIZE)
        memory[:len(fw)]=fw  # reinstalling the very same version must also erase
        memory[0xfb000:0xfb008]=b"testwifi"
        old=bytes(memory)
        def read(offset,size,*args):
            if case=="short" and size==w.SIZE:return old[:-1]
            if case=="badboot" and size==4096:return bytes(size)
            return bytes(memory[offset:offset+size])
        def digest(offset,size):
            if case=="badbackup":return "0"*32
            return hashlib.md5(memory[offset:offset+size],usedforsecurity=False).hexdigest()
        def erase():
            self.assertEqual(next(folder.glob("backup-*.bin")).read_bytes(),old)
            if case=="erase_error":raise OSError()
            memory[:]=b"\xff"*w.SIZE
            if case=="dirty":memory[0xfb000]=0
        def program(chip,images,**kwargs):
            self.assertIs(chip,stub)
            self.assertEqual(images,[(0,fw)])
            self.assertEqual(memory,b"\xff"*w.SIZE)
            if case=="unplugged":raise OSError()
            memory[:len(fw)]=fw
            if case=="tail":memory[-1]=0
        stub.read_flash.side_effect=read
        stub.flash_md5sum.side_effect=digest
        stub.erase_flash.side_effect=erase
        with patch.object(w,"emit") as log,patch.object(w.esptool,"write_flash",side_effect=program) as write,patch.object(w.esptool,"verify_flash") as verify,patch.object(w.os,"fsync",side_effect=OSError() if case=="disk" else None):
            if case=="invalid":verify.side_effect=ValueError()
            if case=="normal":
                w.perform(stub,MAC,folder)
                log.assert_called_with("DONE",ssid,MAC.hex())
                stub.erase_flash.assert_called_once()
                write.assert_called_once()
                verify.assert_called_once_with(stub,[(0,fw)],flash_size="keep")
                self.assertEqual(memory,fw+b"\xff"*(w.SIZE-len(fw)))
                stub.hard_reset.assert_called_once()
            else:
                with self.assertRaises((ValueError,OSError)):w.perform(stub,MAC,folder)
                if case in ("short","disk","badbackup"):
                    stub.erase_flash.assert_not_called()
                    self.assertEqual(memory,old)
                if case in ("short","disk","badbackup","erase_error","dirty"):write.assert_not_called()
                if case=="unplugged":verify.assert_not_called()
                self.assertNotIn("DONE",[x.args[0] for x in log.call_args_list])
                stub.hard_reset.assert_not_called()
        self.assertEqual((folder/"keys.json").read_bytes(),keys)
if __name__=="__main__":unittest.main()
