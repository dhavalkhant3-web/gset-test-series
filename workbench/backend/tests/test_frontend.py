"""Runs static/review.html's script in Node with a minimal fake DOM and fetch,
fed with real dashboard data from the core. Skipped when Node is not installed."""
import json
import os
import re
import shutil
import subprocess

import pytest

import workbench_core as core

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(HERE)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_review_dashboard_renders(tmp_path, ls_set):
    src, names = ls_set
    w = core.Workbench(tmp_path / "data")
    w.ingest([(n, open(src / n, "rb")) for n in names])
    data = tmp_path / "data.json"
    data.write_text(json.dumps({"dash": w.dashboard("04"), "docs": w.list_documents(subject="04")}, default=str),
                    encoding="utf-8")
    html = open(os.path.join(BACKEND, "static", "review.html"), encoding="utf-8").read()
    js = re.search(r"<script>(.*)</script>", html, re.S).group(1)
    out = subprocess.run(["node", os.path.join(HERE, "frontend_smoke.js"), str(data), js, "27"],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr
    res = json.loads(out.stdout)
    assert res["reviewRows"] == 2 and res["wsRows"] == 27 and res["p2Tags"] == 13 and res["p3Tags"] == 13
    assert res["docRows"] == 80 and res["exportButtons"] == 7
    assert "POST /api/recheck" in res["calls"]
