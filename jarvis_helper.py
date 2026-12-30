#!/usr/bin/env python3
"""
Jarvis desktop helper (Python 3.8+, standard library only).

What it does
  - Serves the Jarvis app at http://localhost:8765 so the browser remembers the microphone permission.
  - Opens Jarvis in its own Chrome app window (no tabs, no address bar).
  - Lets Jarvis do things a web page cannot: raise its window when you say "Hey Jarvis",
    open WhatsApp with your message and press Enter for you, open apps, change volume, lock the screen.

Safety
  - Listens on 127.0.0.1 only. Other computers cannot reach it.
  - Every action needs a random token that only the page served by this helper knows.
  - Requests with a foreign Host or Origin header are rejected (blocks other websites from calling it).
  - Before it presses Enter in WhatsApp it checks that a WhatsApp window is in front.
    If it cannot verify that, it leaves the message typed and does NOT press Enter.

Run:  python jarvis_helper.py            (add --mini to open the small pop-up window)
"""
import argparse
import base64
import ctypes
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parent
SYSTEM = platform.system()  # 'Windows', 'Darwin', 'Linux'
TOKEN = secrets.token_urlsafe(24)
WINDOW_TITLE = "Jarvis HUD"
SEND_LOCK = threading.Lock()
CFG = {"port": 8765, "dry": False, "settle_desktop": 3.0, "settle_web": 9.0, "settle_ig": 10.0, "wait_max": 25.0}

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/sw.js": ("sw.js", "application/javascript; charset=utf-8"),
    "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
    "/icon-192.png": ("icon-192.png", "image/png"),
    "/icon-512.png": ("icon-512.png", "image/png"),
    "/icon-maskable-512.png": ("icon-maskable-512.png", "image/png"),
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- OS primitives
def sh(cmd, timeout=15, data=None):
    """Run a command (list form, never through a shell). Returns (ok, stdout)."""
    if CFG["dry"]:
        log("DRY run:", cmd)
        return True, ""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=data)
        return p.returncode == 0, (p.stdout or "").strip()
    except Exception as e:  # missing tool, timeout...
        return False, str(e)


def open_target(url):
    """Open a URL or custom-scheme link with the default handler."""
    if CFG["dry"]:
        log("DRY open:", url)
        return True
    try:
        if SYSTEM == "Windows":
            os.startfile(url)  # noqa
        elif SYSTEM == "Darwin":
            subprocess.Popen(["open", url])
        else:
            subprocess.Popen(["xdg-open", url])
        return True
    except Exception as e:
        log("open failed:", e)
        return False


VK = {"enter": 0x0D, "mute": 0xAD, "down": 0xAE, "up": 0xAF, "alt": 0x12}


def win_tap(vk):
    u = ctypes.windll.user32
    u.keybd_event(vk, 0, 0, 0)
    u.keybd_event(vk, 0, 2, 0)


def press_enter():
    if CFG["dry"]:
        log("DRY press Enter")
        return True
    if SYSTEM == "Windows":
        win_tap(VK["enter"])
        return True
    if SYSTEM == "Darwin":
        return sh(["osascript", "-e", 'tell application "System Events" to key code 36'])[0]
    if shutil.which("xdotool"):
        return sh(["xdotool", "key", "Return"])[0]
    return False


def foreground_title():
    """Title of the window in front, or None when it cannot be read."""
    if CFG["dry"]:
        return "WhatsApp Instagram (dry run)"
    try:
        if SYSTEM == "Windows":
            u = ctypes.windll.user32
            h = u.GetForegroundWindow()
            n = u.GetWindowTextLengthW(h)
            buf = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(h, buf, n + 1)
            return buf.value
        if SYSTEM == "Darwin":
            ok, app = sh(["osascript", "-e",
                          'tell application "System Events" to get name of first application process whose frontmost is true'])
            if not ok:
                return None
            if app == "Google Chrome":
                ok2, t = sh(["osascript", "-e", 'tell application "Google Chrome" to get title of active tab of front window'])
                return f"{app} {t}" if ok2 else app
            return app
        if shutil.which("xdotool"):
            ok, t = sh(["xdotool", "getactivewindow", "getwindowname"])
            return t if ok else None
    except Exception:
        return None
    return None


def win_find(sub):
    u = ctypes.windll.user32
    found = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(h, _):
        n = u.GetWindowTextLengthW(h)
        if n:
            b = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(h, b, n + 1)
            if sub.lower() in b.value.lower():
                found.append(h)
        return True

    u.EnumWindows(proc(cb), 0)
    return found


