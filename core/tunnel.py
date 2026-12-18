import os
import platform
import re
import shutil
import subprocess
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN_DIR = os.path.join(ROOT, "bin")

CF_RELEASE = "https://github.com/cloudflare/cloudflared/releases/latest/download/"
CF_ASSET = {
    "x86_64": "cloudflared-linux-amd64",
    "aarch64": "cloudflared-linux-arm64",
    "armv7l": "cloudflared-linux-arm",
}
NG_ZIP = {
    "x86_64": "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.zip",
    "aarch64": "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-arm64.zip",
    "armv7l": "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-arm.zip",
}

URL_RE = re.compile(r"https://[a-z0-9][a-z0-9.-]*\.(?:trycloudflare\.com|lhr\.life|localhost\.run|serveo\.net|ngrok-free\.app|ngrok\.io|ngrok\.app)")

BACKOFF = [3, 6, 12, 20, 30]
MAX_RESTARTS = 25


def arch():
    m = platform.machine().lower()
    if m in ("x86_64", "amd64"):
        return "x86_64"
    if m in ("aarch64", "arm64"):
        return "aarch64"
    if m.startswith("arm"):
        return "armv7l"
    return None


def _curl(url, dest):
    if shutil.which("curl"):
        if subprocess.call(["curl", "-fsSL", "--retry", "2", "--max-time", "180", "-o", dest, url]) != 0:
            raise RuntimeError("curl download failed")
        return
    urllib.request.urlretrieve(url, dest)


def _verify(path):
    try:
        subprocess.run([path, "--version"], capture_output=True, timeout=25, check=True)
    except Exception as e:
        raise RuntimeError(f"binary unusable: {e}")


def find_binary(kind):
    name = "cloudflared" if kind == "cloudflared" else "ngrok"
    p = shutil.which(name)
    if p:
        return p
    local = os.path.join(BIN_DIR, name)
    if os.path.exists(local) and os.access(local, os.X_OK):
        return local
    return None


def ensure_binary(kind):
    """Return a usable binary path, downloading it on demand."""
    found = find_binary(kind)
    if found:
        return found

    a = arch()
    if not a:
        raise RuntimeError(f"unsupported CPU arch: {platform.machine()}")

    os.makedirs(BIN_DIR, exist_ok=True)

    if kind == "cloudflared":
        asset = CF_ASSET.get(a)
        if not asset:
            raise RuntimeError("no cloudflared build for this arch")
        dest = os.path.join(BIN_DIR, "cloudflared")
        tmp = dest + ".part"
        _curl(CF_RELEASE + asset, tmp)
        os.replace(tmp, dest)
        os.chmod(dest, 0o755)
        _verify(dest)
        return dest

    if kind == "ngrok":
        zip_url = NG_ZIP.get(a)
        if not zip_url:
            raise RuntimeError("no ngrok build for this arch")
        zpath = os.path.join(BIN_DIR, "ngrok.zip")
        _curl(zip_url, zpath)
        if shutil.which("unzip"):
            subprocess.check_call(["unzip", "-oq", zpath, "-d", BIN_DIR])
        else:
            import zipfile
            zipfile.ZipFile(zpath).extractall(BIN_DIR)
        os.remove(zpath)
        dest = os.path.join(BIN_DIR, "ngrok")
        if not os.path.exists(dest):
            raise RuntimeError("ngrok binary missing after extract")
        os.chmod(dest, 0o755)
        _verify(dest)
        return dest

    raise RuntimeError("unknown tunnel kind")


