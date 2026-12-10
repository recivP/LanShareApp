# A.E.G.I.S. 局域网分享 · 桌面快捷方式安装脚本
$ErrorActionPreference = 'Stop'

$root = $PSScriptRoot
$app = Join-Path $root 'lan_share_app.pyw'
$icon = Join-Path $root 'assets\app.ico'
$launcher = Join-Path $root 'AEGIS.exe'

if (-not (Test-Path -LiteralPath $app)) {
    throw "找不到主程序：$app"
}
if (-not (Test-Path -LiteralPath $icon)) {
    throw "找不到应用图标：$icon"
}

function Test-AppPython {
    param([string]$PythonExe)
    if (-not $PythonExe -or -not (Test-Path -LiteralPath $PythonExe)) {
        return $false
    }
    & $PythonExe -c "import sys, tkinter; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" 2>$null | Out-Null
    return $LASTEXITCODE -eq 0
}

$target = $null
$shortcutArguments = ''

# 便携版：目录里有 AEGIS.exe 时直接指向随包运行时，系统无需安装 Python。
if (Test-Path -LiteralPath $launcher) {
    $target = $launcher
} else {
    $pythonw = $null

    $pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pythonCommand) {
        $pythonExe = $pythonCommand.Source
        $candidate = Join-Path (Split-Path -Parent $pythonExe) 'pythonw.exe'
        if ((Test-AppPython $pythonExe) -and (Test-Path -LiteralPath $candidate)) {
            $pythonw = $candidate
        }
    }

    if (-not $pythonw) {
        $pyCommand = Get-Command py.exe -ErrorAction SilentlyContinue
        if ($pyCommand) {
            $pythonExe = & $pyCommand.Source -3 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $pythonExe) {
                $pythonExe = "$pythonExe".Trim()
                if (Test-AppPython $pythonExe) {
                    $candidate = Join-Path (Split-Path -Parent $pythonExe) 'pythonw.exe'
                    if (Test-Path -LiteralPath $candidate) {
                        $pythonw = $candidate
                    } else {
                        $pythonw = $pythonExe
                    }
                }
            }
        }
    }

    if (-not $pythonw) {
        Write-Host '未找到可用的 Python 3.8 及以上版本。' -ForegroundColor Yellow
        Write-Host '如果下载的是源码版，请从 https://www.python.org/downloads/windows/ 安装 Python，'
        Write-Host '安装时保留 tcl/tk 组件，并勾选 Add python.exe to PATH。'
        Write-Host '也可以改用 Release 里的便携版 AEGIS-LAN-Share.zip，解压后不需要 Python。'
        exit 1
    }

    $target = $pythonw
    $shortcutArguments = '"' + $app + '"'
}

$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop 'A.E.G.I.S. 局域网分享.lnk'
$legacyPath = Join-Path $desktop '局域网分享.lnk'

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $target
$shortcut.Arguments = $shortcutArguments
$shortcut.WorkingDirectory = $root
$shortcut.IconLocation = $icon + ',0'
$shortcut.Description = 'A.E.G.I.S. 局域网分享'
$shortcut.WindowStyle = 1
$shortcut.Save()

if ((Test-Path -LiteralPath $legacyPath) -and ($legacyPath -ne $shortcutPath)) {
    Remove-Item -LiteralPath $legacyPath -Force
}

$check = $shell.CreateShortcut($shortcutPath)
Write-Host ''
Write-Host 'A.E.G.I.S. 快捷方式已就绪。' -ForegroundColor Green
Write-Host "  位置：$shortcutPath"
Write-Host "  目标：$($check.TargetPath)"
Write-Host "  图标：$icon"
Write-Host ''
Write-Host '双击桌面图标即可启动。首次运行如出现 Windows 防火墙提示，请允许专用网络访问。'