def focus_jarvis():
    """Bring the Jarvis window to the front."""
    if CFG["dry"]:
        log("DRY focus window")
        return True
    try:
        if SYSTEM == "Windows":
            wins = win_find(WINDOW_TITLE)
            if not wins:
                return False
            u = ctypes.windll.user32
            h = wins[0]
            u.ShowWindow(h, 9)  # SW_RESTORE
            win_tap(VK["alt"])  # lets SetForegroundWindow succeed
            u.SetForegroundWindow(h)
            return True
        if SYSTEM == "Darwin":
            script = (
                'tell application "Google Chrome"\n'
                "  activate\n"
                "  repeat with i from 1 to (count of windows)\n"
                f'    if title of active tab of window i contains "{WINDOW_TITLE}" then\n'
                "      set index of window i to 1\n"
                "      set minimized of window i to false\n"
                "    end if\n"
                "  end repeat\n"
                "end tell"
            )
            return sh(["osascript", "-e", script])[0]
        if shutil.which("xdotool"):
            return sh(["xdotool", "search", "--name", WINDOW_TITLE, "windowactivate"])[0]
        if shutil.which("wmctrl"):
            return sh(["wmctrl", "-a", WINDOW_TITLE])[0]
    except Exception as e:
        log("focus failed:", e)
    return False


# ---------------------------------------------------------------- actions
def whatsapp_send(phone, text, mode):
    """Open a WhatsApp chat with the text typed in, wait until WhatsApp is in front, press Enter."""
    if not re.fullmatch(r"\d{7,15}", phone or ""):
        return {"ok": False, "error": "That phone number does not look valid."}
    if not text or len(text) > 1000:
        return {"ok": False, "error": "The message is empty or too long."}
    if not SEND_LOCK.acquire(blocking=False):
        return {"ok": False, "error": "I am already sending a message. Wait a moment."}
    try:
        web = mode == "web"
        if web:
            url = f"https://web.whatsapp.com/send?phone={phone}&text={quote(text, safe='')}"
        else:
            url = f"whatsapp://send?phone={phone}&text={quote(text, safe='')}"
        log("WhatsApp ->", phone, f"({'web' if web else 'desktop'})", f"{len(text)} chars")
        if not open_target(url):
            return {"ok": False, "error": "I could not open WhatsApp."}

        deadline = time.time() + CFG["wait_max"]
        seen = False
        time.sleep(1.5)
        while time.time() < deadline:
            title = foreground_title()
            if title is None:
                return {"ok": False, "error": "I opened the chat with your message typed, but I cannot check which window is in front on this system, so I did not press Enter. Press Enter yourself."}
            if "whatsapp" in title.lower():
                seen = True
                break
            time.sleep(0.5)
        if not seen:
            return {"ok": False, "error": "WhatsApp did not come to the front in time, so I did not press Enter. Check that WhatsApp is installed and logged in."}

        time.sleep(CFG["settle_web"] if web else CFG["settle_desktop"])
        title = foreground_title() or ""
        if "whatsapp" not in title.lower():
            return {"ok": False, "error": "Another window took focus, so I did not press Enter. Your message is typed in WhatsApp."}
        if not press_enter():
            return {"ok": False, "error": "I could not press Enter. Your message is typed in WhatsApp, press Enter yourself."}
        return {"ok": True}
    finally:
        SEND_LOCK.release()



def set_clipboard(text):
    """Put text on the clipboard (used to paste into Instagram, which cannot be prefilled)."""
    if CFG["dry"]:
        log("DRY clipboard:", len(text), "chars")
        return True
    try:
        if SYSTEM == "Windows":
            b64 = base64.b64encode(text.encode("utf-8")).decode()
            ps = "Set-Clipboard -Value ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('%s')))" % b64
            return sh(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps])[0]
        if SYSTEM == "Darwin":
            return sh(["pbcopy"], data=text)[0]
        for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
            if shutil.which(cmd[0]):
                return sh(cmd, data=text)[0]
    except Exception as e:
        log("clipboard failed:", e)
    return False


def press_paste():
    if CFG["dry"]:
        log("DRY press paste")
        return True
    if SYSTEM == "Windows":
        u = ctypes.windll.user32
        u.keybd_event(0x11, 0, 0, 0)
        u.keybd_event(0x56, 0, 0, 0)
        u.keybd_event(0x56, 0, 2, 0)
        u.keybd_event(0x11, 0, 2, 0)
        return True
    if SYSTEM == "Darwin":
        return sh(["osascript", "-e", 'tell application "System Events" to keystroke "v" using command down'])[0]
    if shutil.which("xdotool"):
        return sh(["xdotool", "key", "ctrl+v"])[0]
    return False


