#!/usr/bin/env python3
"""Create a new development-plugin directory, using the user's own Figma plugin ID."""
import argparse, json, re, shutil
from pathlib import Path
base=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("plugin_id")
p.add_argument("destination",type=Path)
a=p.parse_args()
if not re.fullmatch(r"\d{10,24}",a.plugin_id,flags=re.ASCII):
    p.error("Expected the numeric ID from your Figma development manifest; not an account key.")
d=a.destination.resolve()
m=json.loads((base/"manifest.template.json").read_text())
m["id"]=a.plugin_id
assert all((base/k).is_file() for k in ("main.js","ui.html"))
d.mkdir(parents=False,exist_ok=False)
for f in ("main.js","ui.html"):shutil.copyfile(base/f,d/f)
(d/"manifest.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(d/"manifest.json")
