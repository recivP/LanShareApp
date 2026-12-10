# A.E.G.I.S. 便携版构建脚本
# 生成 dist\AEGIS-LAN-Share 目录与 dist\AEGIS-LAN-Share.zip。
# 目标电脑无需安装 Python，解压后双击 AEGIS.exe 即可。
[CmdletBinding()]
param(
    [string]$PythonRoot,
    [string]$PythonExe
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path

$distRoot = Join-Path $root 'dist'
$stageDir = Join-Path $distRoot 'AEGIS-LAN-Share'
$zipPath = Join-Path $distRoot 'AEGIS-LAN-Share.zip'
$appSource = Join-Path $root 'lan_share_app.pyw'
$assetsSource = Join-Path $root 'assets'
$installSource = Join-Path $root 'install.ps1'
$launcherSource = Join-Path $root 'tools\AegisLauncher.cs'
$iconPath = Join-Path $assetsSource 'app.ico'

function Write-Step {
    param([string]$Message)
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Test-PythonWithTk {
    param([string]$Exe)
    if (-not $Exe -or -not (Test-Path -LiteralPath $Exe)) { return $false }
    & $Exe -c "import sys, tkinter; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" 2>$null | Out-Null
    return $LASTEXITCODE -eq 0
}

function Find-BuildPython {
    $candidates = New-Object System.Collections.Generic.List[string]

    if ($PythonExe) {
        $candidates.Add($PythonExe)
    } elseif ($PythonRoot) {
        $candidates.Add((Join-Path $PythonRoot 'python.exe'))
    } else {
        $pyLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
        if ($pyLauncher) {
            $printed = & $pyLauncher.Source -3 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $printed) {
                $candidates.Add("$printed".Trim())
            }
        }

        $onPath = Get-Command python.exe -ErrorAction SilentlyContinue
        if ($onPath) {
            $candidates.Add($onPath.Source)
        }

        $programs = Join-Path $env:LOCALAPPDATA 'Programs\Python'
        if (Test-Path -LiteralPath $programs) {
            Get-ChildItem -LiteralPath $programs -Directory -Filter 'Python3*' |
                Sort-Object Name -Descending |
                ForEach-Object { $candidates.Add((Join-Path $_.FullName 'python.exe')) }
        }
    }

    foreach ($candidate in $candidates) {
        if (Test-PythonWithTk $candidate) {
            return (Resolve-Path -LiteralPath $candidate).Path
        }
    }

    throw '未找到带 tkinter 的 Python 3.8 及以上版本。请用 -PythonExe 指定 python.exe 的完整路径。'
}

function Copy-Mirror {
    param([string]$SourceDir, [string]$TargetDir, [string[]]$ExcludeDirs, [switch]$SkipBytecode)
    if (-not (Test-Path -LiteralPath $SourceDir)) {
        throw "运行时缺少目录：$SourceDir"
    }
    New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null

    $arguments = @($SourceDir, $TargetDir, '*.*', '/E', '/R:1', '/W:1', '/NFL', '/NDL', '/NJH', '/NJS', '/NP')
    if ($ExcludeDirs) {
        $arguments += '/XD'
        $arguments += $ExcludeDirs
    }
    if ($SkipBytecode) {
        $arguments += '/XF'
        $arguments += @('*.pyc', '*.pyo')
    }

    & robocopy.exe @arguments | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy 复制失败（退出码 $LASTEXITCODE）：$SourceDir"
    }
}

$python = Find-BuildPython
Write-Step "使用 Python：$python"
$pythonDir = Split-Path -Parent $python

foreach ($required in 'pythonw.exe', 'python3.dll', 'DLLs', 'Lib', 'tcl', 'LICENSE.txt') {
    $path = Join-Path $pythonDir $required
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Python 目录缺少 $required，无法打包便携运行时：$pythonDir"
    }
}

Write-Step '清理 dist 目录'
if (Test-Path -LiteralPath $distRoot) {
    $resolvedDist = (Resolve-Path -LiteralPath $distRoot).Path
    if ($resolvedDist -ne (Join-Path $root 'dist')) {
        throw "dist 目录解析异常，已停止：$resolvedDist"
    }
    Remove-Item -LiteralPath $resolvedDist -Recurse -Force
}
New-Item -ItemType Directory -Path $stageDir -Force | Out-Null

