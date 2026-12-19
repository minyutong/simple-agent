"""Build native, offline Mac trials from the public Windows application payload."""
import hashlib, subprocess as sp, sys, platform, os, json, zipfile, shutil
from pathlib import Path
ROOT=Path.cwd()
MAC=ROOT/'mac'
cpu=platform.machine()
def run(*args,**kw):
    return sp.run(list(map(str,args)),check=True,**kw)
def sha(file):
    h=hashlib.sha256()
    with open(file,'rb') as fd:
        for b in iter(lambda:fd.read(2**20),b''):h.update(b)
    return h.hexdigest()
def fetch(url,path,expected):
    run('/usr/bin/curl','-fLsS','--retry','4','--proto','=https','--proto-redir','=https','-o',path,url)
    assert sha(path)==expected, path
def import_source(archive,target):
    assert sha(archive)=='f52afe86a0ca44c88e255021b32312b74a61fd1756c3fe33729cb40379822009'
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('RAS_Trial/program/release.json'))['sha256']
        assert len(manifest)==359
        for name,h in manifest.items():
            if not (name.startswith(('workspace/cases/','workspace/examples/','program/studio/','program/audit/','program/vendor/','program/scripts/','program/.streamlit/','program/notices/')) or name in ('program/requirements.lock','program/app.py','program/check_demo.py','program/launch.py','program/tools/Fiji/Colour_Deconvolution-3.0.3.jar')):continue
            if name.endswith(('packages.tsv','THIRD_PARTY.txt')):continue
            dest=target/name
            assert '..' not in Path(name).parts and not Path(name).is_absolute()
            dest.parent.mkdir(parents=True,exist_ok=True)
            data=z.read('RAS_Trial/'+name)
            assert hashlib.sha256(data).hexdigest()==h
            dest.write_bytes(data)
    assert len(list((target/'workspace').rglob('*.*')))==36
def prepare():
    assert sys.platform=='darwin' and cpu in ('arm64','x86_64') and __debug__
    run('xcrun','swiftc','-swift-version','5','-O','-target',cpu+'-apple-macosx15.0',MAC/'Launcher.swift','-o',ROOT/'ResearchAgent')
    target=ROOT/'stage'
    target.mkdir()
    import_source(ROOT/'base.zip',target)
    p=target/'program'
    runtime=p/'runtime'
    runtime.mkdir()
    distro,h={'arm64':('aarch64','4532afc17efb9c01267f8ff8e691b5cbd7479e5dfa77c8987043c8d6124af2c8'),
              'x86_64':('x86_64','56b1ed9e7e9a6b70e827026058a0fdba5bbaab843df22d0da376a05a99feea15')}[cpu]
    url='https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.11.18%2B20261215-'+distro+'-apple-darwin-install_only_stripped.tar.gz'
    fetch(url,'py.tgz',h)
    run('/usr/bin/tar','-xzf','py.tgz','-C',runtime)
    py=runtime/'python/bin/python3.11'
    run(py,'-I','-B','-m','ensurepip','--upgrade')
    packages=runtime/'packages'
    pip=[py,'-I','-B','-m','pip','--disable-pip-version-check']
    lock=(p/'requirements.lock').read_text('utf-8-sig').splitlines()
    lock=[s for s in lock if s.strip() and not s.startswith('pylibCZIrw==')]
    cmd=pip+['install','--no-deps','--no-compile','--only-binary=:all:','--target',packages,'--report',ROOT/'wheel.json']
    print('Installing pinned application wheels',flush=True)
    run(*cmd,*lock)
    wheels=json.loads((ROOT/'wheel.json').read_bytes())['install']
    if cpu=='arm64':
        run(*cmd,'pylibCZIrw==6.1.0')
        wheels.extend(json.loads((ROOT/'wheel.json').read_bytes())['install'])
    else:
        uri='https://files.pythonhosted.org/packages/be/67/c294b4595787d3233fee487815a5a86c2a2159eb2947c028e8409d8763d5/pylibczirw-6.1.0.tar.gz'
        digest='84df00d0fd7e631fac4f7a6d092de9e46b62f8713a583be939fb5d78af5b0b30'
        fetch(uri,'pylibczirw-6.1.0.tar.gz',digest)
        print('Native Intel CZI build',flush=True)
        (ROOT/'eigen.txt').write_text('cmeel-eigen==3.4.1 --hash=sha256:0ccd7b73fe8a72e2729784253c982e75d1790e0a8c71f302eb5a1fb1dd3a8a90\n')
        run(*pip,'install','--no-compile','--no-deps','--only-binary=:all:','--target','builddeps','--require-hashes','-r','eigen.txt')
        eigen=next((ROOT/'builddeps').rglob('Eigen3Config.cmake')).parent
        buildenv=dict(os.environ,CMAKE_PREFIX_PATH=str(eigen.parents[2]),Eigen3_DIR=str(eigen),CMAKE_POLICY_VERSION_MINIMUM='3.5',CMAKE_BUILD_PARALLEL_LEVEL='3',MACOSX_DEPLOYMENT_TARGET='15.0')
        run(*pip,'install','--no-compile','--no-deps','--target',packages,'pylibczirw-6.1.0.tar.gz',env=buildenv)
    sources=[(w['download_info']['url'],w['download_info']['archive_info']['hashes']['sha256']) for w in wheels]
    if cpu=='x86_64':sources.append((uri,digest))
    (p/'notices/sources.json').write_text(json.dumps([(url,h)]+sources,indent=1))
    run(py,'-I','-B','-c','import sys;sys.path.insert(0,sys.argv[1]);import cv2,streamlit,scipy,langgraph.graph,sklearn,pyarrow,czifile,imagecodecs;from pylibCZIrw import czi;print("Dependencies ready")',packages)
    java=sp.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip()
    dest=p/'tools/Fiji/java/mac/jdk'
    dest.parent.mkdir(parents=True)
    run(Path(java)/'bin/jlink','--add-modules','java.base,java.desktop,java.management,java.sql,jdk.compiler,jdk.charsets,jdk.crypto.ec,jdk.unsupported,jdk.zipfs','--strip-debug','--no-header-files','--no-man-pages','--output',dest)
    run(dest/'bin/java','-version')
    run(dest/'bin/javac','-version')
    run('/usr/bin/du','-sh',target,packages)
    if (MAC/'assemble.py').is_file():
        run(py,'-I','-B','-u',MAC/'assemble.py')
    else:
        (ROOT/'dist').mkdir()
        shutil.copyfile(p/'notices/sources.json',ROOT/'dist/sources.json')
if __name__=='__main__':prepare()