def wait_for_window(word):
    """Wait until a window whose title contains `word` is in front. Returns True, False, or None if unreadable."""
    deadline = time.time() + CFG["wait_max"]
    time.sleep(1.5)
    while time.time() < deadline:
        title = foreground_title()
        if title is None:
            return None
        if word in title.lower():
            return True
        time.sleep(0.5)
    return False


def instagram_send(user, text):
    """Open an Instagram DM, paste the text and press Enter, only while an Instagram window is in front."""
    if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", user or ""):
        return {"ok": False, "error": "That Instagram username does not look valid."}
    if not text or len(text) > 1000:
        return {"ok": False, "error": "The message is empty or too long."}
    if not SEND_LOCK.acquire(blocking=False):
        return {"ok": False, "error": "I am already sending a message. Wait a moment."}
    try:
        log("Instagram ->", user, f"{len(text)} chars")
        if not open_target(f"https://ig.me/m/{user}"):
            return {"ok": False, "error": "I could not open Instagram."}
        seen = wait_for_window("instagram")
        if seen is None:
            return {"ok": False, "error": "I opened the chat but cannot check which window is in front on this system, so I did not type anything."}
        if not seen:
            return {"ok": False, "error": "Instagram did not come to the front in time, so I typed nothing. Check that you are logged in."}
        time.sleep(0.3 if CFG["dry"] else CFG["settle_ig"])
        if "instagram" not in (foreground_title() or "").lower():
            return {"ok": False, "error": "Another window took focus, so I typed nothing."}
        if not set_clipboard(text):
            return {"ok": False, "error": "I could not copy the message, so I typed nothing."}
        if not press_paste():
            return {"ok": False, "error": "I could not paste. The message is on your clipboard, paste it yourself."}
        time.sleep(0.9)
        if "instagram" not in (foreground_title() or "").lower():
            return {"ok": False, "error": "Focus changed after pasting, so I did not press Enter."}
        if not press_enter():
            return {"ok": False, "error": "I could not press Enter. The message is pasted, press Enter yourself."}
        return {"ok": True}
    finally:
        SEND_LOCK.release()


def open_url(url):
    if not re.fullmatch(r"https?://[^\s]{3,1900}", url or ""):
        return {"ok": False, "error": "Only normal web links can be opened."}
    return {"ok": open_target(url)}


