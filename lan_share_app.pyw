import ctypes
import html
import ipaddress
import json
import logging
import math
import os
import queue
import random
import socket
import stat
import threading
import time
import urllib.request
import webbrowser
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tkinter as tk
import tkinter.font as tkfont
from urllib.parse import parse_qs, quote, unquote, urlsplit

APP_TITLE = "A.E.G.I.S. 局域网分享"
BRAND = "AEGIS//SHARE"
APP_ID = "Aegis.LanShare.App"
MUTEX_NAME = "Local\\AegisLanShare.App"
DEFAULT_PORT = 8765
PORT_ATTEMPTS = 16
APP_DIR = Path(__file__).resolve().parent
ASSETS_DIR = APP_DIR / "assets"
LOG_PATH = Path(os.environ.get("LOCALAPPDATA", str(APP_DIR))) / "AEGIS-LAN-Share" / "LanShare.log"
SETTINGS_PATH = LOG_PATH.parent / "settings.json"
UTF8 = "utf-8"
FONT_PATH = ASSETS_DIR / "FusionPixel.otf"
ICON_PATH = ASSETS_DIR / "app.ico"
WEB_ICON_PATH = ASSETS_DIR / "icon_64.png"
FONT_FAMILY = "Fusion Pixel 12px Mono zh-Hans"
DEFAULT_LANG = "en"
LANGS = ("en", "zh")


def _configured_port():
    try:
        value = int(os.environ.get("LAN_SHARE_PORT", str(DEFAULT_PORT)))
    except ValueError:
        return DEFAULT_PORT
    return value if 1024 <= value <= 65535 else DEFAULT_PORT


def _resolve_share_root():
    # 默认共享目录为 D:\Share。目录不存在时自动创建，已存在则直接复用，
    # 不改名、不清理其中文件。没有 D: 盘时回退到用户目录下的 Share。
    configured = os.environ.get("LAN_SHARE_DIR", "").strip()
    if configured:
        expanded = os.path.expandvars(os.path.expanduser(configured))
        return Path(expanded).resolve()
    if Path("D:/").exists():
        return Path(r"D:\Share")
    return (Path.home() / "Share").resolve()


PREFERRED_PORT = _configured_port()
SHARE_ROOT = _resolve_share_root()

TEXT = {
    "zh": {
        "app_title": "A.E.G.I.S. 局域网分享",
        "brand_sub": "琥珀端点 · 内网共享网关",
        "access": "接入地址 / ACCESS",
        "no_lan": "未连接到局域网",
        "share_off": "— 共享未启动 —",
        "meta": "端口 %d · 目录 %s · %02d 项",
        "dir_note": "分享目录 %s · 缺失时自动创建",
        "online_sharing": "ONLINE 共享中",
        "standby": "STANDBY 待机",
        "btn_start": "启动共享",
        "btn_copy": "复制网址",
        "btn_refresh": "刷新列表",
        "btn_stop": "关闭共享",
        "btn_lang": "ENGLISH",
        "files_title": "文件清单",
        "files_suffix": "/ FILES",
        "col_name": "名称",
        "col_type": "类型",
        "col_size": "大小",
        "col_time": "修改时间",
        "empty_dir": "共享目录为空",
        "foot_line": "局域网内设备可浏览与下载 · 端口 %d",
        "notice_init": "正在建立本地节点",
        "notice_idle": "共享未启动 · 等待指令",
        "notice_port_busy": "端口 %d–%d 均被占用 · 请关闭占用程序后重试",
        "notice_port_fallback": "共享已开启 · %02d 项就绪 · 端口已切换至 %d",
        "notice_network_changed": "网络地址已更新 · %s",
        "notice_start_fail": "无法启动共享服务 · %s",
        "notice_ready": "共享已开启 · %02d 项已就绪 · 等待接入",
        "notice_no_ip": "共享已开启 · 当前没有可用的局域网地址",
        "notice_stopped": "共享已关闭 · 现有下载连接已断开",
        "notice_not_running": "共享尚未启动 · 没有可复制的网址",
        "notice_no_addr": "未找到局域网地址 · 请检查网络连接",
        "notice_copied": "网址已复制到剪贴板 · %s",
        "notice_read_fail": "无法读取共享目录 · %s",
        "notice_refresh_off": "列表已刷新 · %02d 项 · 共享当前未启动",
        "notice_refresh_noip": "列表已刷新 · 未找到局域网地址",
        "notice_checking": "正在校验共享节点…",
        "notice_refresh_ok": "列表已刷新 · %02d 项 · 节点响应 %d",
        "notice_refresh_fail": "列表已刷新 · 节点校验失败 · %s",
        "notice_ui_error": "界面发生异常 · %s",
        "err_no_root": "共享目录不存在：%s",
        "err_reparse": "共享目录不能是快捷方式或链接",
        "err_create_root": "无法创建共享目录：%s",
        "dlg_start_fail": "局域网分享启动失败，详情已写入日志。",
        "web_root_title": "共享目录",
        "web_empty": "目录为空",
        "web_up": "上级目录",
        "web_refresh": "刷新列表",
        "web_hint": "同一局域网内的设备可直接访问",
        "web_files_tag": "文件清单 / FILES",
        "web_foot": "局域网内可浏览与下载",
        "web_lang_label": "EN",
        "web_lang_title": "Switch to English",
    },
    "en": {
        "app_title": "A.E.G.I.S. LAN Share",
        "brand_sub": "AMBER ENDPOINT · INTRANET SHARING",
        "access": "ACCESS ADDRESS",
        "no_lan": "NO LAN ADDRESS",
        "share_off": "— SHARE OFFLINE —",
        "meta": "PORT %d · DIR %s · %02d ITEMS",
        "dir_note": "SHARE DIR %s · CREATED IF MISSING",
        "online_sharing": "ONLINE SHARING",
        "standby": "STANDBY",
        "btn_start": "START SHARING",
        "btn_copy": "COPY URL",
        "btn_refresh": "REFRESH",
        "btn_stop": "STOP SHARING",
        "btn_lang": "中文",
        "files_title": "FILES",
        "files_suffix": "",
        "col_name": "NAME",
        "col_type": "TYPE",
        "col_size": "SIZE",
        "col_time": "MODIFIED",
        "empty_dir": "DIRECTORY EMPTY",
        "foot_line": "BROWSE AND DOWNLOAD ON THIS LAN · PORT %d",
        "notice_init": "BRINGING UP LOCAL NODE",
        "notice_idle": "SHARING OFF · AWAITING COMMAND",
        "notice_port_busy": "PORTS %d–%d ARE IN USE · CLOSE THE CONFLICTING APP AND RETRY",
        "notice_port_fallback": "SHARING ON · %02d ITEMS · SWITCHED TO PORT %d",
        "notice_network_changed": "NETWORK ADDRESS UPDATED · %s",
        "notice_start_fail": "SHARE SERVICE FAILED · %s",
        "notice_ready": "SHARING ON · %02d ITEMS READY · AWAITING CLIENTS",
        "notice_no_ip": "SHARING ON · NO LAN ADDRESS AVAILABLE",
        "notice_stopped": "SHARING OFF · ACTIVE DOWNLOADS DISCONNECTED",
        "notice_not_running": "SHARING IS OFF · NOTHING TO COPY",
        "notice_no_addr": "NO LAN ADDRESS · CHECK THE NETWORK",
        "notice_copied": "URL COPIED · %s",
        "notice_read_fail": "CANNOT READ SHARE FOLDER · %s",
        "notice_refresh_off": "REFRESHED · %02d ITEMS · SHARING IS OFF",
        "notice_refresh_noip": "REFRESHED · NO LAN ADDRESS",
        "notice_checking": "VERIFYING SHARE NODE…",
        "notice_refresh_ok": "REFRESHED · %02d ITEMS · NODE RESPONSE %d",
        "notice_refresh_fail": "REFRESHED · NODE CHECK FAILED · %s",
        "notice_ui_error": "UI ERROR · %s",
        "err_no_root": "Share folder not found: %s",
        "err_reparse": "Share folder cannot be a shortcut or link",
        "err_create_root": "Cannot create share folder: %s",
        "dlg_start_fail": "LAN Share failed to start. Details were written to the log.",
        "web_root_title": "Directory",
        "web_empty": "Empty directory",
        "web_up": "Parent",
        "web_refresh": "REFRESH",
        "web_hint": "Devices on this LAN can open it directly",
        "web_files_tag": "FILE LIST",
        "web_foot": "BROWSE AND DOWNLOAD ON THIS LAN",
        "web_lang_label": "中文",
        "web_lang_title": "切换到中文",
    },
}

_LANG_LOCK = threading.Lock()
_LANG = None


def _load_saved_lang():
    try:
        with SETTINGS_PATH.open(encoding=UTF8) as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return DEFAULT_LANG
    value = data.get("lang") if isinstance(data, dict) else None
    return value if value in LANGS else DEFAULT_LANG


def current_lang():
    global _LANG
    with _LANG_LOCK:
        if _LANG is None:
            _LANG = _load_saved_lang()
        return _LANG


