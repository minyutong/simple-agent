import hashlib, struct, os, subprocess as sp, json, tarfile, zipfile, plistlib, sys, socket, time, platform, shutil
from pathlib import Path
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args,**kwargs):return sp.run(list(map(str,args)),check=True,**kwargs)
def icon(root,res):
    with zipfile.ZipFile(root/'base.zip') as z:data=z.read('RAS_Trial/program/desktop/app.ico')
    rows=[struct.unpack_from('<BBBBHHII',data,6+i*16) for i in range(struct.unpack_from('<H',data,4)[0])]
    icons={r[0] or 256:data[r[-1]:r[-1]+r[-2]] for r in rows}
    high=root/'icon.png'; high.write_bytes(icons[max(icons)])
    folder=root/'Agent.iconset';folder.mkdir()
    for size in (16,32,128,256,512):
        for scale in (1,2):
            dest=folder/('icon_%dx%d%s.png'%(size,size,'' if scale==1 else '@2x'))
            px=size*scale
            if px in icons:dest.write_bytes(icons[px])
            else:run('sips','-z',px,px,high,'--out',dest,stdout=sp.DEVNULL)
    run('iconutil','-c','icns',folder,'-o',res/'Agent.icns')
def package(root,qa,entries):
    cpu=platform.machine()
    name='Research-Agent-2.4.1-macOS-'+cpu
    dist=root/'dist'
    work=root/name;work.mkdir()
    app=work/'Research Agent.app'
    contents=app/'Contents'
    res=contents/'Resources'
    exedir=contents/'MacOS'
    res.mkdir(parents=True);exedir.mkdir()
    binary=exedir/'ResearchAgent'
    shutil.copyfile(root/'ResearchAgent',binary);binary.chmod(0o755)
    icon(root,res)
    stage=root/'stage'
    archive=res/'runtime.tar.xz'
    print('Packing',entries,'files',flush=True)
    with tarfile.open(archive,'w:xz',preset=5) as tar:
        for folder in ['program','workspace']:tar.add(stage/folder,arcname=folder)
    print('Compressed bytes',archive.stat().st_size,flush=True)
    info=dict(CFBundleName='Research Agent',CFBundleExecutable='ResearchAgent',CFBundleIdentifier='org.minyutong.ResearchAgent',CFBundleVersion='2.4.1',CFBundleShortVersionString='2.4.1',CFBundlePackageType='APPL',CFBundleIconFile='Agent',LSMinimumSystemVersion='15.0',NSHighResolutionCapable=True,CFBundleDevelopmentRegion='zh_CN',NSDesktopFolderUsageDescription='仅按你的请求创建桌面快捷方式。',PayloadSHA256=sha(archive),ManifestSHA256=sha(stage/'program/release.json'))
    (contents/'Info.plist').write_bytes(plistlib.dumps(info))
    run('/usr/bin/plutil','-lint',contents/'Info.plist')
    run('/usr/bin/codesign','--force','--sign','-',app)
    run('/usr/bin/codesign','--verify','--strict','--verbose=2',app)
    shutil.copyfile(root/'mac/README.txt',work/'使用说明.txt')
    out=dist/(name+'.zip')
    run('/usr/bin/ditto','-c','-k','--norsrc','--keepParent',work,out)
    print('Archive',out.name,out.stat().st_size,sha(out),flush=True)
    assert out.stat().st_size<300_000_000
    test=root/'验收 Release'
    test.mkdir()
    run('/usr/bin/ditto','-x','-k',out,test)
    tested=test/name/app.name
    run('/usr/bin/codesign','--verify','--strict','--verbose=2',tested)
    exe=tested/'Contents/MacOS/ResearchAgent'
    data=test/'测试用户 Trial'
    times=[]
    def diagnose():
        tic=time.monotonic()
        res=sp.run([str(exe),'--diagnose'],cwd=test,text=True,capture_output=True,timeout=340,env={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','HOME':str(test),'LC_ALL':'en_US.UTF-8'})
        times.append(round(time.monotonic()-tic,1))
        print(res.stdout[-450:],res.stderr[-1000:],flush=True)
        if res.returncode or 'READY ' not in res.stdout:
            if (data/'launcher.log').exists():print((data/'launcher.log').read_text(errors='replace')[-2600:])
            raise RuntimeError('Extracted launcher did not pass')
        assert (data/'Research Agent 2.4.1.app').resolve()==tested.resolve()
        return res.stdout
    with socket.socket() as busy:
        busy.bind(('127.0.0.1',8614));busy.listen()
        first=diagnose()
        assert 'READY http://127.0.0.1:8614' not in first
    user=data/'workspace'
    marker=user/'runs/保留记录.csv'
    marker.write_bytes(b'positive_pct\n61.5\n')
    before={f.relative_to(user).as_posix():sha(f) for f in user.rglob('*') if f.is_file()}
    second=diagnose()
    assert all(sha(user/k)==v for k,v in before.items())
    active=next(data.glob('2.4.1-*'))
    assert (active/'program/release.json').is_file()
    qa(active)
    assert all(sha(user/k)==v for k,v in before.items())
    assert sha(out)==sha(dist/out.name)
    (dist/(out.name+'.sha256')).write_text(sha(out)+'  '+out.name+'\n','ascii')
    report=dict(version='2.4.1',cpu=cpu,macOS=platform.mac_ver()[0],source=os.environ['GITHUB_SHA'],run=os.environ['GITHUB_RUN_ID'],archive=out.name,sha256=sha(out),bytes=out.stat().st_size,manifest_count=entries,launch_seconds=times,workspace_preserved=len(before),shortcut_in_test_directory=True,swift_boots=2,port_fallback=True,signature='ad-hoc',imagej=True,czi_rgb=True,modules=6,synthetic=11,ui=json.loads((dist/'ui_result.json').read_bytes()),scope='CI diagnostic launcher and Streamlit AppTest. No interactive Finder or Gatekeeper validation.')
    (dist/'ui_result.json').unlink()
    (dist/(name+'-QA.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print('PASS MAC ARCHIVE',json.dumps(report,ensure_ascii=False))