def open_app(name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._+-]{0,39}", name or ""):
        return {"ok": False, "error": "That app name has characters I will not run."}
    log("open app:", name)
    if CFG["dry"]:
        return {"ok": True}
    try:
        if SYSTEM == "Windows":
            ok, out = sh(["cmd", "/c", "start", "", name])
        elif SYSTEM == "Darwin":
            ok, out = sh(["open", "-a", name])
        else:
            exe = shutil.which(name.lower().replace(" ", "-")) or shutil.which(name.lower())
            if exe:
                subprocess.Popen([exe])
                ok = True
            else:
                ok, out = sh(["gtk-launch", name.lower()])
        return {"ok": ok} if ok else {"ok": False, "error": f"I could not find an app called {name}."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def system_action(action):
    log("system:", action)
    if action not in ("volume_up", "volume_down", "mute", "lock"):
        return {"ok": False, "error": "Unknown action."}
    if CFG["dry"]:
        return {"ok": True}
    ok = False
    if SYSTEM == "Windows":
        if action == "lock":
            ok = sh(["rundll32.exe", "user32.dll,LockWorkStation"])[0]
        else:
            key = {"volume_up": "up", "volume_down": "down", "mute": "mute"}[action]
            for _ in range(5 if key != "mute" else 1):
                win_tap(VK[key])
            ok = True
    elif SYSTEM == "Darwin":
        if action == "lock":
            ok = sh(["pmset", "displaysleepnow"])[0]
        elif action == "mute":
            ok = sh(["osascript", "-e", "set volume output muted not (output muted of (get volume settings))"])[0]
        else:
            d = "+" if action == "volume_up" else "-"
            ok = sh(["osascript", "-e", f"set volume output volume (((output volume of (get volume settings)) {d} 10) as integer)"])[0]
    else:
        if action == "lock":
            ok = sh(["loginctl", "lock-session"])[0]
        elif shutil.which("pactl"):
            args = {"volume_up": ["set-sink-volume", "@DEFAULT_SINK@", "+10%"],
                    "volume_down": ["set-sink-volume", "@DEFAULT_SINK@", "-10%"],
                    "mute": ["set-sink-mute", "@DEFAULT_SINK@", "toggle"]}[action]
            ok = sh(["pactl"] + args)[0]
    return {"ok": ok} if ok else {"ok": False, "error": "That did not work on this system."}


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "JarvisHelper"

    def log_message(self, *a):
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        return host in ("localhost", "127.0.0.1")

    def _origin_ok(self):
        origin = self.headers.get("Origin")
        if not origin:
            return True
        p = urlparse(origin)
        return p.hostname in ("localhost", "127.0.0.1") and p.port == CFG["port"]

    def _send(self, code, body, ctype="application/json", extra=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj))

    def _authed(self):
        return secrets.compare_digest(self.headers.get("X-Jarvis-Token", ""), TOKEN)

    def do_GET(self):
        if not self._host_ok():
            return self._json(403, {"ok": False, "error": "bad host"})
        path = urlparse(self.path).path
        if path == "/api/ping":
            if not self._authed():
                return self._json(401, {"ok": False})
            return self._json(200, {"ok": True, "platform": SYSTEM, "dry": CFG["dry"]})
        item = STATIC.get(path)
        if not item:
            return self._json(404, {"ok": False})
        f = ROOT / item[0]
        if not f.is_file():
            return self._json(404, {"ok": False})
        data = f.read_bytes()
        if item[0] == "index.html":
            data = data.replace(b"__JARVIS_TOKEN__", TOKEN.encode())
        self._send(200, data, item[1])

    def _drain(self):
        """Read and discard a small request body so an early rejection closes cleanly."""
        try:
            n = min(int(self.headers.get("Content-Length") or 0), 8192)
            if n > 0:
                self.rfile.read(n)
        except Exception:
            pass

    def do_POST(self):
        if not self._host_ok() or not self._origin_ok():
            self._drain()
            return self._json(403, {"ok": False, "error": "forbidden"})
        if not self._authed():
            self._drain()
            return self._json(401, {"ok": False, "error": "unauthorized"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 8192:
                return self._json(413, {"ok": False, "error": "too large"})
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except Exception:
            return self._json(400, {"ok": False, "error": "bad request"})
        path = urlparse(self.path).path
        try:
            if path == "/api/whatsapp":
                r = whatsapp_send(str(body.get("phone", "")), str(body.get("text", "")), str(body.get("mode", "desktop")))
            elif path == "/api/instagram":
                r = instagram_send(str(body.get("user", "")), str(body.get("text", "")))
            elif path == "/api/open_url":
                r = open_url(str(body.get("url", "")))
            elif path == "/api/open_app":
                r = open_app(str(body.get("name", "")).strip())
            elif path == "/api/system":
                r = system_action(str(body.get("action", "")))
            elif path == "/api/focus":
                r = {"ok": focus_jarvis()}
            else:
                return self._json(404, {"ok": False})
        except Exception as e:
            log("error:", e)
            r = {"ok": False, "error": "Something went wrong in the helper."}
        self._json(200, r)


# ---------------------------------------------------------------- launch
def find_browser(custom=None):
    if custom and Path(custom).exists():
        return custom
    c = []
    if SYSTEM == "Windows":
        for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                c += [Path(base) / "Google/Chrome/Application/chrome.exe", Path(base) / "Microsoft/Edge/Application/msedge.exe"]
    elif SYSTEM == "Darwin":
        c += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
              Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    else:
        for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
            p = shutil.which(n)
            if p:
                c.append(Path(p))
    for p in c:
        if Path(p).exists():
            return str(p)
    return None


def launch_window(mini, browser):
    exe = find_browser(browser)
    url = f"http://localhost:{CFG['port']}/" + ("?mini=1" if mini else "")
    if not exe:
        log("Chrome or Edge not found. Open this address yourself:", url)
        return
    profile = Path.home() / ".jarvis-browser"
    size = "440,720" if mini else "1360,860"
    args = [exe, f"--app={url}", f"--user-data-dir={profile}", f"--window-size={size}",
            "--autoplay-policy=no-user-gesture-required", "--no-first-run", "--no-default-browser-check"]
    log("Opening Jarvis window:", url)
    if not CFG["dry"]:
        subprocess.Popen(args)


def main():
    ap = argparse.ArgumentParser(description="Jarvis desktop helper")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--mini", action="store_true", help="open the small pop-up window")
    ap.add_argument("--no-launch", action="store_true", help="do not open a browser window")
    ap.add_argument("--browser", help="path to chrome or edge")
    ap.add_argument("--dry-run", action="store_true", help="log actions instead of doing them (for testing)")
    a = ap.parse_args()
    CFG["port"] = a.port
    CFG["dry"] = a.dry_run
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    except OSError:
        print(f"Port {a.port} is busy. Jarvis may already be running. Try --port 8766.")
        sys.exit(1)
    log(f"Jarvis helper running on http://localhost:{a.port}  (Ctrl+C to stop)" + ("  [DRY RUN]" if a.dry_run else ""))
    if not a.no_launch:
        threading.Timer(0.8, launch_window, args=(a.mini, a.browser)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        log("Stopped.")


if __name__ == "__main__":
    main()