$runtimeDir = Join-Path $stageDir 'runtime'
New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null

Write-Step '复制 Python 运行时'
foreach ($file in 'python.exe', 'pythonw.exe', 'python3.dll', 'LICENSE.txt') {
    Copy-Item -LiteralPath (Join-Path $pythonDir $file) -Destination $runtimeDir -Force
}
Get-ChildItem -LiteralPath $pythonDir -Filter 'python3*.dll' -File |
    Where-Object { $_.Name -ne 'python3.dll' } |
    ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $runtimeDir -Force }
Get-ChildItem -LiteralPath $pythonDir -Filter 'vcruntime*.dll' -File |
    ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $runtimeDir -Force }

Write-Step '复制 DLLs / 标准库 / Tcl-Tk（跳过 pip 与其他开发组件）'
Copy-Mirror (Join-Path $pythonDir 'DLLs') (Join-Path $runtimeDir 'DLLs') -SkipBytecode
Copy-Mirror (Join-Path $pythonDir 'Lib') (Join-Path $runtimeDir 'Lib') -SkipBytecode -ExcludeDirs @(
    'site-packages', 'test', 'idlelib', 'turtledemo', 'ensurepip', 'venv', '__phello__', '__pycache__'
)
Copy-Mirror (Join-Path $pythonDir 'tcl') (Join-Path $runtimeDir 'tcl') -ExcludeDirs @('demos')

Get-ChildItem -LiteralPath $runtimeDir -Recurse -Directory -Filter '__pycache__' |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force }
Get-ChildItem -LiteralPath (Join-Path $runtimeDir 'DLLs') -File -Filter '_test*.pyd' |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force }

$runtimeFiles = Get-ChildItem -LiteralPath $runtimeDir -Recurse -File | Measure-Object -Property Length -Sum
if ($runtimeFiles.Count -lt 1500 -or $runtimeFiles.Sum -lt 20MB) {
    throw "运行时复制不完整，只有 $($runtimeFiles.Count) 个文件。"
}

Write-Step '复制应用文件'
Copy-Item -LiteralPath $appSource -Destination $stageDir -Force
Copy-Item -LiteralPath $assetsSource -Destination $stageDir -Recurse -Force
if (Test-Path -LiteralPath $installSource) {
    Copy-Item -LiteralPath $installSource -Destination $stageDir -Force
}

Write-Step '编译启动器 AEGIS.exe'
$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $csc)) {
    $csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe'
}
if (-not (Test-Path -LiteralPath $csc)) {
    throw '未找到 .NET Framework 4 的 csc.exe，无法编译启动器。Windows 10/11 默认自带。'
}
& $csc /nologo /target:winexe /platform:anycpu /optimize+ /codepage:65001 /r:System.Windows.Forms.dll /win32icon:$iconPath /out:"$(Join-Path $stageDir 'AEGIS.exe')" $launcherSource
if ($LASTEXITCODE -ne 0) {
    throw "启动器编译失败，csc 退出码 $LASTEXITCODE"
}

