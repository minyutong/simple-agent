import Cocoa
import CryptoKit
import Darwin

let fm = FileManager.default
let bundle = Bundle.main
let isTest = CommandLine.arguments.contains("--diagnose")
let dataRoot: URL = {
    if isTest { return URL(fileURLWithPath:fm.currentDirectoryPath).appendingPathComponent("测试用户 Trial").resolvingSymlinksInPath() }
    return fm.urls(for:.applicationSupportDirectory, in:.userDomainMask)[0].resolvingSymlinksInPath().appendingPathComponent("Research Agent")
}()
let published = URL(string:"https://github.com/minyutong/simple-agent/releases")!
let logFile = dataRoot.appendingPathComponent("launcher.log")
let workspace = dataRoot.appendingPathComponent("workspace")
var guardFD: Int32 = -1
func error(_ message:String) -> NSError { NSError(domain:"Research Agent",code:1,userInfo:[NSLocalizedDescriptionKey:message]) }
func plainDir(_ dir:URL) throws {
    try fm.createDirectory(at:dir,withIntermediateDirectories:true,attributes:[.posixPermissions:0o700])
    guard (try fm.attributesOfItem(atPath:dir.path)[.type] as? FileAttributeType) == .typeDirectory else { throw error("请选择本机普通目录。") }
}
func record(_ s:String) {
    if let f = try? FileHandle(forWritingTo:logFile) {
        defer {try? f.close()}
        _ = try? f.seekToEnd()
        try? f.write(contentsOf:Data(("\(Date())  "+s+"\n").utf8))
    }
    if isTest { print(s); fflush(stdout) }
}
func sha(_ url:URL) throws -> String {
    let f=try FileHandle(forReadingFrom:url)
    defer { try? f.close() }
    var h=SHA256()
    while let bytes=try f.read(upToCount:1048576), !bytes.isEmpty {h.update(data:bytes)}
    return h.finalize().map{ String(format:"%02x",$0) }.joined()
}
func process(_ file:String, _ args:[String], _ at:URL) throws -> Process {
    let p=Process()
    p.executableURL=URL(fileURLWithPath:file)
    p.arguments=args
    p.currentDirectoryURL=at
    var env=["PATH":"/usr/bin:/bin:/usr/sbin:/sbin","HOME":NSHomeDirectory(),"TMPDIR":NSTemporaryDirectory(),"LANG":"en_US.UTF-8","LC_CTYPE":"UTF-8","PYTHONUTF8":"1","OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","VECLIB_MAXIMUM_THREADS":"1","RAS_WORKSPACE":workspace.path,"RAS_PORT_FILE":dataRoot.appendingPathComponent("port").path]
    if let who=ProcessInfo.processInfo.environment["USER"] { env["USER"]=who }
    p.environment=env
    let f=try FileHandle(forWritingTo:logFile)
    _ = try f.seekToEnd()
    p.standardOutput=f
    p.standardError=f
    try p.run()
    return p
}
func desktopLink(_ directory:URL) throws {
    let dest=directory.appendingPathComponent("Research Agent 2.4.1.app")
    let source=bundle.bundleURL
    if let existing=try? fm.destinationOfSymbolicLink(atPath:dest.path) {
        if existing == source.path { return }
        throw error("桌面已有指向其他版本的快捷方式，原文件已保留。")
    }
    guard !fm.fileExists(atPath:dest.path) else {throw error("桌面已有同名文件，原文件已保留。")}
    guard !source.path.contains("/AppTranslocation/") else {throw error("请先将应用放入“应用程序”，再从那里启动。")}
    try fm.createSymbolicLink(at:dest,withDestinationURL:source)
}
func install(_ report:(String)->Void) throws -> URL {
    try plainDir(dataRoot)
    guardFD=Darwin.open(dataRoot.appendingPathComponent("active.lock").path,O_CREAT|O_RDWR|O_CLOEXEC|O_NOFOLLOW,0o600)
    guard guardFD >= 0, flock(guardFD, LOCK_EX|LOCK_NB)==0 else { throw error("已有工作台在运行，或无法锁定工作区。") }
    let logFD=Darwin.open(logFile.path,O_CREAT|O_WRONLY|O_APPEND|O_NOFOLLOW,0o600)
    guard logFD >= 0 else {throw error("无法写入本机启动日志。")}
    close(logFD)
    report("正在验证安装包…")
    guard let payload=bundle.url(forResource:"runtime",withExtension:"tar.xz"),
        let expected=bundle.object(forInfoDictionaryKey:"PayloadSHA256") as? String,
        let manifest=bundle.object(forInfoDictionaryKey:"ManifestSHA256") as? String else {throw error("应用不完整，请重新下载。")}
    let root=dataRoot.appendingPathComponent("2.4.1-"+String(expected.prefix(16)))
    let marker=root.appendingPathComponent("program/release.json")
    if !fm.fileExists(atPath:root.path) {
        guard try sha(payload)==expected else { throw error("离线包校验失败，请重新下载。") }
        let attrs=try fm.attributesOfFileSystem(forPath:dataRoot.path)
        guard (attrs[.systemFreeSize] as? NSNumber)?.int64Value ?? 0 > 2000000000 else { throw error("请预留至少 2 GB 可用空间及图像所需空间。") }
        let tmp=dataRoot.appendingPathComponent("install-"+UUID().uuidString)
        try plainDir(tmp)
        defer { if fm.fileExists(atPath:tmp.path) {try? fm.removeItem(at:tmp)} }
        report("首次启动，正在解压本机环境…")
        let tar=try process("/usr/bin/tar",["-xJf",payload.path,"-C",tmp.path],dataRoot)
        tar.waitUntilExit()
        guard tar.terminationStatus==0, try sha(tmp.appendingPathComponent("program/release.json"))==manifest else {throw error("展开失败，请查看启动日志。")}
        try fm.moveItem(at:tmp,to:root)
    }
    guard try sha(marker)==manifest else {throw error("程序校验失败，个人工作区已保留。")}
    return root.appendingPathComponent("program")
}
func boot(_ p:URL) throws -> Process {
    let port=dataRoot.appendingPathComponent("port")
    if fm.fileExists(atPath:port.path){try fm.removeItem(at:port)}
    return try process(p.appendingPathComponent("runtime/python/bin/python3.11").path,["-I","-B","-u",p.appendingPathComponent("launch.py").path,"--headless"],p)
}
func live(_ p:Process) throws -> URL {
    let portURL=dataRoot.appendingPathComponent("port")
    for _ in 0..<360 {
        if !p.isRunning {throw error("启动中断，请点击“查看日志”检查详细原因。")}
        if let text=try? String(contentsOf:portURL,encoding:.ascii),let port=Int(text),(8614...8714).contains(port),let url=URL(string:"http://127.0.0.1:\(port)") {
            let t=Process(), pipe=Pipe()
            t.executableURL=URL(fileURLWithPath:"/usr/bin/curl")
            t.arguments=["-q","--noproxy","*","--max-time","1","-fs",url.absoluteString+"/_stcore/health"]
            t.standardOutput=pipe
            t.standardError=FileHandle.nullDevice
            try t.run()
            t.waitUntilExit()
            let data=pipe.fileHandleForReading.readDataToEndOfFile()
            if t.terminationStatus==0 && String(data:data,encoding:.utf8)=="ok" && p.isRunning {return url}
        }
        Thread.sleep(forTimeInterval:0.5)
    }
    throw error("服务启动超时，请查看日志。")
}
func diagnose() throws {
    let dir=try install {record($0)}
    try desktopLink(dataRoot)
    try desktopLink(dataRoot)
    let p=try boot(dir)
    defer { if p.isRunning {p.terminate(); p.waitUntilExit()} }
    let u=try live(p)
    record("READY "+u.absoluteString)
    print("PROGRAM "+dir.path)
}

