import os
import time

import requests
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP_DIR = os.path.join(ROOT, "snapshots")
JS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inject.js")

UA = ("Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36")

INJECT = open(JS_PATH, encoding="utf-8").read()


def snapshot_path(slug):
    return os.path.join(SNAP_DIR, slug + ".html")


def _session():
    s = requests.Session()
    s.headers.update({
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Upgrade-Insecure-Requests": "1",
    })
    return s


def build_snapshot(slug, url):
    """Fetch the live page and produce a self-contained clone. Returns final URL."""
    os.makedirs(SNAP_DIR, exist_ok=True)
    r = _session().get(url, timeout=30, allow_redirects=True)
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code}")
    if "html" not in r.headers.get("content-type", "").lower():
        raise RuntimeError("not an HTML document")

    soup = BeautifulSoup(r.text, "html.parser")

    # kill CSP so our inline capture layer is allowed
    for m in soup.find_all("meta"):
        h = (m.get("http-equiv") or "").lower()
        if h.startswith("content-security-policy"):
            m.decompose()

    # drop stale <base>, SRI breaks on cross-origin loads under our host
    for tag in soup.find_all(True):
        if tag.name == "base":
            tag.decompose()
            continue
        if tag.has_attr("integrity"):
            del tag["integrity"]

    # our own base => every relative asset resolves against the real site
    base_href = r.url
    if not base_href.endswith("/"):
        base_href = base_href.rsplit("/", 1)[0] + "/"

    if soup.head is None:
        head = soup.new_tag("head")
        (soup.html or soup).insert(0, head)
    else:
        head = soup.head
    head.insert(0, soup.new_tag("base", href=base_href))

    # route every form through our capture endpoint
    for f in soup.find_all("form"):
        f["action"] = "__EP__"
        f.attrs.pop("target", None)

    # inject capture layer
    script = soup.new_tag("script")
    script.string = INJECT.replace("__SLUG__", slug)
    (soup.body or soup).append(script)

    with open(snapshot_path(slug), "w", encoding="utf-8") as fh:
        fh.write(str(soup))

    return r.url


def snapshot_age(slug):
    p = snapshot_path(slug)
    if not os.path.exists(p):
        return None
    return int(time.time() - os.path.getmtime(p))


def has_snapshot(slug):
    return os.path.exists(snapshot_path(slug))


def read_snapshot(slug):
    with open(snapshot_path(slug), encoding="utf-8") as fh:
        return fh.read()