# Research Agent 2.4.1

面向 Windows x64 的本地科研图像分析工作台。支持动物创面、细胞划痕、马松、RGB 通道、荧光、IHC、CZI 选区、批量质控、人工修正和 CSV 导出。

**[下载 Windows x64 试用包 · 253.73 MB](https://github.com/minyutong/simple-agent/releases/download/v2.4.1/Research-Agent-2.4.1-Windows-x64.zip)**　|　[正式发布页](https://github.com/minyutong/simple-agent/releases/tag/v2.4.1)　|　[校验文件](https://github.com/minyutong/simple-agent/releases/download/v2.4.1/Research-Agent-2.4.1-Windows-x64.zip.sha256)　|　[测试报告](QA-2.4.1.md)　|　[维护与训练](MAINTENANCE.md)

## 首次运行

1. 下载 `Research-Agent-2.4.1-Windows-x64.zip`，右键选择“全部解压”。把整个文件夹放到本地可写的短路径，如 `D:\RAS241`。预留 2 GB 和分析结果所需空间。GitHub 自动生成的 Source code 压缩包不含运行环境。
2. 在 `RAS_Trial` 中双击 **ResearchAgent.exe**。启动器自动检查环境、展开依赖、选择端口并打开本机浏览器。可最小化启动器。首次成功启动时会尝试创建桌面快捷方式。
3. 从“自主分析 → PMC 真实案例”开始。点“扫描并分流”，核对任务和通道后点“确认以上通道并分析”。需要练习手工修正时，可选“划痕练习 · N22”。
4. 分析自己的图像时请选择具体模块和本地收件箱，拖入获准的非临床图像副本。检查 ROI、标尺、通道和阈值。点击“分析并输出结果”，检查预览、警告和人工修正，再下载 CSV。运行记录保存在 `workspace/runs`。导出时可另启人工审批。
5. 先保存草稿、等待任务完成，再关闭启动器。仅关闭浏览器不会停止本机服务。

基础分析可离线运行，包内带 Python、Java 和所需的 ImageJ/Fiji 组件。大模型可选。界面没有打开时，从任务栏还原启动器，点击“打开工作台”。桌面权限受限时可直接双击 EXE。启动故障请运行 `2_环境自检.cmd` 并查看 `.launcher/launcher.log`。备用命令窗口入口为 `1_启动工作台.cmd`。

## 更新、迁移和回退

- **从 v2.4.0 过来**　先保存并关闭旧版。把 v2.4.1 解压到新目录，启动后从任务栏打开启动器，在首次分析前点“导入旧版数据”，选旧版的 `RAS_Trial`。导入会复制工作区并核对 SHA-256，拒绝覆盖已有个人文件。
- **以后升级**　EXE 在后台检查本仓库的正式版，断网时仍可本地分析。用户确认后下载，验证 GitHub 摘要、独立 SHA-256 和 RSA 发布签名。新版本安装在当前文件夹旁，保留原目录。请另留一份工作区的磁盘空间。
- **保留范围**　复制已保存的图片副本、分析记录、CSV、QC、人工修正、模板和工作区数据库。浏览器未保存草稿、外置模型和运行时缓存不会迁移。保留源目录，回退时启动相应旧版。新旧工作区各自独立。
- 更新验签与 Windows 发布者认证相互独立。本版 EXE 尚无 Authenticode 证书，请核对下载来源和下方摘要，遵守本机软件管理规则。

## 分析与数据

创面和划痕使用各自识别流程。马松使用 Fiji Colour 1，IHC 使用 H DAB 的 Colour 2。RGB 和荧光按所选通道分别定量。可切换自动或手动阈值。CZI 请核对场景、通道和比例尺。公开论文图仅供演示，不能据此推断实验样本的准确率。请按实验对照复核结果。

**本仓库公开可见。** 检查更新只请求公开发布信息。图片、工作区和分析记录不会随更新上传。仅当用户另行授权、检查内容并手动提交时，创面和划痕训练对才可进入 [training/v1](training/v1/)。禁止提交临床、敏感、带身份标记或没有公开授权的数据。训练候选不会触发自动训练。

本次未更改分析算法及模型权重。应用源文件随试用包放在 `RAS_Trial/program`，启动器源码见 `program/desktop/Launcher.cs`。可用 [v2.1.0](https://github.com/minyutong/simple-agent/releases/tag/v2.1.0) 查阅较早的公开版本。

ZIP SHA-256 为 `f52afe86a0ca44c88e255021b32312b74a61fd1756c3fe33729cb40379822009`。
