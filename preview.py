#!/usr/bin/env python3
"""Make a copy of dist/ with relative links (for previewing without a web server)."""
import re, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SRC, OUT = ROOT / "dist", ROOT / "dist-preview"
if OUT.exists(): shutil.rmtree(OUT)
shutil.copytree(SRC, OUT)
pat = re.compile(r'(href|src)="/(?!/)([^"#?]*)([#?][^"]*)?"')
for f in OUT.rglob("*.html"):
    pre = "../" * (len(f.relative_to(OUT).parts) - 1)
    def fix(m):
        attr, path, tail = m.group(1), m.group(2), m.group(3) or ""
        if path == "" or path.endswith("/"): path += "index.html"
        return f'{attr}="{pre}{path}{tail}"'
    f.write_text(pat.sub(fix, f.read_text()))
print("ok", sum(1 for _ in OUT.rglob("*.html")))