def set_lang(lang):
    global _LANG
    if lang not in LANGS:
        return
    with _LANG_LOCK:
        _LANG = lang
    try:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with SETTINGS_PATH.open("w", encoding=UTF8) as handle:
            json.dump({"lang": lang}, handle)
    except OSError:
        logging.exception("保存语言设置失败")


def t(key, lang=None):
    table = TEXT.get(lang or current_lang(), TEXT[DEFAULT_LANG])
    return table.get(key, TEXT[DEFAULT_LANG].get(key, key))

CRT_BG = "#151910"
CRT_EDGE = "#0c0f08"
AMBER_TEXT = "#ffb65c"
AMBER = "#ff9e38"
AMBER_DIM = "#cd914f"
AMBER_LINE = "#ad692e"
AMBER_FAINT = "#494031"
AMBER_PULSE = "#ffc06a"
AMBER_HALO = "#5e3f1c"
AMBER_DARK = "#33280f"
WAVE = "#5d421d"
GRID = "#2b271a"
ROW_RULE = "#221f14"
SCAN = "#101309"

STAGE_PALETTES = (
    {
        "text": "#6d4b23", "dim": "#4f3a1f", "line": "#3b3120", "accent": "#5a3d1b",
        "faint": "#2c2517", "halo": "#2a1d0d", "wave": "#2c2112",
    },
    {
        "text": "#b6803f", "dim": "#8f6736", "line": "#6f4d27", "accent": "#a76f31",
        "faint": "#40361f", "halo": "#432e14", "wave": "#43301a",
    },
    {
        "text": AMBER_TEXT, "dim": AMBER_DIM, "line": AMBER_LINE, "accent": AMBER,
        "faint": AMBER_FAINT, "halo": AMBER_HALO, "wave": WAVE,
    },
)

_NOISE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180">'
    '<filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" stitchTiles="stitch"/>'
    '<feColorMatrix values="0 0 0 0 0.52 0 0 0 0 0.54 0 0 0 0 0.40 0 0 0 0.09 0"/></filter>'
    '<rect width="180" height="180" filter="url(#n)"/></svg>'
)
NOISE_URI = "data:image/svg+xml;charset=utf-8," + quote(_NOISE_SVG, safe="")

CRT_CSS = """@font-face{font-family:"Fusion Pixel";src:url("/__font/FusionPixel.otf") format("opentype");font-weight:400;font-style:normal;font-display:swap}
:root{--screen:#151910;--text:#ffb65c;--accent:#ff9e38;--dim:#cd914f;--line:#ad692e;--faint:#494031;--pulse:#ffc06a;--mono:"Fusion Pixel",monospace;--sans:"Fusion Pixel",monospace}
*{box-sizing:border-box;margin:0;padding:0}
html{background:var(--screen);-webkit-text-size-adjust:100%;font-synthesis:none}
body{min-height:100vh;background:var(--screen);color:var(--text);font-family:var(--sans);font-size:12px;line-height:1.7;letter-spacing:0;text-shadow:0 0 2px rgba(255,145,40,.5),0 0 9px rgba(255,115,25,.22);overflow-x:hidden}
a{-webkit-tap-highlight-color:transparent}
.noise{position:fixed;inset:0;z-index:4;pointer-events:none;opacity:.5;background-image:url("__NOISE__");background-size:180px 180px}
body::before{content:"";position:fixed;inset:0;z-index:6;pointer-events:none;background:repeating-linear-gradient(0deg,rgba(0,0,0,.22) 0 1px,transparent 1px 4px)}
body::after{content:"";position:fixed;inset:0;z-index:5;pointer-events:none;background:radial-gradient(ellipse at 50% 46%,rgba(0,0,0,0) 0%,rgba(0,0,0,.15) 52%,rgba(0,0,0,.5) 100%)}
.beam{position:fixed;left:0;right:0;top:0;height:4vh;z-index:7;pointer-events:none;background:linear-gradient(180deg,rgba(255,160,65,0),rgba(255,160,65,.075) 45%,rgba(255,160,65,.02) 100%);animation:beam 17s linear infinite}
@keyframes beam{0%{transform:translateY(-6vh)}10.6%{transform:translateY(104vh)}100%{transform:translateY(104vh)}}
.boot{position:fixed;inset:0;z-index:20;background:var(--screen);overflow:hidden;animation:bootOut 2.5s steps(1,end) forwards;pointer-events:none}
.boot i{position:absolute;left:50%;top:50%;width:0;height:1px;background:var(--accent);box-shadow:0 0 8px rgba(255,158,56,.55);animation:bootLine .95s cubic-bezier(.33,.18,.66,.54) forwards}
.boot b{position:absolute;left:0;right:0;top:calc(50% + 16px);text-align:center;font:400 24px var(--mono);letter-spacing:0;color:var(--text);opacity:0;animation:bootText 1s cubic-bezier(.33,.18,.66,.54) .8s forwards}
@keyframes bootLine{from{width:0}to{width:68%}}
@keyframes bootText{from{opacity:0;transform:translateY(3px)}to{opacity:1;transform:none}}
@keyframes bootOut{0%{opacity:1;visibility:visible}99.9%{opacity:1}100%{opacity:0;visibility:hidden}}
.wrap{position:relative;z-index:3;max-width:900px;margin:0 auto;padding:calc(18px + env(safe-area-inset-top)) 20px calc(22px + env(safe-area-inset-bottom))}
.frame{position:fixed;inset:10px;border:1px solid var(--faint);z-index:8;pointer-events:none;animation:jitter 4.2s steps(1,end) infinite}
@keyframes jitter{0%,95%,100%{transform:none}95.3%{transform:translate(2px,-1px)}96.1%{transform:translate(-2px,1px)}96.9%{transform:translate(1px,0)}97.7%{transform:translate(-1px,0)}}
.top{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;padding:4px 0 10px;border-bottom:1px solid var(--line);position:relative}
.top:after{content:"";position:absolute;right:0;bottom:0;width:110px;height:4px;background:repeating-linear-gradient(90deg,var(--line) 0 1px,transparent 1px 12px)}
.brand{font:400 24px/1.25 var(--mono);letter-spacing:0;color:var(--text)}
.brand small{display:block;margin-top:5px;font:400 12px/1.5 var(--sans);letter-spacing:0;color:var(--dim)}
.state{font:400 12px var(--mono);letter-spacing:0;color:var(--dim);display:flex;gap:7px;align-items:center;white-space:nowrap}
.state i{width:7px;height:7px;background:var(--accent);box-shadow:0 0 6px rgba(255,158,56,.8)}
.lang{display:inline-flex;align-items:center;justify-content:center;min-height:32px;padding:0 10px;margin-left:4px;border:1px solid var(--line);color:var(--text);text-decoration:none;font:400 12px var(--mono);line-height:1}
.lang:active{color:var(--pulse);border-color:var(--pulse)}
.access{border-left:3px solid var(--accent);padding:14px 0 0 14px;margin:14px 0 0;border-bottom:1px solid var(--faint)}
.label{font:400 12px var(--mono);letter-spacing:0;color:var(--dim);text-transform:uppercase}
.url{font:400 24px/1.35 var(--mono);letter-spacing:0;color:var(--pulse);margin:8px 0 4px;overflow-wrap:anywhere;text-shadow:0 0 2px rgba(255,145,40,.7),0 0 10px rgba(255,115,25,.28)}
.sub{font:400 12px var(--mono);color:var(--dim);letter-spacing:0;padding-bottom:14px}
.scope{height:58px;border-top:1px solid var(--faint);overflow:hidden;position:relative}
.scope svg{width:100%;height:100%;display:block}
.scope .g{stroke:var(--line);stroke-width:1;stroke-opacity:.35;fill:none}
.scope .w{stroke:var(--accent);stroke-width:1.1;stroke-opacity:.55;fill:none}
.scope .roll{animation:roll 11s linear infinite}
@keyframes roll{from{transform:translateX(0)}to{transform:translateX(-600px)}}
.actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:16px 0 18px;border-bottom:1px solid var(--line)}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 22px;border:1px solid var(--line);color:var(--dim);background:transparent;border-radius:2px;font:400 12px var(--mono);letter-spacing:0;text-decoration:none;transition:color .15s linear,border-color .15s linear,box-shadow .15s linear}
.btn:active{color:var(--pulse);border-color:var(--pulse);box-shadow:0 0 12px rgba(255,158,56,.12)}
.btn.primary{color:var(--text);border-color:var(--accent)}
.hint{margin-left:auto;font:400 12px var(--mono);color:var(--dim);letter-spacing:0}
.files{padding-top:16px}
.files-head{display:flex;justify-content:space-between;align-items:baseline;padding-bottom:8px;border-bottom:1px solid var(--line)}
.files-head .tag{font:400 24px/1.25 var(--mono);letter-spacing:0;color:var(--text)}
.count{font:400 12px var(--mono);letter-spacing:0;color:var(--dim)}
.file{display:grid;grid-template-columns:minmax(0,1fr) 92px 138px;gap:10px;align-items:center;min-height:52px;padding:9px 2px;border-bottom:1px solid #262115;text-decoration:none;color:var(--text)}
.file.head{min-height:36px;font:400 12px var(--mono);letter-spacing:0;color:var(--dim);border-bottom:1px solid var(--faint);padding-top:8px}
.file.head span:not(:first-child){text-align:right}
.fname{font-size:12px;overflow-wrap:anywhere}
.file.dir .fname{color:var(--accent)}
.file.dir .fname:before{content:"\\25B8  ";font-family:var(--mono);color:var(--accent)}
.fsize,.ftime{font:400 12px var(--mono);color:var(--dim);text-align:right}
.foot{display:flex;justify-content:space-between;gap:12px;margin-top:18px;font:400 12px var(--mono);letter-spacing:0;color:var(--dim)}
.foot span{white-space:nowrap}.foot span.mid{min-width:0;overflow:hidden;text-overflow:ellipsis}
@media (max-width:640px){.wrap{padding-left:16px;padding-right:16px}.top{flex-wrap:nowrap;align-items:flex-start;gap:10px}.brand{flex:1 1 auto;min-width:0}.brand small{overflow-wrap:anywhere}.state{flex:0 0 auto;margin-left:0;margin-top:2px}.foot{flex-direction:column;align-items:flex-start;gap:4px}.foot span{white-space:normal;overflow-wrap:anywhere}.foot span.mid{overflow:visible;text-overflow:clip}.hint{display:none}.file{grid-template-columns:minmax(0,1fr) auto}.fsize,.file.head .fsize{display:none}.ftime{font-size:12px}.actions{gap:8px}.btn{flex:0 0 auto;padding:0 14px}}
@media (max-width:520px){.brand{font-size:20px}.file{grid-template-columns:minmax(0,1fr);gap:2px;min-height:0;padding:10px 2px}.file.head{display:none}.ftime{grid-column:1;grid-row:2;text-align:left;color:var(--faint)}}
@media (prefers-reduced-motion:reduce){.beam,.frame,.scope .roll{animation:none}.boot,.beam{display:none}}
"""


