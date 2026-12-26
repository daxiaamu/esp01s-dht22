"""Generate local ESPHome inputs. No upload, serial access or network required."""
import base64
import html
import json
import re
import secrets
from importlib.metadata import version
from pathlib import Path

import yaml
from component import install, put

ROOT = Path(__file__).resolve().parent


def render(template, values, escape):
    text = (ROOT / template).read_text(encoding="utf8")
    return re.sub(r"@@([a-z_]+)@@", lambda m: escape(values[m[1]]), text)


def prepare(folder, release=False):
    if version("esphome") != "2026.12.2":
        raise SystemExit("Please install requirements.txt first.")
    folder.mkdir(exist_ok=True)
    settings = folder / "settings.yaml"
    if not settings.exists():
        token = secrets.token_hex(2).upper()
        defaults = (ROOT / "settings.example.yaml").read_text(encoding="utf8")
        put(settings, defaults.replace("{id}", token))
    cfg = yaml.safe_load(settings.read_text(encoding="utf-8-sig"))
    for key in ("badge", "title", "ssid", "node_name", "friendly_name"):
        val = cfg.get(key)
        if not isinstance(val, str) or not val.strip() or any(ord(c) < 32 for c in val):
            raise ValueError("Missing or invalid setting: " + key)
    cfg["node_name"] = cfg["node_name"].lower()
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,29}[a-z0-9])?", cfg["node_name"]):
        raise ValueError("Invalid node_name")
    if len(cfg["ssid"].encode()) > 32 or "$" in cfg["ssid"]:
        raise ValueError("SSID must fit 32 UTF-8 bytes and not contain ESPHome substitutions.")
    page = render("portal.html.in", cfg, html.escape)
    if release:
        # The public installer assigns the device suffix at flash time.
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,27}-[0-9A-F]{4}",cfg["ssid"]) or not cfg["node_name"].endswith(cfg["ssid"][-4:].lower()):
            raise ValueError("Use the same four-digit suffix in the SSID and node name.")
        page=page.replace("<b>"+cfg["ssid"]+"</b>",'<b id="hotspot">'+cfg["ssid"][:-4]+'…</b>')
        page=page.replace("var a=JSON.parse(t).aps;", "var c=JSON.parse(t),a=c.aps;if(c.name)$('hotspot').textContent='"+cfg["ssid"][:-4]+"'+c.name.slice(-4).toUpperCase();")
    if len(cfg["title"]) > 7 or len(cfg["badge"]) > 6 or len(cfg["ssid"]) > 20:
        page = page.replace("</style>", ".name{flex-wrap:wrap;overflow-wrap:anywhere}header>div{width:calc(100% - 105px)}footer{overflow-wrap:anywhere}.art{width:102px}</style>")
    config = render("device.yaml.in", cfg, lambda s: json.dumps(s, ensure_ascii=False))
    credentials = folder / "secrets.yaml"
    if not credentials.exists():
        keys = dict(ha_key=base64.b64encode(secrets.token_bytes(32)).decode(),
                    setup_password=secrets.token_urlsafe(12),
                    web_password=secrets.token_urlsafe(16))
        with credentials.open("x", encoding="utf8") as f:
            yaml.safe_dump(keys, f)
    install(page, folder / "components/captive_portal")
    put(folder / "portal.html", page)
    put(folder / "device.yaml", config)


if __name__ == "__main__":
    prepare(ROOT / "local")
    print("Ready. Check local/settings.yaml and keep local/secrets.yaml private.")
