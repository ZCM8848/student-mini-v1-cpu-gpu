#!/usr/bin/env python3
"""Assemble the single-file demo. Everything read/written stays inside demo/."""
import base64, datetime, json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent          # demo/build
DEMO = HERE.parent                                     # demo
SRC = DEMO / "src"
DATA = HERE / "data"
ASSETS = DEMO / "assets"
OUT = DEMO / "index.html"

packs = {}
for p in sorted(DATA.glob("*.json")):
    if p.name.startswith("facts") or p.name == "example_D.json":
        continue
    packs[p.stem] = json.loads(p.read_text(encoding="utf-8"))

assets = {}
for p in ASSETS.glob("*.webp"):
    assets[p.stem] = {
        "src": "data:image/webp;base64," + base64.b64encode(p.read_bytes()).decode(),
        "bytes": p.stat().st_size,
    }

body = (SRC / "body.html").read_text(encoding="utf-8")
css = (SRC / "style.css").read_text(encoding="utf-8")
js_parts = []
for name in ["data.js", "engine.js", "scenes.js", "charts.js", "app.js"]:
    p = SRC / name
    if p.exists():
        js_parts.append(f"/* ================= {name} ================= */\n" + p.read_text(encoding="utf-8"))
js = "\n".join(js_parts)

# data URIs in markup
def img_repl(m):
    key = m.group(1)
    if key not in assets:
        raise SystemExit(f"missing asset {key}")
    return assets[key]["src"]
body = re.sub(r"__IMG:([a-z0-9_]+)__", img_repl, body)

meta = {
    "build": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "packs": {k: len(json.dumps(v)) for k, v in packs.items()},
    "assets": {k: v["bytes"] for k, v in assets.items()},
}
payload = "window.__META=" + json.dumps(meta, ensure_ascii=False) + ";\n"
payload += "window.__PACKS=" + json.dumps(packs, ensure_ascii=False, separators=(",", ":")) + ";"

# never let a data string close the script element
for blob in (payload, js):
    if "</script" in blob.lower():
        raise SystemExit("script terminator found in payload")
payload = payload.replace("<", "\\u003c")

html = body.replace("/*__CSS__*/", css).replace("/*__DATA__*/", payload).replace("/*__JS__*/", js)
OUT.write_text(html, encoding="utf-8")
kb = OUT.stat().st_size / 1024
print(f"index.html {kb/1024:.2f} MB  (assets {sum(assets[k]['bytes'] for k in assets)/1024:.0f} KB, "
      f"data {sum(len(json.dumps(v)) for v in packs.values())/1024:.0f} KB, js+css {(len(js)+len(css))/1024:.0f} KB)")
