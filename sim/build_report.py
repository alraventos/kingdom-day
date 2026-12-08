#!/usr/bin/env python3
"""Turn results.json into report.html (self-contained, opens from disk). Vibe-coded by ALR."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json")))
BREAK = json.load(open(os.path.join(HERE, "breaktest.json"))) if os.path.exists(os.path.join(HERE, "breaktest.json")) else None
TEMPLATE = open(os.path.join(HERE, "report_template.html")).read()
html = TEMPLATE.replace("/*RESULTS*/", json.dumps({"r": R, "b": BREAK}))
open(os.path.join(HERE, "report.html"), "w").write(html)
print("report.html written")
