import socket


def lan_ip():
    """Best-effort local network address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1.2)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127."):
                return ip
    except Exception:
        pass
    return "127.0.0.1"


def resolve_bind(mode, custom=""):
    if mode == "localhost":
        return "127.0.0.1"
    if mode == "custom" and custom:
        return custom
    return "0.0.0.0"


def reachable_urls(port):
    """Every address this instance can be opened from right now."""
    out = [f"http://127.0.0.1:{port}", f"http://localhost:{port}"]
    ip = lan_ip()
    if ip != "127.0.0.1":
        out.append(f"http://{ip}:{port}")
    return out