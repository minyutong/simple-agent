"""Only change OS-specific interfaces; keep ImageJ code, masks, QC and model files intact."""
from pathlib import Path
import hashlib,json,sys,os
def replace(f,old,new):
    txt=f.read_text('utf-8')
    assert old in txt,(f,old)
    f.write_text(txt.replace(old,new),'utf-8')
def adapt(target):
    p=target/'program'
    a=p/'studio/adapters'
    for filename in ['c1.py','hdab.py','ijplanes.py','scratch_fiji.py','threshold22.py']:
        replace(a/filename,'tools/Fiji/java/win64/jdk/bin/java.exe','tools/Fiji/java/mac/jdk/bin/java')
        replace(a/filename,',creationflags=subprocess.CREATE_NO_WINDOW','')
    for w,m in [('win64','mac'),('java.exe','java'),('javac.exe','javac')]:
        replace(a/'wound.py',w,m)
    f=a/'correction.py'
    old=next(s for s in f.read_text('utf8').splitlines() if "GitHub CLI/gh.exe" in s)
    replace(f,old,"    exe=next((Path(x) for x in ('/opt/homebrew/bin/gh','/usr/local/bin/gh') if Path(x).is_file()),Path('/usr/local/bin/gh'))")
    replace(f,',creationflags=subprocess.CREATE_NO_WINDOW','')
    replace(p/'app.py','Windows-local','macOS-local')
    replace(p/'app.py','Research Agent 2.4.1　·　仅本机','Research Agent 2.4.1　·　macOS　·　仅本机')
    replace(p/'studio/files.py','WORK = ROOT.parent / "workspace"','import os\nWORK = Path(os.environ.get("RAS_WORKSPACE",ROOT.parent / "workspace"))')
    f=p/'launch.py'
    s=f.read_text('utf8')
    s=s[:s.index('def local(')]+'''def prepare(full):
    import tempfile
    global WORK
    check(Path(sys.executable).resolve()==RUNTIME/"python/bin/python3.11" and sys.flags.isolated,"请使用内置 Python")
    stock=json.loads((ROOT/"release.json").read_text("utf8"))
    for name,want in stock["sha256"].items():
        f=BASE/name
        if f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to(BASE) or digest(f)!=want:
            raise RuntimeError("组件缺失或损坏，请重新安装。"+name)
    sys.path[:0]=[str(ROOT),str(LIB)]
    data=Path(os.environ.get("RAS_WORKSPACE",WORK))
    check(data.is_absolute() and data.resolve()==data,"工作区路径必须是本机独立文件夹。")
    if data!=WORK:
        data.mkdir(exist_ok=True,mode=0o700)
        for src in sorted(WORK.rglob("*")):
            rel=src.relative_to(WORK)
            dst=data/rel
            check(not dst.is_symlink() and dst.resolve().is_relative_to(data),"拒绝工作区链接。")
            if src.is_dir(): dst.mkdir(exist_ok=True)
            elif not dst.exists():
                with dst.open("xb") as out:out.write(src.read_bytes())
            else:check(dst.is_file() and digest(dst)==digest(src),"内置示例有变化，已保留文件。"+str(rel))
    WORK=data
    for folder in (WORK,WORK/"inbox",WORK/"runs",WORK/"examples",ROOT/"settings"):
        check(not folder.is_symlink(),"请使用本地工作区。")
        folder.mkdir(exist_ok=True)
    temp=ROOT/"settings"/"temp"
    check(not temp.is_symlink(),"缓存目录无效。")
    temp.mkdir(exist_ok=True)
    os.environ["TMPDIR"]=tempfile.tempdir=str(temp)
    os.environ["STREAMLIT_SERVER_HEADLESS"]="true"
    for name in ("numpy","streamlit","scipy","PIL","cv2","pandas","sklearn","openpyxl","pyarrow","tifffile","czifile","pylibCZIrw"):
        mod=importlib.import_module(name)
        check(Path(mod.__file__).resolve().is_relative_to(LIB),"加载了外部组件 "+name)
    from studio.registry import MODULES
    from studio import files as fs
    check(fs.ROOT==ROOT and fs.WORK==WORK and set(MODULES)=={"rgb","ihc","masson","scratch","wound","fluorescence"},"模块或工作区异常。")
    print("macOS 离线环境已就绪。",flush=True)

'''+s[s.index('def available_port('):]
    s=s.replace('Windows x64','macOS').replace('os.startfile(url)','import subprocess;subprocess.run(["/usr/bin/open",url],check=True)')
    line=next(q for q in s.splitlines() if '浏览器地址' in q)
    s=s.replace(line,'    if os.environ.get("RAS_PORT_FILE"):\n        Path(os.environ["RAS_PORT_FILE"]).write_text(str(port),"ascii")\n'+line)
    s=s.replace('请检查是否完整解压到可写的本机短路径，具体见「使用指南.html」。','请检查安装包及工作区权限，详情见启动日志。')
    f.write_text(s,'utf8')
    for file in p.rglob('*.py'):
        if 'runtime' not in file.parts:compile(file.read_bytes(),str(file),'exec')
    (p/'notices/THIRD_PARTY.txt').write_text("""Research Agent Mac trial 2.4.1
Python Build Standalone (Astral, CPython 3.11) and pinned macOS packages are under program/runtime.
See python/LICENSE*, runtime/packages/*.dist-info/ and notices/sources.json for terms, sources and hashes.
ImageJ 1.54g by Wayne Rasband and contributors is under vendor/wound_quant/ij.jar. Source https://imagej.net/ij/
Colour Deconvolution attribution, source and license are included with this file.
OpenJDK 21, jlink runtime. See tools/Fiji/java/mac/jdk/legal and release for license, implementation and modules.
OpenJDK source https://github.com/openjdk/jdk21u and https://github.com/adoptium/temurin21-binaries.
The optional external macro and optional language model are not bundled.
""","utf8")
    replace(p/'notices/CZI.txt','The unmodified wheel files are in runtime/packages.zip','The macOS Python package (official ARM wheel or Intel build from the 6.1.0 source archive) is in runtime/packages')
    replace(p/'notices/CZI.txt','runtime/packages.zip','runtime/packages')
def seal(target):
    p=target/'program'
    files={}
    for x in sorted(target.rglob('*')):
        if x.is_symlink():
            assert x.resolve().is_relative_to(target.resolve()) and x.exists(),x
        elif x.is_file():
            files[x.relative_to(target).as_posix()]=hashlib.sha256(x.read_bytes()).hexdigest()
    (p/'release.json').write_text(json.dumps({'edition':'2.4.1-mac','sha256':files},sort_keys=True),'utf8')
    return len(files)
