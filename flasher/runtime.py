"""Assemble a private, isolated CPython runtime on Windows x64."""
import sys, shutil, zipfile, json
from pathlib import Path
from importlib.metadata import distribution
from pip._vendor.packaging.requirements import Requirement
from pip._vendor.packaging.utils import canonicalize_name
if sys.version_info[:2]!=(3,12) or sys.platform!='win32' or sys.maxsize<2**32:
    raise SystemExit("Use CPython 3.12 x64 on Windows")
root=Path(sys.base_prefix)
dest=Path(sys.argv[1]).resolve()
dest.mkdir(exist_ok=True,parents=True)
for name in ('python.exe','python312.dll','python3.dll','LICENSE.txt','vcruntime140.dll','vcruntime140_1.dll'):
    shutil.copy2(root/name,dest/name)
for f in (root/'DLLs').iterdir():
    if f.suffix.lower() in ('.pyd','.dll') and f.name.lower() not in ('_tkinter.pyd','tcl86t.dll','tk86t.dll'):
        shutil.copy2(f,dest/f.name)
with zipfile.ZipFile(dest/'python312.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for p in (root/'Lib').rglob('*.py'):
        rel=p.relative_to(root/'Lib')
        if set(rel.parts) & {'site-packages','test','tests','idlelib','tkinter','ensurepip','venv','turtledemo'}:
            continue
        archive.write(p,rel.as_posix())
queue=['esptool','segno']
packages={}
while queue:
    spec=Requirement(queue.pop())
    name=canonicalize_name(spec.name)
    if name in packages: continue
    dist=distribution(name)
    packages[name]=dist.version
    for req in dist.requires or []:
        dep=Requirement(req)
        if not dep.marker or any(dep.marker.evaluate({'extra':x}) for x in (spec.extras or {''})):
            queue.append(str(dep).split(';')[0])
    for f in dist.files or ():
        if f.is_absolute() or {'..','__pycache__','tests','test'} & set(f.parts) or f.name in ('direct_url.json','RECORD','INSTALLER','REQUESTED') or f.suffix=='.pyc':
            continue
        q=dest/'lib'/str(f)
        q.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(f.locate(),q)
(dest/'python312._pth').write_text("python312.zip\n.\nlib\n",encoding='ascii')
(dest/'packages.json').write_text(json.dumps(packages,indent=2),encoding='utf8')
print('Bundled',len(packages),'packages')
