# A.E.G.I.S.

**Amber Endpoint Gateway for Intranet Sharing**

**琥珀端点 · 内网共享网关**

![A.E.G.I.S. 桌面界面](docs/screenshot.png)

把 Windows 电脑上的一个文件夹变成局域网文件站。启动程序后，同一网络中的手机、平板和其他电脑可以用浏览器浏览目录并下载文件。整个程序只依赖 Python 标准库。

名称取自希腊神话中的埃癸斯神盾。A.E.G.I.S. 同时对应 Amber Endpoint Gateway for Intranet Sharing，界面品牌写作 `AEGIS//SHARE`。

## 功能

- 启动后自动开启共享，窗口直接显示可访问的局域网网址。
- 一键复制网址、刷新文件列表、关闭共享。
- 中文与 English 界面切换，桌面窗口和网页都支持，选择会被记住。
- 只读文件站，支持多级目录浏览与文件下载。
- 默认端口 `8765`。端口被占用时自动尝试后续 15 个端口，界面显示实际端口。
- 每 5 秒检查网络地址。切换 Wi-Fi、连接手机热点或 VPN 地址变化后，网址自动更新。
- 单实例运行。重复启动会唤回已经打开的窗口。
- 琥珀 CRT、终端与示波器风格界面，桌面和网页共用 Fusion Pixel 像素字体。

## 快速开始

### 便携版（推荐）

从 Releases 下载 `AEGIS-LAN-Share.zip`（约 15 MB），解压到任意目录，双击 `AEGIS.exe`。

- 目标电脑不需要安装 Python，压缩包里的 `runtime` 已包含 Python 与 Tcl/Tk。
- 想要桌面图标时，双击解压目录里的 `install.ps1`，快捷方式会直接指向 `AEGIS.exe`。
- 首次运行 Windows 会弹出防火墙提示，提示中的应用名显示为 Python，请允许专用网络访问。

### 源码版（需要 Python）

环境要求：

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

## 共享目录

> 默认共享 `D:\Share`。目录不存在时，程序启动会自动创建。目录已经存在时直接复用，不重命名，也不清理里面的文件。

没有 `D:` 盘时，默认目录回退为 `%USERPROFILE%\Share`。

需要换目录时设置环境变量：

```powershell
$env:LAN_SHARE_DIR = 'E:\Public'
pythonw .\lan_share_app.pyw
```

## 端口与网络

默认监听 `8765`。端口被占用时依次尝试 `8766` 到 `8780`，桌面窗口和网页都会显示实际端口。需要固定端口时设置：

```powershell
$env:LAN_SHARE_PORT = '9000'
pythonw .\lan_share_app.pyw
```

手机开启热点，电脑连接该热点时，手机和电脑处在同一个局域网。程序会识别热点网段，例如 iPhone 热点常见的 `172.20.10.x`。手机浏览器打开窗口显示的网址即可访问。

Windows 首次运行如果弹出防火墙提示，请允许专用网络访问。便携版的提示发布者显示为 Python Software Foundation，这是随包 `runtime\pythonw.exe` 的签名，属正常现象。部分公共 Wi-Fi 启用了客户端隔离，设备之间可能无法互访，可以改用手机热点。

程序会识别所有私有 IPv4 地址，优先选择物理 Wi-Fi 或有线网卡，VPN 与常见虚拟网卡会被降权。网络地址变化后不需要重启共享。

## 界面操作

| 操作 | 桌面窗口 | 网页 |
| --- | --- | --- |
| 启动共享 | 「启动共享」 | 启动程序时自动开启 |
| 复制网址 | 「复制网址」 | 浏览器地址栏中的网址 |
| 刷新列表 | 「刷新列表」 | 「刷新列表」 |
| 关闭共享 | 「关闭共享」 | 在桌面窗口关闭 |
| 切换语言 | 「ENGLISH」或「中文」 | 右上角「EN」或「中文」 |

## 配置

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `LAN_SHARE_DIR` | `D:\Share` | 共享目录。没有 `D:` 盘时使用 `%USERPROFILE%\Share` |
| `LAN_SHARE_PORT` | `8765` | 首选端口，范围 `1024` 到 `65535` |

设置与日志位于 `%LOCALAPPDATA%\AEGIS-LAN-Share\`，日志文件为 `LanShare.log`。

## 安全边界

服务只提供目录浏览和文件下载，不提供上传、删除或改名接口。请求会拒绝路径穿越、Windows 保留设备名与 NTFS 数据流后缀。每个响应带有 CSP 与 `nosniff` 头。

共享范围仅限 `LAN_SHARE_DIR` 指向的目录。请只共享你愿意让同一网络内其他设备读取的文件。

## 项目结构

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

## 打包便携版

在装有带 tcl/tk 的 Python 3.8 及以上版本的电脑上运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\build_portable.ps1
```

需要指定解释器时加 `-PythonExe "C:\Python314\python.exe"`。脚本把标准库、Tcl/Tk 与 `AEGIS.exe` 启动器收进 `dist\AEGIS-LAN-Share\`，再打成 `dist\AEGIS-LAN-Share.zip`。发布时把 ZIP 上传到 GitHub Releases，源码仓库里不放运行时。`dist\` 已在 `.gitignore` 中忽略。

## 第三方组件

Fusion Pixel 字体来自 [TakWolf/fusion-pixel-font](https://github.com/TakWolf/fusion-pixel-font)，按 SIL Open Font License 1.1 使用。许可证全文见 [`assets/FusionPixel-OFL.txt`](assets/FusionPixel-OFL.txt)。

## English

A.E.G.I.S. stands for **Amber Endpoint Gateway for Intranet Sharing**. It turns a Windows folder into a read-only LAN file site that phones, tablets and other computers can open in a browser.

The recommended download is `AEGIS-LAN-Share.zip` from Releases. Extract it and double-click `AEGIS.exe`. The bundled runtime already contains Python and Tcl/Tk, so the target PC needs no Python install. Windows shows a firewall prompt on first launch with the publisher named Python Software Foundation, which is the bundled `pythonw.exe`.

Running from source requires Windows 10 or 11 with Python 3.8 or newer. No pip packages are needed.

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

The installer creates a desktop shortcut. You can also run `pythonw .\lan_share_app.pyw` directly.

The default share is `D:\Share`. It is created on launch when missing and reused when it already exists. Without a `D:` drive the app falls back to `%USERPROFILE%\Share`. Set `LAN_SHARE_DIR` to use another folder.

The default port is `8765`, with automatic fallback across the next 15 ports. Set `LAN_SHARE_PORT` to choose a preferred port. A phone hotspot counts as a LAN, and the app refreshes its advertised address every 5 seconds after network changes.

The desktop window provides start, copy URL, refresh and stop actions. The language button switches the desktop and web UI between Chinese and English.

## License

代码按 MIT License 发布，详见 [`LICENSE`](LICENSE)。字体遵循 SIL Open Font License 1.1。