def configure_logging():
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.FileHandler(str(LOG_PATH), encoding=UTF8)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)


def set_windows_app_identity():
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        logging.exception("设置应用标识失败")


def prepare_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            logging.exception("设置 DPI 感知失败")


def load_pixel_font():
    if not FONT_PATH.is_file():
        logging.warning("像素字体缺失：%s", FONT_PATH)
        return False
    try:
        added = ctypes.windll.gdi32.AddFontResourceExW(str(FONT_PATH), 0x10, 0)
    except Exception:
        logging.exception("注册像素字体失败")
        return False
    if not added:
        logging.warning("像素字体注册失败：%s", FONT_PATH)
        return False
    logging.info("像素字体已注册：%s", FONT_FAMILY)
    return True


def acquire_single_instance():
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if kernel32.GetLastError() != 183:
        return handle

    user32 = ctypes.windll.user32
    user32.FindWindowW.restype = ctypes.c_void_p
    hwnd = user32.FindWindowW(None, APP_TITLE)
    if not hwnd:
        hwnd = user32.FindWindowW(None, TEXT["en"]["app_title"])
    if hwnd:
        user32.ShowWindow(ctypes.c_void_p(hwnd), 9)
        user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    return None


def animations_enabled():
    try:
        flag = ctypes.c_int(1)
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(flag), 0)
        return bool(flag.value)
    except Exception:
        return True


def is_usable_lan_ip(value):
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    return (
        address.version == 4
        and address.is_private
        and not address.is_loopback
        and not address.is_link_local
        and not address.is_unspecified
    )


_LAN_CACHE = []
_LAN_CACHE_AT = 0.0


def get_lan_addresses(force=False):
    """Return usable IPv4 addresses, most likely LAN address first.

    UDP connect does not send traffic. It only asks Windows which local
    interface would carry the default route, which also works while offline
    as long as a route exists. Hostname lookup adds the remaining adapters.
    """
    global _LAN_CACHE, _LAN_CACHE_AT
    now = time.monotonic()
    if not force and now - _LAN_CACHE_AT < 2.0:
        return list(_LAN_CACHE)

    priorities = {}

    def remember(address, priority):
        if not is_usable_lan_ip(address):
            return
        previous = priorities.get(address)
        if previous is None or priority < previous:
            priorities[address] = priority

    # Probe several well-known route targets. No packet is transmitted by
    # connect(), and the loop remains useful on isolated hotspot networks.
    for destination in ("8.8.8.8", "1.1.1.1", "223.5.5.5"):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect((destination, 80))
            remember(sock.getsockname()[0], 0)
        except OSError:
            pass
        finally:
            sock.close()

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            remember(info[4][0], 20)
    except OSError:
        pass

    try:
        _, _, host_addresses = socket.gethostbyname_ex(socket.gethostname())
    except OSError:
        host_addresses = ()
    for address in host_addresses:
        remember(address, 20)

    def rank(address):
        if address.startswith("192.168."):
            family = 10
        elif address.startswith("10."):
            family = 20
        elif address.startswith("172."):
            family = 30
        else:
            family = 40
        # Common virtual adapters should not outrank a physical Wi-Fi or
        # Ethernet adapter. Phone hotspots such as 172.20.10.x stay eligible.
        virtual = 25 if address.startswith(("172.17.", "172.18.", "172.19.")) else 0
        return priorities[address] + family + virtual

    ordered = sorted(priorities, key=lambda address: (rank(address), address))
    _LAN_CACHE = ordered
    _LAN_CACHE_AT = now
    return list(ordered)


def get_lan_ip():
    addresses = get_lan_addresses()
    return addresses[0] if addresses else ""


def port_is_listening(port):
    """Report whether another process already accepts connections on a port.

    Windows allows a second bind when SO_REUSEADDR is set, so a successful
    bind alone cannot prove the port is free.
    """
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.settimeout(0.15)
    try:
        return probe.connect_ex(("127.0.0.1", port)) == 0
    except OSError:
        return False
    finally:
        probe.close()


def elide_path(text, limit):
    """Shorten a long folder path while keeping the drive and the leaf name."""
    if len(text) <= limit:
        return text
    if limit < 10:
        return "\u2026" + text[-(limit - 1):]
    head = text[:3] if text[1:3] in (":\\", ":/") else ""
    tail_length = limit - len(head) - 1
    return head + "\u2026" + text[-tail_length:]


def format_size(size):
    value = float(size)
    units = ("B", "KB", "MB", "GB", "TB")
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return "%d B" % int(value)
            return "%.2f %s" % (value, unit)
        value /= 1024
    return "%d B" % size


def format_stamp(timestamp):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(timestamp))


def ensure_share_root():
    """Prepare the share folder. Create it when missing and reuse an existing
    folder in place without renaming or clearing its contents."""
    try:
        SHARE_ROOT.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        logging.exception("创建共享目录失败：%s", SHARE_ROOT)
        raise RuntimeError(t("err_create_root") % error)
    if not SHARE_ROOT.is_dir():
        raise RuntimeError(t("err_no_root") % SHARE_ROOT)
    return SHARE_ROOT


def scope_svg():
    points = []
    for index in range(0, 241):
        x = index * 5
        y = 45 - (
            math.sin(x * 2 * math.pi / 300) * 11
            + math.sin(x * 2 * math.pi / 600 + 1.7) * 5
        )
        points.append("%d,%.1f" % (x, y))
    path = "M" + " L".join(points)
    return (
        '<svg viewBox="0 0 600 90" preserveAspectRatio="none" aria-hidden="true">'
        '<path class="g" d="M0 45H600 M0 22H600 M0 68H600"/>'
        '<g class="roll"><path class="w" d="' + path + '"/></g>'
        "</svg>"
    )


