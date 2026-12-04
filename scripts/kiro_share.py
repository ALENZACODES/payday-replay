"""Count how many lines of code and tests were added by the Kiro session commits, from git history.

Usage: python scripts/kiro_share.py [last_commit] [--json]
Counts lines ADDED in git history (not lines that survive), for these files:
  code  = docs/py/*.py, docs/*.js, docs/*.css, docs/index.html, scripts/*.py, scripts/*.sh, tools/*.py
  tests = tests/*, except tests/fixtures/ (sample months, statements and a generated snapshot are data, not test code,
          and are left out for every commit, Kiro or not)
Kiro session commits counted as Kiro are the eighteen that were finished in Kiro (sessions 1, 2, 4, 5 and 7 to 20; there is no session 3 in this repo). Session 6 has a transcript but is mixed and is not in this set.
The session 6 commit is mixed: Kiro hit its free plan limit mid-session and the rest of that commit was
finished outside Kiro. Its lines are NOT credited to Kiro. They are reported on their own as "mixed".
"""
import collections
import json
import re
import subprocess
import sys

KIRO = {"cefc00e", "730c9d8", "5fb2e38", "e4dc4d4",              # sessions 1, 2, 4, 5 (Dec 3)
        "d88ac7b", "38ccd21", "4ddd0c7", "0bdc74c",               # sessions 7, 8, 9, 10 (Dec 4)
        "229e1b3", "f107cfd", "bcbb4a6",                          # sessions 11, 12, 13 (Dec 4)
        "c35c091", "860efdc", "10a0ade", "84b3f5b", "006494e",    # sessions 14 to 18 (Dec 4, lanes 1 to 5)
        "2a23200", "03917ca"}                                     # sessions 19 and 20 (Dec 4)
MIXED = {"2d714d8"}                                               # session 6 (Dec 3), not credited to Kiro


def kind(path):
    if path.startswith("tests/fixtures/"):
        return None
    if path.startswith("tests/"):
        return "tests"
    if re.match(r"docs/(py/.*\.py|[a-z0-9-]+\.(js|css)|index\.html)$", path) or re.match(r"(scripts|tools)/.*\.(py|sh)$", path):
        return "code"
    return None


def count(last="HEAD"):
    """Return {"commit", "code": [kiro, total, percent], "tests": [kiro, total, percent], "mixed": {"code": n, "tests": n}}.

    kiro counts only the eighteen finished Kiro session commits; the mixed session 6 commit is counted in total and in mixed, never in kiro."""
    full = subprocess.run(["git", "rev-parse", "--short=7", last], capture_output=True, text=True, check=True).stdout.strip()
    log = subprocess.run(["git", "log", "--reverse", "--format=C %h", "--numstat", last],
                         capture_output=True, text=True, check=True).stdout
    total, kiro, mixed = collections.Counter(), collections.Counter(), collections.Counter()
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
            elif cur in MIXED:
                mixed[kind(m.group(3))] += int(m.group(1))
    out = {"commit": full}
    for k in ("code", "tests"):
        out[k] = [kiro[k], total[k], round(100 * kiro[k] / total[k]) if total[k] else 0]
    out["mixed"] = {"code": mixed["code"], "tests": mixed["tests"]}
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
    print(f"mixed session 6 commit, not credited to Kiro: {res['mixed']['code']} code lines, {res['mixed']['tests']} test lines")


if __name__ == "__main__":
    main()
