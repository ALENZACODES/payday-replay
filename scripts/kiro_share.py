"""Count how many lines of code and tests were added by the Kiro session commits, from git history.

Usage: python scripts/kiro_share.py [last_commit] [--json]
Counts lines ADDED in git history (not lines that survive), for these files:
  code  = docs/py/*.py, docs/*.js, docs/style.css, docs/index.html, scripts/*.py, scripts/*.sh
  tests = tests/*, except tests/fixtures/ (sample months, statements and a generated snapshot are data, not test code,
          and are left out for every commit, Kiro or not)
Kiro session commits are the seven that carry a Kiro transcript in evidence/kiro-sessions/.
"""
import collections
import json
import re
import subprocess
import sys

KIRO = {"cefc00e", "730c9d8", "5fb2e38", "e4dc4d4", "2d714d8",   # sessions 1, 2, 4, 5, 6 (Dec 3)
        "d88ac7b", "38ccd21"}                                     # sessions 7, 8 (Dec 4)


def kind(path):
    if path.startswith("tests/fixtures/"):
        return None
    if path.startswith("tests/"):
        return "tests"
    if re.match(r"docs/(py/.*\.py|[a-z]+\.js|style\.css|index\.html)$", path) or re.match(r"scripts/.*\.(py|sh)$", path):
        return "code"
    return None


def count(last="HEAD"):
    """Return {"commit", "code": [kiro, total, percent], "tests": [kiro, total, percent]} for history up to last."""
    full = subprocess.run(["git", "rev-parse", "--short=7", last], capture_output=True, text=True, check=True).stdout.strip()
    log = subprocess.run(["git", "log", "--reverse", "--format=C %h", "--numstat", last],
                         capture_output=True, text=True, check=True).stdout
    total, kiro = collections.Counter(), collections.Counter()
    cur = None
    for line in log.splitlines():
        if line.startswith("C "):
            cur = line[2:]
            continue
        m = re.match(r"(\d+)\t(\d+)\t(.*)", line)
        if m and kind(m.group(3)):
            total[kind(m.group(3))] += int(m.group(1))
            if cur in KIRO:
                kiro[kind(m.group(3))] += int(m.group(1))
    out = {"commit": full}
    for k in ("code", "tests"):
        out[k] = [kiro[k], total[k], round(100 * kiro[k] / total[k]) if total[k] else 0]
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    res = count(args[0] if args else "HEAD")
    if "--json" in sys.argv:
        print(json.dumps(res))
        return
    for k in ("code", "tests"):
        kk, tt, pc = res[k]
        print(f"{k}: Kiro session commits added {kk} of {tt} lines ({pc} percent), history up to {res['commit']}")


if __name__ == "__main__":
    main()
