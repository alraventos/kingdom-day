#!/usr/bin/env python3
"""Turn results.json into report.html (self-contained, opens from disk). Vibe-coded by ALR."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json")))
BREAK = json.load(open(os.path.join(HERE, "breaktest.json"))) if os.path.exists(os.path.join(HERE, "breaktest.json")) else None
TEMPLATE = open(os.path.join(HERE, "report_template.html")).read()
def opt(name):
    f = os.path.join(HERE, name); return json.load(open(f)) if os.path.exists(f) else None
PR, NAP = opt("princess.json"), opt("nap.json")
for d in (PR, NAP):   # the per-run rows are not needed in the page
    if d:
        for c in (d.get("configs") or {}).values(): c.pop("rows", None)
        for sc in (d.get("scenarios") or {}).values():
            for c in sc.values(): c.pop("rows", None)
html = TEMPLATE.replace("/*RESULTS*/", json.dumps({"r": R, "b": BREAK, "p": PR, "n": NAP}))
open(os.path.join(HERE, "report.html"), "w").write(html)
print("report.html written")
