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
entries=seal(stage)
if (mac/'package.py').exists():
    from package import package
    package(root,qa,entries)
else:
    qa(stage)