final class Controller:NSObject,NSApplicationDelegate,NSWindowDelegate {
    var window:NSWindow!
    var service:Process?
    var addr:URL?
    let status=NSTextField(wrappingLabelWithString:"正在准备…")
    let hint=NSTextField(labelWithString:"已保存的数据保留在此 Mac 的工作区。")
    var start:NSButton!
    var quitting=false
    func label(_ text:String,_ frame:NSRect,_ size:CGFloat,_ weight:NSFont.Weight){
        let v=NSTextField(labelWithString:text)
        v.font=NSFont.systemFont(ofSize:size,weight:weight)
        v.frame=frame
        window.contentView!.addSubview(v)
    }
    @discardableResult func button(_ title:String,_ action:Selector,_ x:CGFloat,_ y:CGFloat,_ w:CGFloat)->NSButton {
        let b=NSButton(title:title,target:self,action:action)
        b.bezelStyle = .rounded
        b.frame=NSRect(x:x,y:y,width:w,height:36)
        window.contentView!.addSubview(b)
        return b
    }
    func applicationDidFinishLaunching(_ n:Notification){
        window=NSWindow(contentRect:NSRect(x:0,y:0,width:536,height:288),styleMask:[.titled,.closable,.miniaturizable],backing:.buffered,defer:false)
        window.title="Research Agent · 2.4.1"
        window.isReleasedWhenClosed=false
        window.delegate=self
        window.center()
        let menu=NSMenu()
        let item=NSMenuItem()
        menu.addItem(item)
        let appMenu=NSMenu()
        appMenu.addItem(withTitle:"退出 Research Agent",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
        item.submenu=appMenu
        NSApp.mainMenu=menu
        label("Research Agent",NSRect(x:24,y:224,width:386,height:40),27,.bold)
        label("macOS     2.4.1",NSRect(x:396,y:232,width:126,height:19),13,.medium)
        status.frame=NSRect(x:26,y:149,width:486,height:62)
        status.font=NSFont.systemFont(ofSize:15,weight:.medium)
        status.isSelectable=true
        window.contentView!.addSubview(status)
        start=button("打开工作台",#selector(browse),19,103,142)
        start.isEnabled=false
        start.keyEquivalent="\r"
        button("打开工作区",#selector(showData),165,103,120)
        button("桌面快捷方式",#selector(shortcut),288,103,132)
        button("查看日志",#selector(showLog),420,103,95)
        hint.frame=NSRect(x:26,y:70,width:485,height:22)
        hint.font=NSFont.systemFont(ofSize:13)
        hint.textColor = .secondaryLabelColor
        window.contentView!.addSubview(hint)
        button("检查更新",#selector(updates),19,22,108)
        button("退出",#selector(quit),418,22,97)
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps:true)
        DispatchQueue.global(qos:.userInitiated).async {
            do {
                let dir=try install { s in DispatchQueue.main.async{ self.status.stringValue=s } }
                DispatchQueue.main.async { self.begin(dir) }
            } catch { self.failed(error) }
        }
    }
    func failed(_ err:Error) {
        record(err.localizedDescription)
        DispatchQueue.main.async{self.status.stringValue=err.localizedDescription;self.start.isEnabled=false}
    }
    func begin(_ dir:URL) {
        do {
            status.stringValue="正在检查本机环境、分析模块及端口…"
            let server=try boot(dir)
            service=server
            server.terminationHandler={ _ in DispatchQueue.main.async {
                if !self.quitting {
                    self.status.stringValue="服务已停止。请查看启动日志，退出后重新打开应用。"
                    self.start.isEnabled=false
                }
            } }
            DispatchQueue.global(qos:.userInitiated).async {
                do {
                    let url=try live(server)
                    DispatchQueue.main.async {
                        guard server.isRunning else {return}
                        self.addr=url
                        self.status.stringValue="本机服务已就绪    "+url.absoluteString+"\n分析时请保留启动器。可以最小化窗口。"
                        self.start.isEnabled=true
                        self.browse()
                    }
                } catch {self.failed(error)}
            }
        } catch {failed(error)}
    }
    @objc func browse(){ if let url=addr, service?.isRunning==true { NSWorkspace.shared.open(url) } }
    @objc func showLog(){NSWorkspace.shared.open(logFile)}
    @objc func showData(){NSWorkspace.shared.open(fm.fileExists(atPath:workspace.path) ? workspace : dataRoot)}
    @objc func shortcut(){
        do {
            try desktopLink(fm.urls(for:.desktopDirectory,in:.userDomainMask)[0])
            hint.stringValue="已创建桌面快捷方式。"
        } catch {hint.stringValue=error.localizedDescription}
    }
    @objc func updates(){
        hint.stringValue="正在检查 GitHub 上的 Mac 版本…"
        let url=URL(string:"https://api.github.com/repos/minyutong/simple-agent/releases?per_page=30")!
        var req=URLRequest(url:url,timeoutInterval:12)
        req.setValue("ResearchAgent-Mac/2.4.1",forHTTPHeaderField:"User-Agent")
        URLSession(configuration:.ephemeral).dataTask(with:req){data,_,_ in
            var result="无法连接 GitHub，仍可离线使用。"
            var newer=false
            #if arch(arm64)
            let arch="arm64"
            #else
            let arch="x86_64"
            #endif
            if let data=data,data.count<4000000,let list=try? JSONSerialization.jsonObject(with:data) as? [[String:Any]] {
                result="未发现更新的 Mac 试用包。"
                for r in list {
                    guard r["draft"] as? Bool == false, let a=r["assets"] as? [[String:Any]] else { continue }
                    for file in a {
                        guard let name=file["name"] as? String,name.hasPrefix("Research-Agent-"),name.hasSuffix("-macOS-"+arch+".zip") else {continue}
                        let v=String(name.dropFirst("Research-Agent-".count).dropLast(("-macOS-"+arch+".zip").count))
                        if v.range(of:"^[0-9]{1,5}\\.[0-9]{1,5}\\.[0-9]{1,5}$", options:.regularExpression) != nil && v.compare("2.4.1",options:.numeric) == .orderedDescending {
                            result="发现新版，已打开 GitHub 发布页。保存工作后再更换应用。"
                            newer=true
                            break
                        }
                    }
                    if newer {break}
                }
            }
            let final=result, openSite=newer
            DispatchQueue.main.async {
                self.hint.stringValue=final
                if openSite {NSWorkspace.shared.open(published)}
            }
        }.resume()
    }
    @objc func quit(){NSApp.terminate(nil)}
    func windowShouldClose(_ sender:NSWindow)->Bool { quit();return false }
    func applicationShouldHandleReopen(_ sender:NSApplication, hasVisibleWindows flag:Bool)->Bool {
        window?.makeKeyAndOrderFront(nil)
        return true
    }
    func applicationShouldTerminate(_ sender:NSApplication)->NSApplication.TerminateReply{
        if let server=service,server.isRunning {
            let a=NSAlert()
            a.messageText="退出并停止本机工作台？"
            a.informativeText="请先保存草稿，等待分析和导出完成。"
            a.addButton(withTitle:"继续使用")
            a.addButton(withTitle:"退出")
            if a.runModal() != .alertSecondButtonReturn {return .terminateCancel}
            quitting=true
            server.terminate()
            DispatchQueue.global().async { server.waitUntilExit(); DispatchQueue.main.async {NSApp.reply(toApplicationShouldTerminate:true)} }
            return .terminateLater
        }
        return .terminateNow
    }
}
umask(0o077)
if isTest {
    do { try diagnose() } catch {fputs(error.localizedDescription+"\n",stderr);exit(1)}
} else {
    let app=NSApplication.shared
    let controller=Controller()
    app.setActivationPolicy(.regular)
    app.delegate=controller
    app.run()
}