class TunnelManager:
    """Supervises a tunnel process, restarts on crash, tracks the public URL."""

    def __init__(self):
        self.kind = None
        self.proc = None
        self.url = ""
        self.error = ""
        self.state = "stopped"
        self.started_at = 0
        self.restarts = 0
        self.on_url = None
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()

    # ---------- public ----------
    def start(self, kind, port, token=""):
        self.stop()
        self._stop.clear()
        self.kind = kind
        self.error = ""
        self.url = ""
        self.restarts = 0
        self.started_at = int(time.time())
        self.state = "starting"
        self._thread = threading.Thread(target=self._loop, args=(port, token), daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        with self._lock:
            p, self.proc = self.proc, None
        if p and p.poll() is None:
            try:
                p.terminate()
                p.wait(timeout=6)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        self.state = "stopped"
        self.url = ""

    def status(self):
        return {
            "kind": self.kind or "none",
            "state": self.state,
            "url": self.url,
            "error": self.error,
            "restarts": self.restarts,
            "uptime": int(time.time()) - self.started_at if self.started_at and self.state in ("running", "starting") else 0,
        }

    # ---------- internals ----------
    def _loop(self, port, token):
        attempt = 0
        while not self._stop.is_set():
            try:
                exe = ensure_binary(self.kind)
                self.state = "running"
                self._spawn(exe, port, token)
                self._read_stream()
            except Exception as e:
                self.error = str(e)
                self.state = "error"

            if self._stop.is_set():
                break

            attempt += 1
            self.restarts += 1
            if attempt > MAX_RESTARTS:
                self.state = "gave up"
                self.error = self.error or "max restarts reached"
                break
            self.state = "restarting"
            delay = BACKOFF[min(attempt - 1, len(BACKOFF) - 1)]
            if self._stop.wait(delay):
                break
        self.state = "stopped"

    def _spawn(self, exe, port, token):
        local = f"http://127.0.0.1:{port}"

        if self.kind == "cloudflared":
            cmd = [exe, "tunnel", "--url", local, "--no-autoupdate", "--loglevel", "info"]

        elif self.kind == "ngrok":
            if not token:
                raise RuntimeError("ngrok needs an authtoken (dashboard.ngrok.com/get-started/your-authtoken)")
            cmd = [exe, "http", str(port), "--log", "stdout", "--log-format", "logfmt", "--authtoken", token]

        elif self.kind == "localhost.run":
            cmd = ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "ServerAliveInterval=20",
                   "-o", "ExitOnForwardFailure=yes", "-R", f"80:127.0.0.1:{port}", "nokey@localhost.run"]

        elif self.kind == "serveo":
            cmd = ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "ExitOnForwardFailure=yes",
                   "-R", f"80:127.0.0.1:{port}", "serveo.net"]

        else:
            raise RuntimeError("unknown tunnel kind")

        if self.kind.startswith("local") or self.kind == "serveo":
            if not shutil.which("ssh"):
                raise RuntimeError("openssh not installed (pkg install openssh)")

        with self._lock:
            self.proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, bufsize=1, universal_newlines=True,
            )

    def _read_stream(self):
        proc = self.proc
        if not proc:
            return
        # ngrok exposes the URL over its local API, stdout is unreliable
        api_done = threading.Event()
        if self.kind == "ngrok":
            threading.Thread(target=self._poll_ngrok_api, args=(api_done,), daemon=True).start()

        for line in proc.stdout:
            if self._stop.is_set():
                break
            m = URL_RE.search(line or "")
            if m and not self.url:
                self._set_url(m.group(0))
            low = (line or "").lower()
            if "err_" in low or "failed" in low:
                self.error = line.strip()[:220]
        proc.wait()
        api_done.set()

    def _poll_ngrok_api(self, done):
        import json
        for _ in range(40):
            if done.is_set() or self._stop.is_set():
                return
            try:
                with urllib.request.urlopen("http://127.0.0.1:4040/api/tunnels", timeout=2) as r:
                    data = json.load(r)
                for t in data.get("tunnels", []):
                    u = t.get("public_url", "")
                    if u.startswith("https://"):
                        self._set_url(u)
                        return
            except Exception:
                pass
            time.sleep(0.6)

    def _set_url(self, url):
        if self.url == url:
            return
        self.url = url
        self.error = ""
        self.state = "running"
        if self.on_url:
            try:
                self.on_url(url)
            except Exception:
                pass