def render_directory_page(relative_parts, entries, host, port, lang):
    S = TEXT[lang]
    current = "/" if not relative_parts else "/" + "/".join(relative_parts) + "/"
    title = S["web_root_title"] if not relative_parts else relative_parts[-1]
    rows = []
    for entry in entries:
        name = entry["name"]
        is_dir = entry["is_dir"]
        href = quote(name, safe="") + ("/" if is_dir else "")
        size_text = "—" if is_dir else format_size(entry["size"])
        rows.append(
            '<a class="file%s" href="%s" title="%s">'
            '<span class="fname">%s</span>'
            '<span class="fsize">%s</span>'
            '<span class="ftime">%s</span></a>'
            % (
                " dir" if is_dir else "",
                html.escape(href, quote=True),
                html.escape(name, quote=True),
                html.escape(name),
                size_text,
                entry["time"],
            )
        )
    if not rows:
        rows.append(
            '<div class="file"><span class="fname">%s</span><span class="fsize">—</span>'
            '<span class="ftime">—</span></div>' % html.escape(S["web_empty"])
        )
    up_button = ""
    if relative_parts:
        up_button = '<a class="btn" href="../">%s</a>' % html.escape(S["web_up"])
    switch_to = "en" if lang == "zh" else "zh"
    lang_href = "/__lang?to=%s&amp;back=%s" % (switch_to, quote(current, safe="/"))
    safe_host = "".join(ch for ch in (host or "") if ch.isalnum() or ch in ".:[]-_") or "127.0.0.1"
    url_text = "http://%s/" % safe_host
    css = CRT_CSS.replace("__NOISE__", NOISE_URI)
    return (
        "<!doctype html><html lang=\"%s\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover\">"
        "<meta name=\"color-scheme\" content=\"dark\"><meta name=\"theme-color\" content=\"#151910\">"
        "<link rel=\"icon\" type=\"image/png\" href=\"/__icon.png\">"
        "<title>%s · %s</title><style>%s</style></head><body>"
        "<div class=\"boot\" aria-hidden=\"true\"><i></i><b>AEGIS//SHARE</b></div>"
        "<div class=\"noise\" aria-hidden=\"true\"></div>"
        "<div class=\"beam\" aria-hidden=\"true\"></div>"
        "<div class=\"frame\" aria-hidden=\"true\"></div>"
        "<main class=\"wrap\">"
        "<header class=\"top\"><div class=\"brand\">AEGIS//SHARE<small>%s</small></div>"
        "<div class=\"state\"><i></i>ONLINE<a class=\"lang\" href=\"%s\" title=\"%s\">%s</a></div></header>"
        "<section class=\"access\"><div class=\"label\">%s</div>"
        "<div class=\"url\">%s</div>"
        "<div class=\"sub\">%s</div>"
        "<div class=\"scope\">%s</div></section>"
        "<div class=\"actions\"><a class=\"btn primary\" href=\"?refresh=%d\">%s</a>%s"
        "<span class=\"hint\">%s</span></div>"
        "<section class=\"files\"><div class=\"files-head\"><span class=\"tag\">%s</span>"
        "<span class=\"count\">%02d ITEMS</span></div>"
        "<div class=\"file head\" aria-hidden=\"true\"><span class=\"fname\">%s</span><span class=\"fsize\">%s</span><span class=\"ftime\">%s</span></div>"
        "%s</section>"
        "<footer class=\"foot\"><span>%s</span><span class=\"mid\">%s</span><span>PORT %d</span></footer>"
        "</main></body></html>"
        % (
            "zh-CN" if lang == "zh" else "en",
            html.escape(title),
            BRAND,
            css,
            html.escape(S["brand_sub"]),
            lang_href,
            html.escape(S["web_lang_title"], quote=True),
            html.escape(S["web_lang_label"]),
            html.escape(S["access"]),
            html.escape(url_text),
            html.escape(S["meta"] % (port, current, len(entries))),
            scope_svg(),
            int(time.time()),
            html.escape(S["web_refresh"]),
            up_button,
            html.escape(S["web_hint"]),
            html.escape(S["web_files_tag"]),
            len(entries),
            html.escape(S["col_name"]),
            html.escape(S["col_size"]),
            html.escape(S["col_time"]),
            "".join(rows),
            html.escape(S["web_foot"]),
            html.escape(S["dir_note"] % SHARE_ROOT),
            port,
        )
    )


class ShareHandler(SimpleHTTPRequestHandler):
    server_version = "AEGIS/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SHARE_ROOT), **kwargs)

    def setup(self):
        self.request.settimeout(30)
        super().setup()

    def send_head(self):
        self._serve_listing = False
        self._download_name = None
        self._serve_font = False
        self._serve_icon = False
        try:
            request_path = unquote(urlsplit(self.path).path, errors="strict")
            if request_path == "/__font/FusionPixel.otf":
                return self.send_pixel_font()
            if request_path in ("/__icon.png", "/favicon.ico", "/favicon.png"):
                return self.send_web_icon()
            if request_path == "/__lang":
                return self.switch_language()
            target = SHARE_ROOT
            for part in request_path.split("/"):
                if not part:
                    continue
                if (
                    part in (".", "..")
                    or part.endswith((".", " "))
                    or any(char in part for char in '\\:*?"<>|')
                    or any(ord(char) < 32 for char in part)
                    or Path(part).is_reserved()
                ):
                    raise ValueError("Invalid path")
                target = target / part
                if target.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    raise ValueError("Reparse point")
        except (ValueError, OSError):
            self.send_error(404)
            return None

        if target.is_dir():
            if not request_path.endswith("/"):
                relative_path = target.relative_to(SHARE_ROOT).as_posix()
                self.send_response(301)
                self.send_header("Location", "/" + quote(relative_path) + "/")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return None
            return self.list_directory(str(target))
        self._download_name = target.name
        return super().send_head()

    def request_language(self):
        query = parse_qs(urlsplit(self.path).query)
        requested = (query.get("lang") or [""])[0]
        if requested in LANGS:
            return requested
        raw = self.headers.get("Cookie", "")
        if raw:
            try:
                jar = SimpleCookie(raw)
            except Exception:
                jar = None
            if jar is not None:
                morsel = jar.get("lang")
                if morsel is not None and morsel.value in LANGS:
                    return morsel.value
        return current_lang()

    def switch_language(self):
        query = parse_qs(urlsplit(self.path).query)
        target = (query.get("to") or [""])[0]
        if target not in LANGS:
            self.send_error(400)
            return None
        back = (query.get("back") or ["/"])[0]
        if not back.startswith("/") or back.startswith("//") or "\\" in back:
            back = "/"
        back = quote(back, safe="/%")
        self.send_response(303)
        self.send_header("Location", back)
        self.send_header("Content-Length", "0")
        self.send_header(
            "Set-Cookie",
            "lang=%s; Path=/; Max-Age=31536000; SameSite=Lax" % target,
        )
        self.end_headers()
        return None

    def send_pixel_font(self):
        try:
            data = FONT_PATH.read_bytes()
        except OSError:
            self.send_error(404)
            return None
        self._serve_font = True
        self.send_response(200)
        self.send_header("Content-Type", "font/otf")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)
        return None

    def send_web_icon(self):
        try:
            data = WEB_ICON_PATH.read_bytes()
        except OSError:
            self.send_error(404)
            return None
        self._serve_icon = True
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)
        return None

    def list_directory(self, path):
        self._serve_listing = True
        try:
            entries = []
            with os.scandir(path) as iterator:
                for item in iterator:
                    try:
                        info = item.stat(follow_symlinks=False)
                        if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                            continue
                        entries.append(
                            {
                                "name": item.name,
                                "is_dir": item.is_dir(follow_symlinks=False),
                                "size": info.st_size,
                                "time": format_stamp(info.st_mtime),
                            }
                        )
                    except OSError:
                        continue
        except OSError:
            self.send_error(404, "Directory not found")
            return None

        entries.sort(key=lambda entry: (not entry["is_dir"], entry["name"].casefold()))
        relative = Path(path).resolve().relative_to(SHARE_ROOT.resolve())
        parts = [part for part in relative.parts if part not in ("", ".")]
        body = render_directory_page(
            parts,
            entries,
            self.headers.get("Host", ""),
            self.server.server_address[1],
            self.request_language(),
        ).encode(UTF8)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)
        return None

    def translate_path(self, path):
        parts = unquote(urlsplit(path).path).split("/")
        return str(SHARE_ROOT.joinpath(*(part for part in parts if part)))

    def guess_type(self, path):
        return "application/octet-stream"

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        if getattr(self, "_serve_font", False):
            self.send_header("Cache-Control", "public, max-age=604800")
            super().end_headers()
            return
        if getattr(self, "_serve_icon", False):
            self.send_header("Cache-Control", "public, max-age=604800")
            super().end_headers()
            return
        if getattr(self, "_serve_listing", False):
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; img-src data: 'self'; font-src 'self'; "
                "base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
            )
        else:
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox allow-downloads")
        if getattr(self, "_download_name", None):
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(self._download_name))
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args):
        pass


class LanServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def verify_request(self, request, client_address):
        try:
            address = ipaddress.ip_address(client_address[0])
        except ValueError:
            return False
        return address.is_loopback or address.is_private


class ShareService:
    def __init__(self):
        self._server = None
        self._thread = None
        self._lock = threading.Lock()
        self.port = None

    @property
    def running(self):
        return self._server is not None and self._thread is not None and self._thread.is_alive()

    @property
    def active_port(self):
        return self.port or PREFERRED_PORT

    def start(self):
        with self._lock:
            if self.running:
                return
            ensure_share_root()
            if SHARE_ROOT.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise RuntimeError(t("err_reparse"))

            last_error = None
            server = None
            upper = min(65535, PREFERRED_PORT + PORT_ATTEMPTS - 1)
            for candidate in range(PREFERRED_PORT, upper + 1):
                if port_is_listening(candidate):
                    last_error = OSError(10048, "Address already in use")
                    logging.info("端口 %s 已被其他程序监听，尝试下一个端口", candidate)
                    continue
                try:
                    server = LanServer(("0.0.0.0", candidate), ShareHandler)
                    break
                except OSError as error:
                    last_error = error
                    busy = getattr(error, "winerror", None) == 10048 or getattr(error, "errno", None) in (48, 98, 10048)
                    if not busy:
                        raise
                    logging.info("端口 %s 已被占用，尝试下一个端口", candidate)
            if server is None:
                raise last_error if last_error is not None else OSError("No available port")

            self.port = server.server_address[1]
            thread = threading.Thread(
                target=server.serve_forever,
                name="LanShareHTTPServer",
                daemon=True,
            )
            self._server = server
            self._thread = thread
            thread.start()
            logging.info("共享服务已启动，端口 %s", self.port)

    def stop(self):
        with self._lock:
            server = self._server
            thread = self._thread
            self._server = None
            self._thread = None
            self.port = None

        if server is None:
            return
        server.shutdown()
        server.server_close()
        if thread is not None and thread.is_alive():
            thread.join(timeout=2)
        logging.info("共享服务已关闭")


