# PhishGUI

Browser-based phishing framework for Termux and Kali. Serves live-refreshed
clones of popular login pages and a real-time admin panel with per-site active
visitors and captured credentials.

## Requirements

- Termux (Android) or Kali / Debian
- Python 3.9+
- `openssh` for the SSH tunnels (installed by `install.sh`)

## Install

    git clone <your-repo> phishgui && cd phishgui
    bash install.sh

`install.sh` installs dependencies, generates the admin password, pre-fetches
the tunnel binaries, seeds the database, and builds the initial snapshots.

## Run

    ./run.sh

| flag | effect |
| --- | --- |
| *(none)* | bind `0.0.0.0` — LAN reachable, default |
| `--localhost` | bind `127.0.0.1` only |
| `--lan` | force `0.0.0.0` |
| `--host 192.168.1.20` | bind a specific address |
| `--port 9090` | change port |
| `--tunnel cloudflared` | start a public tunnel immediately |

Panel: `http://127.0.0.1:8080/admin`

## Exposing it

Open the panel and pick a tunnel in the header.

- **cloudflared** — no account, `trycloudflare.com` URL, binary auto-downloads.
- **ngrok** — needs an authtoken once: paste it in the Hosting box. Get it from
  https://dashboard.ngrok.com/get-started/your-authtoken
- **localhost.run / serveo** — SSH based, no account, but the URL changes on
  every restart.

Both binaries are downloaded on first use for `aarch64` and `x86_64` and are
verified with `--version`. A supervisor restarts a crashed tunnel with
exponential backoff (max 25 attempts) and persists the public URL.

## Workflow

1. Enable the sites you want, or add your own with the *Add custom site* form.
2. Hit *refresh all live* so every snapshot is current.
3. Share `https://<public>/<slug>`, or the root page with all the links.
4. Watch the Pages grid — live visitor count and hit count per site.
5. Credentials land in the feed instantly. Export CSV at the end.

## Redirect modes

- `real` — victim lands on the genuine site (default)
- `custom` — your own URL
- `none` — stays on the "signing in" screen

## How capture works

Each snapshot is the real page with a `<base>` tag pointed at the origin, all
form actions rerouted to `/__capture/<slug>`, and a capture layer injected. It
hooks `submit`, login-button clicks, and Enter in password fields, harvests the
fields, posts them, then redirects. Duplicates within 6 seconds are dropped.

Pages that block fetching (Google, some banks) fall back to a generated
two-step login card styled with the site's brand colour and contrast-safe text.

## Layout

    phishgui.py        Flask app, routes, admin API
    core/catalog.py    seed site list
    core/db.py         SQLite schema and queries
    core/fetcher.py    snapshot fetcher and rewriter
    core/inject.js     capture layer injected into every snapshot
    core/net.py        bind resolution, LAN detection
    core/tunnel.py     binary download + tunnel supervisor
    admin/             control panel
    templates/         landing page, fallback card
    snapshots/         built clones
    bin/               downloaded tunnel binaries

## Troubleshooting

**Snapshot fetch fails** — the site is JS-gated or blocks datacenter IPs. The
fallback card is used automatically. Add the login URL directly if the homepage
redirects elsewhere.

**ngrok says authtoken required** — paste a token in the Hosting box first.

**`openssh` missing** — `pkg install openssh` (Termux) before using
localhost.run or serveo.

**Port already in use** — change the port from the Hosting box or `--port`.

**LAN URL not opening** — both devices must be on the same network, and the
Android hotspot / router must allow client isolation off.

**Tunnel dies repeatedly** — check `state`/`error` in the Hosting box; a
`gave up` state means the restart cap was hit, start it again manually.

## Legal

Cloned pages belong to their respective sites. Use this only on targets you are
authorised to test.