Write-Step '写入便携版说明'
$readmeLines = @(
    'A.E.G.I.S. — Portable',
    'Amber Endpoint Gateway for Intranet Sharing',
    '',
    '[Launch]',
    'Extract the complete folder and double-click AEGIS.exe.',
    'Allow private network access when Windows Firewall asks.',
    'Run install.ps1 to add a desktop shortcut (optional).',
    '',
    '[No Python required]',
    'The runtime folder contains Python and Tcl/Tk. The target PC needs no Python install and no extra dependencies.',
    '',
    '[Shared folder]',
    'Default D:\Share. Created when missing, reused when present.',
    'Falls back to %USERPROFILE%\Share when there is no D: drive.',
    '',
    '[Access]',
    'The window shows an address such as http://192.168.x.x:8765.',
    'Connect the phone and the PC to the same Wi-Fi or phone hotspot, then open that address in the phone browser.',
    '',
    '[Stop]',
    'Click STOP SHARING in the window. Closing the window also stops sharing.',
    '',
    '[Notes]',
    'Read-only browsing and downloads. Shared files are never changed or deleted.',
    'Windows 10 / 11 only.',
    'The unsigned AEGIS.exe may trigger SmartScreen. Choose "More info" then "Run anyway".',
    '',
    '[Troubleshooting]',
    'Missing runtime: extract the complete ZIP and keep AEGIS.exe and runtime in the same folder.',
    'Address does not open: check that both devices are on the same network and allow private-network access in the firewall.',
    '',
    '---------------- 中文 ----------------',
    '',
    'A.E.G.I.S. 便携版 · 琥珀端点 · 内网共享网关',
    '',
    '【启动】',
    '完整解压后双击 AEGIS.exe。首次运行若出现 Windows 防火墙提示，请允许专用网络访问。',
    '双击 install.ps1 可以在桌面创建快捷方式（可选）。',
    '',
    '【不需要 Python】',
    '本目录的 runtime 已包含 Python 与 Tcl/Tk，目标电脑无需安装 Python 或任何依赖。',
    '',
    '【共享目录】',
    '默认 D:\Share。目录不存在会自动创建，已存在则直接使用其中文件。',
    '没有 D 盘时使用 %USERPROFILE%\Share。',
    '',
    '【访问】',
    '窗口会显示形如 http://192.168.x.x:8765 的网址。',
    '手机与电脑连在同一个 Wi-Fi 或手机热点后，在手机浏览器打开该网址即可。',
    '',
    '【关闭】',
    '点击窗口里的「STOP SHARING」。直接关掉窗口也会停止共享。',
    '',
    '【注意】',
    '只读浏览与下载，程序不会修改或删除共享目录里的文件。',
    '仅支持 Windows 10 / 11。',
    '未签名的 AEGIS.exe 可能触发 SmartScreen，选择「更多信息 → 仍要运行」。',
    '',
    '【排错】',
    '提示缺少 runtime：请确认整个文件夹解压完整，AEGIS.exe 与 runtime 目录必须放在一起。',
    '网址打不开：确认手机与电脑在同一网络，并允许防火墙的专用网络访问。'
)
[System.IO.File]::WriteAllText((Join-Path $stageDir 'README.txt'), ($readmeLines -join "`r`n"), (New-Object System.Text.UTF8Encoding($true)))

Write-Step '自检打包后的运行时'
$packedPython = Join-Path $runtimeDir 'python.exe'
$savedHome = $env:PYTHONHOME
$savedPath = $env:PYTHONPATH
$env:PYTHONHOME = $null
$env:PYTHONPATH = $null
try {
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $version = & $packedPython -B -c "import sys, tkinter, http.server; print(sys.version.split()[0], tkinter.TkVersion, sys.prefix)" 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "打包后的运行时无法加载 tkinter：$version"
    }
    Write-Host "    $version"
} finally {
    $env:PYTHONHOME = $savedHome
    $env:PYTHONPATH = $savedPath
}

Write-Step '清理缓存文件'
Get-ChildItem -LiteralPath $runtimeDir -Recurse -Directory -Filter '__pycache__' |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force }
Get-ChildItem -LiteralPath $runtimeDir -Recurse -File |
    Where-Object { $_.Extension -eq '.pyc' -or $_.Extension -eq '.pyo' } |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force }

Write-Step '压缩发布包'
Compress-Archive -LiteralPath $stageDir -DestinationPath $zipPath -CompressionLevel Optimal
if (-not (Test-Path -LiteralPath $zipPath)) {
    throw '压缩失败，未生成 ZIP。'
}

$stageSize = (Get-ChildItem -LiteralPath $stageDir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
$zipSize = (Get-Item -LiteralPath $zipPath).Length / 1MB

Write-Host ''
Write-Host '便携版已生成。' -ForegroundColor Green
Write-Host ("  目录：{0}  ({1:N1} MB)" -f $stageDir, $stageSize)
Write-Host ("  压缩包：{0}  ({1:N1} MB)" -f $zipPath, $zipSize)
Write-Host ''
Write-Host '把 AEGIS-LAN-Share.zip 上传到 GitHub Releases，用户解压后双击 AEGIS.exe 即可使用。'