class LanShareApp:
    def __init__(self, root):
        self.root = root
        self.service = ShareService()
        self.lan_ip = ""
        self.url = ""
        self.entries = []
        self._closing = False
        self._boot_active = True
        self._boot_jobs = []
        self._boot_start = 0.0
        self._notice = t("notice_init")
        self._notice_error = False
        self._hover = ""
        self._pressed = ""
        self._hitboxes = {}
        self._url_zone = None
        self._sig_box = None
        self._frame_items = []
        self._beam_items = []
        self._beam_start = None
        self._next_beam = 0.0
        self._next_glitch = 0.0
        self._next_noise = 0.0
        self._sig_phase = 0.0
        self._tube_mix = 0.0
        self._scroll = 0
        self._visible_rows = 1
        self._tick_ms = 50
        self._slow_frames = 0
        self._animations = animations_enabled()
        self._ui_events = queue.Queue()
        self._refresh_lock = False
        self._net_job = None

        self._configure_window()
        self._make_fonts()

        self.canvas = tk.Canvas(
            self.root,
            bg=CRT_BG,
            highlightthickness=0,
            bd=0,
            takefocus=1,
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Leave>", self._on_leave)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Double-Button-1>", self._on_double)
        self.canvas.bind("<Key>", self._on_key)

        self.root.after(60, self._enable_dark_titlebar)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.report_callback_exception = self._report_callback_exception
        self.root.after(200, self.start_sharing)
        self.root.after(100, self._poll_ui_events)
        self.root.after(80, self._begin_boot)
        self.root.after(5000, self._watch_network)

    def _configure_window(self):
        self.root.title(t("app_title"))
        self.root.configure(bg=CRT_BG)
        self.root.minsize(920, 660)
        self._center_window(1020, 760)
        if ICON_PATH.exists():
            try:
                self.root.iconbitmap(default=str(ICON_PATH))
            except tk.TclError:
                logging.exception("设置窗口图标失败")

    def _center_window(self, width, height):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        width = min(width, max(900, screen_width - 40))
        height = min(height, max(640, screen_height - 80))
        x = max(0, (screen_width - width) // 2)
        y = max(0, (screen_height - height) // 2)
        self.root.geometry("%dx%d+%d+%d" % (width, height, x, y))

    def _enable_dark_titlebar(self):
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            if not hwnd:
                hwnd = self.root.winfo_id()
            enabled = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(enabled), 4)
        except Exception:
            pass

    def _make_fonts(self):
        families = set(tkfont.families(self.root))
        if FONT_FAMILY in families:
            mono = FONT_FAMILY
            cjk = FONT_FAMILY
            brand_size = -24
            boot_size = -36
            boot_sub_size = -12
            url_size = -24
            url_small_size = -12
            mono_size = -12
            mono_small_size = -12
            btn_size = -12
            zh_size = -12
            zh_small_size = -12
            zh_title_size = -24
            strong = "normal"
        else:
            mono = "Cascadia Mono" if "Cascadia Mono" in families else ("Consolas" if "Consolas" in families else "Courier New")
            cjk = "Microsoft YaHei UI" if "Microsoft YaHei UI" in families else "Microsoft YaHei"
            brand_size = 15
            boot_size = 26
            boot_sub_size = 9
            url_size = 16
            url_small_size = 12
            mono_size = 9
            mono_small_size = 8
            btn_size = 10
            zh_size = 10
            zh_small_size = 9
            zh_title_size = 12
            strong = "bold"
        self.f_brand = tkfont.Font(root=self.root, family=mono, size=brand_size, weight=strong)
        self.f_boot_title = tkfont.Font(root=self.root, family=mono, size=boot_size, weight=strong)
        self.f_boot_sub = tkfont.Font(root=self.root, family=mono, size=boot_sub_size)
        self.f_url = tkfont.Font(root=self.root, family=mono, size=url_size, weight=strong)
        self.f_url_small = tkfont.Font(root=self.root, family=mono, size=url_small_size, weight=strong)
        self.f_mono = tkfont.Font(root=self.root, family=mono, size=mono_size)
        self.f_mono_small = tkfont.Font(root=self.root, family=mono, size=mono_small_size)
        self.f_btn = tkfont.Font(root=self.root, family=mono, size=btn_size, weight=strong)
        self.f_zh = tkfont.Font(root=self.root, family=cjk, size=zh_size)
        self.f_zh_small = tkfont.Font(root=self.root, family=cjk, size=zh_small_size)
        self.f_zh_title = tkfont.Font(root=self.root, family=cjk, size=zh_title_size, weight=strong)

    def _begin_boot(self):
        if not self._animations:
            self._finish_boot()
            return
        self._boot_active = True
        self._boot_start = time.time()
        self._boot_jobs = []
        width = self.canvas.winfo_width() or 1020
        height = self.canvas.winfo_height() or 760
        cx = width // 2
        cy = height // 2
        self.canvas.delete("all")
        self._boot_line = self.canvas.create_line(cx - 1, cy, cx + 1, cy, fill=AMBER, width=1)
        steps = 11
        for step in range(1, steps + 1):
            self._boot_jobs.append(self.root.after(36 * step, self._boot_expand, step / float(steps)))
        self._boot_jobs.append(self.root.after(520, self._boot_title, STAGE_PALETTES[0]))
        self._boot_jobs.append(self.root.after(760, self._boot_title, STAGE_PALETTES[1]))
        self._boot_jobs.append(self.root.after(980, self._boot_title, STAGE_PALETTES[2]))
        self._boot_jobs.append(self.root.after(1220, lambda: self._render(stage=0)))
        self._boot_jobs.append(self.root.after(1560, lambda: self._render(stage=1)))
        self._boot_jobs.append(self.root.after(1960, self._finish_boot))

    def _boot_expand(self, fraction):
        if not self._boot_active:
            return
        width = self.canvas.winfo_width() or 1020
        height = self.canvas.winfo_height() or 760
        cx = width // 2
        cy = height // 2
        half = max(1, int(width * 0.34 * fraction))
        self.canvas.coords(self._boot_line, cx - half, cy, cx + half, cy)

    def _boot_title(self, palette):
        if not self._boot_active:
            return
        width = self.canvas.winfo_width() or 1020
        height = self.canvas.winfo_height() or 760
        self.canvas.delete("boottext")
        self.canvas.create_text(
            width // 2,
            height // 2 + 34,
            text=BRAND,
            font=self.f_boot_title,
            fill=palette["text"],
            tags=("boottext",),
        )
        self.canvas.create_text(
            width // 2,
            height // 2 + 66,
            text="AMBER PHOSPHOR TERMINAL",
            font=self.f_boot_sub,
            fill=palette["dim"],
            tags=("boottext",),
        )

    def _skip_boot(self):
        if not self._boot_active:
            return
        if time.time() - self._boot_start < 0.3:
            return
        for job in self._boot_jobs:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
        self._boot_jobs = []
        self._finish_boot()

    def _finish_boot(self):
        if not self._boot_active:
            return
        self._boot_active = False
        self._render(stage=2)
        self.canvas.focus_set()
        self._next_beam = time.time() + random.uniform(6.0, 9.0)
        self._next_glitch = time.time() + random.uniform(2.3, 5.1)
        self._next_noise = time.time() + random.uniform(5.0, 10.0)
        if self._animations:
            self.root.after(self._tick_ms, self._tick)

    def _palette(self, stage):
        return STAGE_PALETTES[max(0, min(2, stage))]

    def _text(self, x, y, text, font, color, palette, anchor="w", glow=False, tags=("ui",)):
        if glow:
            halo = palette["halo"]
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                self.canvas.create_text(x + dx, y + dy, text=text, font=font, fill=halo, anchor=anchor, tags=tags)
        return self.canvas.create_text(x, y, text=text, font=font, fill=color, anchor=anchor, tags=tags)

    def _render(self, stage=3):
        if self._boot_active and stage == 3:
            return
        palette = self._palette(stage)
        canvas = self.canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width < 200 or height < 200:
            return
        canvas.delete("all")
        self._hitboxes = {}
        self._frame_items = []
        self._beam_items = []
        self._url_zone = None
        self._sig_box = None
        pad = 34
        right = width - pad

        canvas.create_rectangle(0, 0, width, height, fill=CRT_BG, outline="")

        for y in range(2, height, 4):
            canvas.create_line(0, y, width, y, fill=SCAN, width=1)

        canvas.create_rectangle(0, 0, width, 52, fill="#000000", outline="", stipple="gray12")
        canvas.create_rectangle(0, height - 58, width, height, fill="#000000", outline="", stipple="gray12")
        canvas.create_rectangle(0, 0, 36, height, fill="#000000", outline="", stipple="gray12")
        canvas.create_rectangle(width - 36, 0, width, height, fill="#000000", outline="", stipple="gray12")
        canvas.create_rectangle(0, 0, 14, height, fill="#000000", outline="", stipple="gray25")
        canvas.create_rectangle(width - 14, 0, width, height, fill="#000000", outline="", stipple="gray25")
        canvas.create_rectangle(0, 0, width, 14, fill="#000000", outline="", stipple="gray25")
        canvas.create_rectangle(0, height - 14, width, height, fill="#000000", outline="", stipple="gray25")

        self._draw_frame(pad - 12, palette)
        self._draw_header(pad, right, palette, stage)

        access_top = 84
        access_bottom = 192
        canvas.create_line(pad, access_top, right, access_top, fill=palette["line"], width=1, tags=("ui",))
        canvas.create_line(pad, access_bottom, right, access_bottom, fill=palette["faint"], width=1, tags=("ui",))
        canvas.create_line(pad, access_top + 10, pad, access_bottom - 10, fill=palette["accent"], width=3, tags=("ui",))

        self._text(pad + 16, access_top + 20, t("access"), self.f_mono_small, palette["dim"], palette)
        if self.service.running and self.url:
            url_text = self.url
            url_color = palette["text"] if stage < 2 else AMBER_PULSE
        elif self.service.running:
            url_text = t("no_lan")
            url_color = palette["dim"]
        else:
            url_text = t("share_off")
            url_color = palette["dim"]
        self._text(pad + 16, access_top + 50, url_text, self.f_url, url_color, palette, glow=True, tags=("ui", "urlzone"))
        self._url_zone = (pad + 14, access_top + 34, right - 330, access_top + 66)
        meta_available = (right - 340) - (pad + 16)
        full_root = str(SHARE_ROOT)
        meta = t("meta") % (self.service.active_port, full_root, len(self.entries))
        for limit in range(len(full_root), 7, -1):
            meta = t("meta") % (self.service.active_port, elide_path(full_root, limit), len(self.entries))
            if self.f_mono.measure(meta) <= meta_available:
                break
        self._text(pad + 16, access_top + 80, meta, self.f_mono, palette["dim"], palette)

        scope_left = right - 300
        canvas.create_line(scope_left, access_top + 10, scope_left, access_bottom - 10, fill=palette["faint"], width=1, tags=("ui",))
        self._text(scope_left + 16, access_top + 20, "SIGNAL / SCOPE", self.f_mono_small, palette["dim"], palette)
        state_label = "LOCKED" if self.service.running else "DRIFT"
        self._text(right - 14, access_top + 20, state_label, self.f_mono_small, palette["line"], palette, anchor="e")
        self._sig_box = (scope_left + 16, access_top + 32, right - 16, access_bottom - 12)
        for index in range(1, 3):
            gy = self._sig_box[1] + (self._sig_box[3] - self._sig_box[1]) * index / 3.0
            canvas.create_line(self._sig_box[0], gy, self._sig_box[2], gy, fill=GRID, width=1, tags=("ui", "grid"))
        for index in range(1, 4):
            gx = self._sig_box[0] + (self._sig_box[2] - self._sig_box[0]) * index / 4.0
            canvas.create_line(gx, self._sig_box[1], gx, self._sig_box[3], fill=GRID, width=1, tags=("ui", "grid"))
        self._draw_signal()

        self._draw_buttons(pad, 210, palette, stage)
        notice_color = palette["text"] if self._notice_error else palette["dim"]
        self._text(pad, 280, ">", self.f_mono, palette["accent"], palette)
        self._text(pad + 18, 280, self._notice, self.f_zh_small, notice_color, palette)

        self._draw_files(width, height, pad, right, palette, stage)
        self._draw_footer(width, height, pad, right, palette)

    def _draw_frame(self, inset, palette):
        canvas = self.canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        x0 = inset
        y0 = inset
        x1 = width - inset
        y1 = height - inset
        segments = (
            (x0, y0, x1, y0),
            (x1, y0, x1, y1),
            (x1, y1, x0, y1),
            (x0, y1, x0, y0),
        )
        for x_a, y_a, x_b, y_b in segments:
            item = canvas.create_line(x_a, y_a, x_b, y_b, fill=palette["line"], width=1, tags=("ui", "frame"))
            self._frame_items.append(item)
        for x_c, y_c in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            canvas.create_line(x_c - 5, y_c, x_c + 5, y_c, fill=palette["accent"], width=1, tags=("ui", "frame"))
            canvas.create_line(x_c, y_c - 5, x_c, y_c + 5, fill=palette["accent"], width=1, tags=("ui", "frame"))

    def _draw_header(self, pad, right, palette, stage):
        canvas = self.canvas
        self._text(pad, 40, BRAND, self.f_brand, palette["text"], palette, glow=True)
        self._text(pad, 62, t("brand_sub"), self.f_zh_small, palette["dim"], palette)
        dot_color = palette["accent"] if self.service.running else palette["line"]
        canvas.create_rectangle(right - 128, 34, right - 120, 42, fill=dot_color, outline="", tags=("ui",))
        status = t("online_sharing") if self.service.running else t("standby")
        self._text(right - 110, 39, status, self.f_mono, palette["text"] if self.service.running else palette["dim"], palette)
        self._text(right, 60, "PTY 0 · PORT %d" % self.service.active_port, self.f_mono_small, palette["dim"], palette, anchor="e")
        canvas.create_line(pad, 72, right, 72, fill=palette["line"], width=1, tags=("ui",))
        tick_x = right
        while tick_x > right - 108:
            canvas.create_line(tick_x, 72, tick_x, 77, fill=palette["line"], width=1, tags=("ui",))
            tick_x -= 12

    def _draw_buttons(self, x, y, palette, stage):
        definitions = (
            ("start", t("btn_start"), self.start_sharing, not self.service.running),
            ("copy", t("btn_copy"), self.copy_url, self.service.running),
            ("refresh", t("btn_refresh"), self.refresh, True),
            ("stop", t("btn_stop"), self.stop_sharing, self.service.running),
            ("lang", t("btn_lang"), self.toggle_language, True),
        )
        width = 152
        height = 42
        gap = 10
        for index, (name, label, callback, enabled) in enumerate(definitions):
            x0 = x + index * (width + gap)
            x1 = x0 + width
            y0 = y
            y1 = y + height
            self._hitboxes[name] = (x0, y0, x1, y1, enabled, callback)
            if enabled:
                border_color = palette["accent"] if name == "start" else palette["line"]
                if self._hover == name:
                    border_color = palette["accent"]
                if self._pressed == name:
                    border_color = AMBER_PULSE
                text_color = palette["text"] if name == "start" else palette["dim"]
                if self._hover == name or self._pressed == name:
                    text_color = AMBER_PULSE
            else:
                border_color = palette["faint"]
                text_color = palette["faint"]
            points = self._octagon(x0, y0, x1, y1)
            self.canvas.create_polygon(points, fill="", outline=border_color, width=1, tags=("ui", "button"))
            if name == "start" and enabled:
                self.canvas.create_line(x0 + 1, y0 + 3, x0 + 1, y1 - 3, fill=palette["accent"], width=3, tags=("ui",))
            elif (self._hover == name or self._pressed == name) and enabled:
                self.canvas.create_line(x0 + 1, y0 + 3, x0 + 1, y1 - 3, fill=AMBER_PULSE, width=3, tags=("ui",))
            self._text(
                (x0 + x1) // 2,
                (y0 + y1) // 2 + 1,
                label,
                self.f_btn,
                text_color,
                palette,
                anchor="center",
            )

    def _octagon(self, x0, y0, x1, y1, cut=2):
        return [
            x0 + cut, y0, x1 - cut, y0, x1, y0 + cut, x1, y1 - cut,
            x1 - cut, y1, x0 + cut, y1, x0, y1 - cut, x0, y0 + cut,
        ]

    def _draw_files(self, width, height, pad, right, palette, stage):
        canvas = self.canvas
        files_top = 306
        files_title = t("files_title")
        self._text(pad, files_top, files_title, self.f_zh_title, palette["text"], palette, glow=True)
        suffix = t("files_suffix")
        if suffix:
            self._text(pad + self.f_zh_title.measure(files_title) + 10, files_top + 1, suffix, self.f_mono_small, palette["dim"], palette)
        self._text(right, files_top, "%02d ITEMS" % len(self.entries), self.f_mono, palette["dim"], palette, anchor="e")
        canvas.create_line(pad, 322, right, 322, fill=palette["line"], width=1, tags=("ui",))

        time_right = right - 18
        size_right = time_right - 150
        type_x = size_right - 104
        name_x = pad + 16
        header_y = 338
        self._text(pad + 2, header_y, t("col_name"), self.f_zh_small, palette["dim"], palette)
        self._text(type_x, header_y, t("col_type"), self.f_zh_small, palette["dim"], palette)
        self._text(size_right, header_y, t("col_size"), self.f_zh_small, palette["dim"], palette, anchor="e")
        self._text(time_right, header_y, t("col_time"), self.f_zh_small, palette["dim"], palette, anchor="e")
        canvas.create_line(pad, 350, right, 350, fill=palette["faint"], width=1, tags=("ui",))

        list_top = 358
        list_bottom = height - 60
        row_height = 30
        self._visible_rows = max(1, int((list_bottom - list_top) // row_height))
        max_scroll = max(0, len(self.entries) - self._visible_rows)
        self._scroll = max(0, min(self._scroll, max_scroll))
        visible = self.entries[self._scroll:self._scroll + self._visible_rows]

        if not self.entries:
            self._text(pad + 16, list_top + 22, t("empty_dir"), self.f_zh, palette["dim"], palette)
        for offset, entry in enumerate(visible):
            center = list_top + offset * row_height + row_height // 2
            name = entry["name"]
            marker = "▸ " if entry["is_dir"] else ""
            display = marker + name
            name_color = palette["accent"] if entry["is_dir"] else palette["text"]
            self._text(name_x, center, display, self.f_zh, name_color, palette)
            self._text(type_x, center, "DIR" if entry["is_dir"] else "FILE", self.f_mono_small, palette["line"], palette)
            size_text = "—" if entry["is_dir"] else format_size(entry["size"])
            self._text(size_right, center, size_text, self.f_mono, palette["dim"], palette, anchor="e")
            self._text(time_right, center, entry["time"], self.f_mono_small, palette["dim"], palette, anchor="e")
            canvas.create_line(pad, center + row_height // 2, right, center + row_height // 2, fill=ROW_RULE, width=1, tags=("ui",))

        if max_scroll > 0:
            track_top = list_top
            track_bottom = list_bottom
            canvas.create_line(right - 4, track_top, right - 4, track_bottom, fill=palette["faint"], width=1, tags=("ui",))
            ratio = self._visible_rows / float(len(self.entries))
            thumb_height = max(24, int((track_bottom - track_top) * ratio))
            travel = (track_bottom - track_top) - thumb_height
            thumb_top = track_top + int(travel * self._scroll / float(max_scroll))
            canvas.create_rectangle(
                right - 6, thumb_top, right - 2, thumb_top + thumb_height,
                fill=palette["line"], outline="", tags=("ui",),
            )

    def _draw_footer(self, width, height, pad, right, palette):
        self.canvas.create_line(pad, height - 46, right, height - 46, fill=palette["faint"], width=1, tags=("ui",))
        foot = t("foot_line") % self.service.active_port
        rev = "AEGIS CORE · REV 1.0"
        self._text(pad, height - 30, foot, self.f_zh_small, palette["dim"], palette)
        self._text(right, height - 30, rev, self.f_mono_small, palette["dim"], palette, anchor="e")
        left_end = pad + self.f_zh_small.measure(foot) + 18
        right_end = right - self.f_mono_small.measure(rev) - 18
        available = right_end - left_end
        if available < 60:
            return
        full_path = str(SHARE_ROOT)
        note = t("dir_note") % elide_path(full_path, len(full_path))
        for limit in range(len(full_path), 7, -1):
            note = t("dir_note") % elide_path(full_path, limit)
            if self.f_mono_small.measure(note) <= available:
                break
        if self.f_mono_small.measure(note) > available:
            return
        self._text((left_end + right_end) // 2, height - 30, note, self.f_mono_small, palette["line"], palette, anchor="center")
    def _draw_signal(self):
        canvas = self.canvas
        canvas.delete("sig")
        if not self._sig_box:
            return
        x0, y0, x1, y1 = self._sig_box
        if x1 - x0 < 40:
            return
        cy = (y0 + y1) / 2.0
        span = x1 - x0
        mix = self._tube_mix
        wave_weight = 1.0 - mix
        if wave_weight > 0.03:
            points = []
            for index in range(0, 61):
                t = index / 60.0
                x = x0 + span * t
                y = cy + (
                    math.sin(t * 9.2 + self._sig_phase) * 0.6
                    + math.sin(t * 3.7 - self._sig_phase * 0.6) * 0.4
                ) * 13.0 * wave_weight
                points.extend((x, y))
            canvas.create_line(*points, fill=WAVE, width=1, tags=("sig",))
        if mix > 0.03:
            rings = 11
            tube_span = span * 0.84
            for index in range(rings):
                t = index / float(rings - 1)
                xc = x0 + span * 0.5 + (t - 0.5) * tube_span
                phase = self._sig_phase * 1.05 + t * 2.9
                half = abs(math.cos(phase)) * 12.0 + 2.0
                ry = 12.5 + 3.0 * math.sin(t * 3.14)
                canvas.create_oval(xc - half, cy - ry, xc + half, cy + ry, outline=WAVE, width=1, tags=("sig",))
            for lane in range(3):
                angle = lane * math.pi / 1.5 + self._sig_phase
                points = []
                steps = rings * 4
                for index in range(steps):
                    t = index / float(steps - 1)
                    x = x0 + span * 0.5 + (t - 0.5) * tube_span
                    ry = 12.5 + 3.0 * math.sin(t * 3.14)
                    y = cy + math.sin(angle + t * 2.9) * ry * 0.62
                    points.extend((x, y))
                canvas.create_line(*points, fill="#43311a", width=1, tags=("sig",))

    def _tick(self):
        if self._closing:
            return
        started = time.perf_counter()
        self._sig_phase += 0.085
        target = 1.0 if self.service.running else 0.0
        if self._tube_mix < target:
            self._tube_mix = min(target, self._tube_mix + 0.04)
        elif self._tube_mix > target:
            self._tube_mix = max(target, self._tube_mix - 0.04)
        self._draw_signal()
        now = time.time()
        self._update_beam(now)
        self._update_glitch(now)
        self._update_noise(now)
        elapsed = (time.perf_counter() - started) * 1000.0
        if elapsed > 12.0:
            self._slow_frames += 1
            if self._slow_frames >= 3 and self._tick_ms < 90:
                self._tick_ms = 90
        else:
            self._slow_frames = 0
        self.root.after(self._tick_ms, self._tick)

    def _update_beam(self, now):
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if self._beam_start is not None and len(self._beam_items) < 2:
            self.canvas.delete("beam")
            self._beam_items = []
            self._beam_start = None
            self._next_beam = now + random.uniform(10.0, 16.0)
            return
        if self._beam_start is None:
            if now >= self._next_beam:
                self._beam_start = now
                self._beam_items = []
                self._beam_items.append(
                    self.canvas.create_rectangle(
                        16, 18, width - 16, 48,
                        fill=AMBER, outline="", stipple="gray12", tags=("beam",),
                    )
                )
                self._beam_items.append(
                    self.canvas.create_rectangle(
                        16, 32, width - 16, 34,
                        fill=AMBER, outline="", stipple="gray50", tags=("beam",),
                    )
                )
            return
        if not self._beam_items:
            self._beam_start = None
            self._next_beam = now + random.uniform(10.0, 16.0)
            return
        progress = (now - self._beam_start) / 1.8
        if progress >= 1.0:
            self.canvas.delete("beam")
            self._beam_items = []
            self._beam_start = None
            self._next_beam = now + random.uniform(14.0, 21.0)
            return
        y = 14 + (height - 64) * progress
        self.canvas.coords(self._beam_items[0], 16, y, width - 16, y + 30)
        self.canvas.coords(self._beam_items[1], 16, y + 15, width - 16, y + 17)

    def _update_glitch(self, now):
        if getattr(self, "_glitch_until", None) is None:
            if now >= self._next_glitch:
                self._glitch_until = now + 0.16
                self._glitch_started = now
                self._glitch_pos = (0, 0)
                for item in self._frame_items:
                    self.canvas.itemconfigure(item, fill=AMBER_PULSE)
            return
        offsets = ((2, 0), (-3, 0), (1, -1), (-1, 1), (0, 0))
        index = min(len(offsets) - 1, int((now - self._glitch_started) / 0.032))
        target = offsets[index]
        dx = target[0] - self._glitch_pos[0]
        dy = target[1] - self._glitch_pos[1]
        if dx or dy:
            self.canvas.move("frame", dx, dy)
        self._glitch_pos = target
        if now >= self._glitch_until:
            if self._glitch_pos != (0, 0):
                self.canvas.move("frame", -self._glitch_pos[0], -self._glitch_pos[1])
            for item in self._frame_items:
                self.canvas.itemconfigure(item, fill=AMBER_LINE)
            self._glitch_pos = (0, 0)
            self._glitch_until = None
            self._glitch_started = None
            self._next_glitch = now + random.uniform(2.3, 5.1)

    def _update_noise(self, now):
        if now < self._next_noise:
            return
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        for _ in range(25):
            x = random.randint(30, max(31, width - 30))
            y = random.randint(30, max(31, height - 30))
            self.canvas.create_rectangle(
                x, y, x + 1, y + 1,
                fill=AMBER, outline="", stipple="gray50", tags=("noise",),
            )
        self.root.after(110, lambda: self.canvas.delete("noise"))
        self._next_noise = now + random.uniform(5.0, 10.0)

    def _on_resize(self, event):
        job = getattr(self, "_resize_job", None)
        if job:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
        self._resize_job = self.root.after(110, self._render_after_resize)

    def _render_after_resize(self):
        self._resize_job = None
        if self._boot_active:
            return
        self._render()

    def _hit_test(self, x, y):
        for name, box in self._hitboxes.items():
            if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                return name, box
        return "", None

    def _on_motion(self, event):
        if self._boot_active:
            return
        name, box = self._hit_test(event.x, event.y)
        if name != self._hover:
            self._hover = name
            self._render()
        self.canvas.configure(cursor="hand2" if name and box[4] else "")

    def _on_leave(self, event):
        if self._boot_active:
            return
        if self._hover or self._pressed:
            self._hover = ""
            self._pressed = ""
            self._render()
        self.canvas.configure(cursor="")

    def _on_press(self, event):
        if self._boot_active:
            self._skip_boot()
            return
        name, box = self._hit_test(event.x, event.y)
        if name and box[4]:
            self._pressed = name
            self._render()

    def _on_release(self, event):
        if self._boot_active:
            return
        name, box = self._hit_test(event.x, event.y)
        pressed = self._pressed
        self._pressed = ""
        if name and box[4]:
            self._render()
            if pressed == name:
                box[5]()
            return
        if pressed:
            self._render()

    def _on_wheel(self, event):
        if self._boot_active:
            return
        step = -3 if event.delta > 0 else 3
        self._scroll += step
        self._render()

    def _on_double(self, event):
        if self._boot_active:
            return
        zone = self._url_zone
        if zone and zone[0] <= event.x <= zone[2] and zone[1] <= event.y <= zone[3]:
            if self.service.running and self.url:
                webbrowser.open(self.url, new=2)

    def _on_key(self, event):
        if self._boot_active:
            self._skip_boot()

    def _status_notice(self):
        if not self.service.running:
            return t("notice_idle")
        if self.url:
            return t("notice_ready") % len(self.entries)
        return t("notice_no_ip")

    def toggle_language(self):
        set_lang("en" if current_lang() == "zh" else "zh")
        self._notice = self._status_notice()
        self._notice_error = False
        try:
            self.root.title(t("app_title"))
        except tk.TclError:
            pass
        if not self._boot_active:
            self._render()

    def start_sharing(self):
        if self.service.running:
            return
        try:
            self.service.start()
        except OSError as error:
            logging.exception("共享服务启动失败")
            if getattr(error, "winerror", None) in (10048, 10013) or getattr(error, "errno", None) in (10048, 10013):
                self._notice = t("notice_port_busy") % (
                PREFERRED_PORT,
                min(65535, PREFERRED_PORT + PORT_ATTEMPTS - 1),
            )
            else:
                self._notice = t("notice_start_fail") % error
            self._notice_error = True
            if not self._boot_active:
                self._render()
            return
        except Exception as error:
            logging.exception("共享服务启动失败")
            self._notice = t("notice_start_fail") % error
            self._notice_error = True
            if not self._boot_active:
                self._render()
            return

        self._apply_current_url()
        count = self.reload_files()
        self._notice_error = False
        if self.url:
            if self.service.active_port != PREFERRED_PORT:
                self._notice = t("notice_port_fallback") % (count, self.service.active_port)
            else:
                self._notice = t("notice_ready") % count
        else:
            self._notice = t("notice_no_ip")
            self._notice_error = True
        logging.info("共享地址 %s", self.url or "未获取到局域网地址")
        if not self._boot_active:
            self._render()

    def stop_sharing(self):
        if not self.service.running:
            return
        self.service.stop()
        self._notice_error = False
        self._notice = t("notice_stopped")
        if not self._boot_active:
            self._render()

    def copy_url(self):
        if not self.service.running:
            self._notice = t("notice_not_running")
            self._notice_error = True
            if not self._boot_active:
                self._render()
            return
        self._apply_current_url()
        if not self.url:
            self._notice = t("notice_no_addr")
            self._notice_error = True
            if not self._boot_active:
                self._render()
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.url)
            self.root.update()
        except tk.TclError:
            logging.exception("复制网址失败")
        self._notice_error = False
        self._notice = t("notice_copied") % self.url
        if not self._boot_active:
            self._render()

    def _watch_network(self):
        """Keep the access URL in step when Wi-Fi, hotspot or VPN changes."""
        if self._closing:
            return
        try:
            addresses = get_lan_addresses(force=True)
        except Exception:
            logging.exception("读取局域网地址失败")
            addresses = []
        address = addresses[0] if addresses else ""
        try:
            if address != self.lan_ip:
                self.lan_ip = address
                logging.info("局域网地址变更：%s", address or "无")
                if self.service.running:
                    self.url = "http://%s:%d/" % (address, self.service.active_port) if address else ""
                    self._notice_error = not bool(address)
                    if address:
                        self._notice = t("notice_network_changed") % self.url
                    else:
                        self._notice = t("notice_no_ip")
                    if not self._boot_active:
                        self._render()
        finally:
            self._net_job = self.root.after(5000, self._watch_network)

    def _apply_current_url(self):
        self.lan_ip = get_lan_ip()
        self.url = "http://%s:%d/" % (self.lan_ip, self.service.active_port) if self.lan_ip else ""

    def reload_files(self):
        entries = []
        try:
            with os.scandir(str(SHARE_ROOT)) as iterator:
                for item in iterator:
                    try:
                        info = item.stat(follow_symlinks=False)
                        if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                            continue
                        entries.append(
                            {
                                "name": item.name,
                                "is_dir": item.is_dir(follow_symlinks=False),
                                "size": info.st_size,
                                "time": format_stamp(info.st_mtime),
                            }
                        )
                    except OSError:
                        continue
        except OSError as error:
            logging.exception("读取共享目录失败")
            self.entries = []
            self._notice = t("notice_read_fail") % error
            self._notice_error = True
            return 0

        entries.sort(key=lambda entry: (not entry["is_dir"], entry["name"].casefold()))
        self.entries = entries
        self._scroll = 0
        return len(entries)

    def refresh(self):
        if self._refresh_lock:
            return
        count = self.reload_files()
        if not self.service.running:
            self._notice_error = False
            self._notice = t("notice_refresh_off") % count
            if not self._boot_active:
                self._render()
            return

        self._apply_current_url()
        if not self.url:
            self._notice = t("notice_refresh_noip")
            self._notice_error = True
            if not self._boot_active:
                self._render()
            return
        self._refresh_lock = True
        self._notice_error = False
        self._notice = t("notice_checking")
        if not self._boot_active:
            self._render()
        target = self.url + "?refresh=%d" % int(time.time())

        def check_service():
            try:
                request = urllib.request.Request(
                    target,
                    headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
                )
                with urllib.request.urlopen(request, timeout=5) as response:
                    response.read(256)
                    status = response.status
                self._ui_events.put(("refresh", True, count, status, ""))
            except Exception as error:
                logging.exception("刷新共享服务失败")
                self._ui_events.put(("refresh", False, count, 0, str(error)))

        threading.Thread(target=check_service, name="LanShareRefresh", daemon=True).start()

    def _poll_ui_events(self):
        try:
            while True:
                event = self._ui_events.get_nowait()
                if event[0] == "refresh":
                    self._finish_refresh(*event[1:])
        except queue.Empty:
            pass
        if not self._closing:
            self.root.after(100, self._poll_ui_events)

    def _finish_refresh(self, ok, count, status, error):
        self._refresh_lock = False
        if ok:
            self._notice_error = False
            self._notice = t("notice_refresh_ok") % (count, status)
        else:
            self._notice_error = True
            self._notice = t("notice_refresh_fail") % error
        if not self._boot_active:
            self._render()

    def _report_callback_exception(self, exc_type, exc_value, tb):
        logging.exception("界面回调发生异常", exc_info=(exc_type, exc_value, tb))
        self._notice = t("notice_ui_error") % exc_value
        self._notice_error = True
        try:
            if not self._boot_active:
                self._render()
        except Exception:
            pass

    def on_close(self):
        if self._closing:
            return
        self._closing = True
        if self._net_job is not None:
            try:
                self.root.after_cancel(self._net_job)
            except Exception:
                pass
            self._net_job = None
        try:
            self.service.stop()
        finally:
            self.root.destroy()


def main():
    configure_logging()
    try:
        ensure_share_root()
    except RuntimeError:
        logging.error("共享目录暂不可用，启动共享时会重试创建")
    set_windows_app_identity()
    prepare_dpi_awareness()
    load_pixel_font()
    mutex = acquire_single_instance()
    if not mutex:
        return

    root = tk.Tk()
    LanShareApp(root)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("应用启动失败")
        try:
            ctypes.windll.user32.MessageBoxW(
                None,
                t("dlg_start_fail"),
                t("app_title"),
                0x10,
            )
        except Exception:
            pass
