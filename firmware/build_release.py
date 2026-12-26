"""Build a neutral installer template independently of local/ and personal credentials."""
from prepare import ROOT, prepare
import base64, hashlib, json, os, re, shutil, subprocess as sp, sys, zipfile
from pathlib import Path
import yaml

folder=ROOT/"release-input"
prepare(folder,release=True)
cfg=yaml.safe_load((folder/"settings.yaml").read_text(encoding="utf8"))
keys=yaml.safe_load((folder/"secrets.yaml").read_text(encoding="utf8"))
node=cfg["node_name"].lower()
os.chdir(folder)
os.environ["PYTHONUTF8"]="1"
os.environ["PATH"]=str(Path(sys.executable).parent)+os.pathsep+os.environ["PATH"]
data_dir=Path(os.environ.get("ESPHOME_DATA_DIR",folder/".esphome")).resolve()
build=data_dir/"build"/node/".pioenvs"/node
if "--package-only" not in sys.argv:
    with open("compile.log","wb") as f:
        code=sp.call([sys.executable,"-m","esphome","compile","device.yaml"],stdout=f,stderr=sp.STDOUT)
    if code:
        if "Elf2BinException" not in Path("compile.log").read_text(encoding="utf8",errors="ignore"):
            sys.exit("See release-input/compile.log")
        # Re-run only the ESP8266 binary packager with a local eboot path on Windows.
        text=(build/"build.ninja").read_text(encoding="utf8")
        m=re.search(r'--eboot "([^"]+)"',text)
        shutil.copyfile(m[1],build/"eboot.elf")
        rule=re.search(r'(?m)^rule elf2bin\n(?:  [^\n]+\n)+',text)[0]
        py=re.search(r'(?m)^python = .+$',text)[0]
        (build/"package.ninja").write_bytes((py+"\n"+rule.replace(m[0],"--eboot eboot.elf")+"\nbuild firmware.bin: elf2bin firmware.elf\n").encode())
        sp.run(["ninja","-f","package.ninja","firmware.bin"],cwd=build,check=True)
fw=(build/"firmware.bin").read_bytes()
fields={"ssid":cfg["ssid"].encode(),"node":node.encode(),"setup":keys["setup_password"].encode(),
        "web":keys["web_password"].encode(),"ha":base64.b64decode(keys["ha_key"])}
if cfg["ssid"][-4:] in cfg["friendly_name"]:
    fields["friendly"]=cfg["friendly_name"].encode()
metadata={"sha256":hashlib.sha256(fw).hexdigest(),"fields":{}}
for k,raw in fields.items():
    if fw.count(raw)!=1: raise ValueError("Unexpected number of compiled values for "+k)
    metadata["fields"][k]=[fw.index(raw),len(raw)]
with zipfile.ZipFile("sensor.dat","w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("firmware",fw)
    z.writestr("layout.json",json.dumps(metadata))
print("Template ready",len(fw),node)
