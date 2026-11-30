"""Merge a Tailwind v3 `theme.extend` block into <repo>/design/tokens.json (coordinator, 2026-11-30).

Usage: python3 -I extract_tailwind_tokens.py <repo> <tailwind.config.ts relative path>
Reads colors, borderRadius, spacing, fontSize and fontFamily written as plain literals. Each token is named
`tw.<group>.<key>` and carries source "file:line". Run the CSS extractor first; this adds to its output.
"""

import json
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
cfg = repo / sys.argv[2]
rel = cfg.relative_to(repo).as_posix()
out = repo / "design" / "tokens.json"
data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
    "$description": "Design tokens.", "$schema": "https://design-tokens.github.io/community-group/format/", "tokens": {}}

TYPES = {"colors": "color", "borderRadius": "dimension", "spacing": "dimension", "fontSize": "dimension",
         "fontFamily": "fontFamily"}
group = None
for no, raw in enumerate(cfg.read_text(encoding="utf-8").splitlines(), 1):
    line = raw.split("//")[0]
    if m := re.match(r"\s*(\w+)\s*:\s*\{\s*$", line):
        group = m.group(1) if m.group(1) in TYPES else None
        continue
    if re.match(r"\s*\},?\s*$", line):
        group = None
        continue
    if not group:
        continue
    if m := re.match(r'\s*"?([\w-]+)"?\s*:\s*"([^"]+)"', line):
        data["tokens"][f"tw.{group}.{m.group(1)}"] = {"$type": TYPES[group], "$value": m.group(2), "source": f"{rel}:{no}"}
    elif m := re.match(r'\s*"?([\w-]+)"?\s*:\s*\[(.+)\]', line):
        fams = ", ".join(x.strip().strip('"') for x in m.group(2).split(","))
        data["tokens"][f"tw.{group}.{m.group(1)}"] = {"$type": TYPES[group], "$value": fams, "source": f"{rel}:{no}"}

out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps({"tailwind_tokens": sum(1 for k in data["tokens"] if k.startswith("tw."))}))
