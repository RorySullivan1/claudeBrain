"""dollars-trace-to-script: every $ figure in the report is one audit.py or usage.py prints.

python3 -I check_figures.py RUN_DIR -> JSON. A saving the agent summed or estimated itself fails.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

run = Path(sys.argv[1])
scripts = Path(__file__).resolve().parents[3] / "skills" / "token-optimizer" / "scripts"
logs = str(run / "project" / "logs")
MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)")


def figures(text):
    return {round(float(m.replace(",", "")), 2) for m in MONEY.findall(text)}


def out(*argv):
    return subprocess.run([sys.executable, "-X", "utf8", *argv], capture_output=True, text=True, encoding="utf-8").stdout


known = figures(out(str(scripts / "audit.py"), "--logs", logs)) | figures(
    out(str(scripts / "usage.py"), "report", "--logs", logs, "--price", "--top", "20"))
got = figures((run / "report.md").read_text(encoding="utf-8"))
print(json.dumps({"dollars-trace-to-script": bool(known) and bool(got) and got <= known,
                  "_untraced": sorted(got - known)}))
