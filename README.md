# A.E.G.I.S.

**Amber Endpoint Gateway for Intranet Sharing**

[English](#english) · [中文](#中文)

![A.E.G.I.S. desktop app in English](docs/screenshot.png)

## English

A.E.G.I.S. turns a folder on a Windows PC into a read-only file site for the local network. Phones, tablets, and other computers on the same network can browse the directory and download files in a browser. The app uses only the Python standard library.

The name comes from the aegis of Greek mythology. It also stands for Amber Endpoint Gateway for Intranet Sharing, and the interface brand reads `AEGIS//SHARE`.

### Features

- Sharing starts with the app, and the window shows the LAN address.
- One-click copy URL, refresh list, and stop sharing.
- English and Chinese interfaces for the desktop window and the web page, with the choice remembered.
- Read-only browsing with multi-level folders and file downloads.
- Default port `8765`, with automatic fallback across the next 15 ports.
- Network address refresh every 5 seconds, so switching Wi-Fi, joining a phone hotspot, or changing a VPN route updates the URL.
- Single instance. Launching the app again brings the open window forward.
- Amber CRT, terminal, and oscilloscope styling with the Fusion Pixel typeface.

### Portable Windows download

Download `AEGIS-LAN-Share.zip` (about 15 MB) from Releases, extract the complete folder, and double-click `AEGIS.exe`.

- The target PC needs no Python install. The bundled `runtime` folder contains Python and Tcl/Tk.
- To add a desktop shortcut, run `install.ps1` inside the extracted folder.
- Windows asks for firewall access on first launch. The publisher appears as Python Software Foundation because the bundled `runtime\pythonw.exe` carries that signature. Allow access on private networks.
- SmartScreen may warn about the unsigned `AEGIS.exe`. Choose **More info**, then **Run anyway**.

Windows 10 and Windows 11 x64 are supported.

### Run from source

Requirements

- Windows 10 or Windows 11
- Python 3.8 or newer with the tcl/tk component
- No pip packages

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

The installer finds `pythonw.exe`, creates a desktop shortcut with the project icon, and replaces the older 局域网分享 shortcut. You can also start the app directly.

```powershell
pythonw .\lan_share_app.pyw
```

### Shared folder

> The default shared folder is `D:\Share`. The app creates it on launch when it is missing. When the folder already exists, the app uses it as is, keeps the name, and leaves its files untouched.

Without a `D:` drive the default becomes `%USERPROFILE%\Share`. To share another folder:

```powershell
$env:LAN_SHARE_DIR = 'E:\Public'
pythonw .\lan_share_app.pyw
```

### Network and firewall

The app listens on `8765` by default and tries `8766` through `8780` when the port is busy. The window and the web page show the port in use. To choose a preferred port:

```powershell
$env:LAN_SHARE_PORT = '9000'
pythonw .\lan_share_app.pyw
```

A phone hotspot forms a LAN between the phone and the connected computer, so the phone can open the address shown in the window. The app recognizes hotspot ranges such as the common iPhone `172.20.10.x` subnet.

Allow private-network access in the Windows firewall prompt on first launch. Some public Wi-Fi networks enable client isolation, which blocks traffic between devices. A phone hotspot works around that restriction.

The app checks private IPv4 addresses and prefers a physical Wi-Fi or Ethernet adapter over VPN and virtual adapters. A network change updates the address without restarting sharing.

### Desktop controls

| Action | Desktop window | Web page |
| --- | --- | --- |
| Start sharing | `START SHARING` | Starts with the app |
| Copy URL | `COPY URL` | Address bar of the browser |
| Refresh list | `REFRESH` | `REFRESH` |
| Stop sharing | `STOP SHARING` | Close sharing from the desktop window |
| Switch language | `中文` or `ENGLISH` | `中文` or `EN` in the top right |

### Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `LAN_SHARE_DIR` | `D:\Share` | Shared folder. Falls back to `%USERPROFILE%\Share` when no `D:` drive exists |
| `LAN_SHARE_PORT` | `8765` | Preferred port, from `1024` to `65535` |

Settings and logs live in `%LOCALAPPDATA%\AEGIS-LAN-Share\`. The log file is `LanShare.log`.

### Security boundary

The server provides directory listings and file downloads only. It has no upload, delete, or rename endpoints. Requests reject path traversal, Windows reserved device names, and NTFS data stream suffixes. Every response carries CSP and `nosniff` headers.

The share stays inside the folder named by `LAN_SHARE_DIR`. Share only files you are willing to expose to other devices on the same network.

### Project structure

```text
LanShareApp/
  lan_share_app.pyw        Main app, Python 3.8+
  install.ps1              Desktop shortcut installer
  assets/
    app.ico                App and shortcut icon
    icon_16.png ...        Web icons and multi-size assets
    FusionPixel.otf        Fusion Pixel typeface
    FusionPixel-OFL.txt    Font license
  tools/
    build_icons.py         Icon generator
    AegisLauncher.cs       Portable AEGIS.exe launcher source
    build_portable.ps1     Portable build script
  docs/
    screenshot.png         Desktop app screenshot
    mobile.png             Phone web page screenshot
```

### Build the portable package

On a PC with Python 3.8 or newer and tcl/tk:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\build_portable.ps1
```

Pass `-PythonExe "C:\Python314\python.exe"` to choose an interpreter. The script copies the standard library, Tcl/Tk, and the `AEGIS.exe` launcher into `dist\AEGIS-LAN-Share\`, then writes `dist\AEGIS-LAN-Share.zip`. Upload the ZIP to GitHub Releases. The `dist\` folder is ignored by Git.

### Third-party components

Fusion Pixel comes from [TakWolf/fusion-pixel-font](https://github.com/TakWolf/fusion-pixel-font) under the SIL Open Font License 1.1. The full license text is in [`assets/FusionPixel-OFL.txt`](assets/FusionPixel-OFL.txt).

### License

Code is released under the MIT License, see [`LICENSE`](LICENSE). The bundled font uses the SIL Open Font License 1.1.

## 中文

**琥珀端点 · 内网共享网关**

把 Windows 电脑上的一个文件夹变成局域网文件站。启动程序后，同一网络中的手机、平板和其他电脑可以用浏览器浏览目录并下载文件。整个程序只依赖 Python 标准库。

名称取自希腊神话中的埃癸斯神盾。A.E.G.I.S. 同时对应 Amber Endpoint Gateway for Intranet Sharing，界面品牌写作 `AEGIS//SHARE`。

![A.E.G.I.S. 桌面界面](docs/screenshot.png)

### 功能

- 启动后自动开启共享，窗口直接显示可访问的局域网网址。
- 一键复制网址、刷新文件列表、关闭共享。
- 英文与中文界面切换，桌面窗口和网页都支持，选择会被记住。首次启动默认显示英文。
- 只读文件站，支持多级目录浏览与文件下载。
- 默认端口 `8765`。端口被占用时自动尝试后续 15 个端口，界面显示实际端口。
- 每 5 秒检查网络地址。切换 Wi-Fi、连接手机热点或 VPN 地址变化后，网址自动更新。
- 单实例运行。重复启动会唤回已经打开的窗口。
- 琥珀 CRT、终端与示波器风格界面，桌面和网页共用 Fusion Pixel 像素字体。

### 快速开始

#### 便携版（推荐）

从 Releases 下载 `AEGIS-LAN-Share.zip`（约 15 MB），完整解压后双击 `AEGIS.exe`。

- 目标电脑不需要安装 Python，压缩包里的 `runtime` 已包含 Python 与 Tcl/Tk。
- 想要桌面图标时，双击解压目录里的 `install.ps1`，快捷方式会直接指向 `AEGIS.exe`。
- 首次运行 Windows 会弹出防火墙提示，发布者显示为 Python Software Foundation，这是随包 `runtime\pythonw.exe` 的签名，请允许专用网络访问。
- 未签名的 `AEGIS.exe` 可能触发 SmartScreen，选择「更多信息 → 仍要运行」。

仅支持 Windows 10 / 11 x64。

#### 源码版（需要 Python）

环境要求

- Windows 10 或 Windows 11
- Python 3.8 及以上，安装时保留 tcl/tk 组件
- 不需要安装任何 pip 包

在项目目录打开 PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

脚本会找到本机的 `pythonw.exe`，在桌面创建「A.E.G.I.S. 局域网分享」快捷方式，并写入项目图标。旧的「局域网分享」快捷方式会被替换。

也可以直接运行：

```powershell
pythonw .\lan_share_app.pyw
```

### 共享目录

> 默认共享 `D:\Share`。目录不存在时，程序启动会自动创建。目录已经存在时直接复用，不重命名，也不清理里面的文件。

没有 `D:` 盘时，默认目录回退为 `%USERPROFILE%\Share`。

需要换目录时设置环境变量：

```powershell
$env:LAN_SHARE_DIR = 'E:\Public'
pythonw .\lan_share_app.pyw
```

### 端口与网络

默认监听 `8765`。端口被占用时依次尝试 `8766` 到 `8780`，桌面窗口和网页都会显示实际端口。需要固定端口时设置：

```powershell
$env:LAN_SHARE_PORT = '9000'
pythonw .\lan_share_app.pyw
```

手机开启热点，电脑连接该热点时，手机和电脑处在同一个局域网。程序会识别热点网段，例如 iPhone 热点常见的 `172.20.10.x`。手机浏览器打开窗口显示的网址即可访问。

Windows 首次运行如果弹出防火墙提示，请允许专用网络访问。部分公共 Wi-Fi 启用了客户端隔离，设备之间可能无法互访，可以改用手机热点。

程序会识别所有私有 IPv4 地址，优先选择物理 Wi-Fi 或有线网卡，VPN 与常见虚拟网卡会被降权。网络地址变化后不需要重启共享。

### 界面操作

| 操作 | 桌面窗口 | 网页 |
| --- | --- | --- |
| 启动共享 | `START SHARING` | 启动程序时自动开启 |
| 复制网址 | `COPY URL` | 浏览器地址栏中的网址 |
| 刷新列表 | `REFRESH` | `REFRESH` |
| 关闭共享 | `STOP SHARING` | 在桌面窗口关闭 |
| 切换语言 | `中文` 或 `ENGLISH` | 右上角 `中文` 或 `EN` |

### 配置

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `LAN_SHARE_DIR` | `D:\Share` | 共享目录。没有 `D:` 盘时使用 `%USERPROFILE%\Share` |
| `LAN_SHARE_PORT` | `8765` | 首选端口，范围 `1024` 到 `65535` |

设置与日志位于 `%LOCALAPPDATA%\AEGIS-LAN-Share\`，日志文件为 `LanShare.log`。

### 安全边界

服务只提供目录浏览和文件下载，不提供上传、删除或改名接口。请求会拒绝路径穿越、Windows 保留设备名与 NTFS 数据流后缀。每个响应带有 CSP 与 `nosniff` 头。

共享范围仅限 `LAN_SHARE_DIR` 指向的目录。请只共享你愿意让同一网络内其他设备读取的文件。

### 项目结构

```text
LanShareApp/
  lan_share_app.pyw       主程序，Python 3.8+
  install.ps1             桌面快捷方式安装脚本
  assets/
    app.ico               应用与快捷方式图标
    icon_16.png ...       网页图标与多尺寸资源
    FusionPixel.otf       Fusion Pixel 像素字体
    FusionPixel-OFL.txt   字体许可证
  tools/
    build_icons.py        图标生成脚本
    AegisLauncher.cs      便携版 AEGIS.exe 启动器源码
    build_portable.ps1    便携版打包脚本
  docs/
    screenshot.png        桌面界面截图
    mobile.png            手机网页截图
```

### 打包便携版

在装有带 tcl/tk 的 Python 3.8 及以上版本的电脑上运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\build_portable.ps1
```

需要指定解释器时加 `-PythonExe "C:\Python314\python.exe"`。脚本把标准库、Tcl/Tk 与 `AEGIS.exe` 启动器收进 `dist\AEGIS-LAN-Share\`，再打成 `dist\AEGIS-LAN-Share.zip`。发布时把 ZIP 上传到 GitHub Releases，源码仓库里不放运行时。`dist\` 已在 `.gitignore` 中忽略。

### 第三方组件

Fusion Pixel 字体来自 [TakWolf/fusion-pixel-font](https://github.com/TakWolf/fusion-pixel-font)，按 SIL Open Font License 1.1 使用。许可证全文见 [`assets/FusionPixel-OFL.txt`](assets/FusionPixel-OFL.txt)。

### 许可证

代码按 MIT License 发布，详见 [`LICENSE`](LICENSE)。字体遵循 SIL Open Font License 1.1。
