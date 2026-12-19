from pathlib import Path
import sys,os,shutil,json,subprocess as sp
root=Path.cwd()
mac=root/'mac'
sys.path.insert(0,str(mac))
from adapt import adapt,seal
stage=root/'stage'
adapt(stage)
dist=root/'dist'
dist.mkdir()
def qa(folder):
    p=folder/'program'
    py=p/'runtime/python/bin/python3.11'
    sp.run([py,'-I','-B','-u',p/'launch.py','--check'],cwd=p,check=True)
    sp.run([py,'-I','-B','-u',mac/'ui.py',dist],cwd=p,check=True)
    print('PASS UI, ImageJ, CZI and six modules',flush=True)
# The distribution needs neither build headers nor upstream test fixtures.
lib=stage/'program/runtime/packages'
for q in sorted(lib.rglob('tests'),reverse=True):
    if q.is_dir() and not q.is_symlink() and not any(x.suffix in ('.dylib','.so') for x in q.rglob('*')):shutil.rmtree(q)
for q in [lib/'pyarrow/include',lib/'pydeck/nbextension',lib/'pydeck/labextension',lib/'share/jupyter',lib/'bin']:
    if q.is_dir() and not q.is_symlink():shutil.rmtree(q)
for q in (stage/'program/runtime').rglob('*.pyc'):
    if q.is_file() and q.resolve().is_relative_to(stage):q.unlink()
entries=seal(stage)
if (mac/'package.py').exists():
    from package import package
    package(root,qa,entries)
else:
    qa(stage)
