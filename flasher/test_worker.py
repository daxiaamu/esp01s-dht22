"""Exercise the complete offline workflow with a fake board, never open a USB port."""
import base64, json, sys, tempfile, unittest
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
        for case in ("normal","short","unplugged","invalid"):
            with tempfile.TemporaryDirectory() as td,patch.object(w,"emit") as log,patch.object(w.esptool,"write_flash") as write,patch.object(w.esptool,"verify_flash") as verify:
                folder=Path(td)
                stub=Mock()
                fw,ssid=w.setup_files(folder,MAC)
                old=b'X'*(w.SIZE-1 if case=="short" else w.SIZE)
                stub.read_flash.side_effect=[old,fw[:4096]]
                if case=="unplugged":write.side_effect=OSError()
                if case=="invalid":verify.side_effect=ValueError()
                if case=="normal":
                    w.perform(stub,MAC,folder)
                    log.assert_called_with("DONE",ssid,MAC.hex())
                    self.assertEqual(next(folder.glob("backup-*.bin")).read_bytes(),old)
                    self.assertEqual(write.call_args.args[1],[(0,fw)])
                    self.assertEqual(verify.call_args.args[1],[(0,fw)])
                    stub.hard_reset.assert_called_once()
                    self.assertTrue((folder/"wifi.png").exists())
                else:
                    with self.assertRaises((ValueError,OSError)):w.perform(stub,MAC,folder)
                    if case=="short":write.assert_not_called()
                    if case=="unplugged":verify.assert_not_called()
                    self.assertNotIn("DONE",[x.args[0] for x in log.call_args_list])
                    stub.hard_reset.assert_not_called()
if __name__=="__main__":unittest.main()
