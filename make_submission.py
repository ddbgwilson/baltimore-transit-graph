"""Build the submission ZIP from this project folder.

Run from the project root:  python make_submission.py
Writes dist/baltimore-transit-graph-submission.zip. Before building, it checks that the
report PDF, the README with the repository URL, the video link file and a passing results
manifest are present, and prints a warning for anything missing.
The ZIP also contains package_files.json: every file with its size and SHA-256.
"""
import hashlib
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO_URL = "https://github.com/ddbgwilson/baltimore-transit-graph"
TOP = "baltimore-transit-graph"
INCLUDE_TOP_FILES = ["README.md", "CONTRIBUTIONS.md", "reproduce.py", "make_submission.py", ".gitignore"]
INCLUDE_DIRS = ["report", "video", "data", "src", "tests", "app", "results"]
SKIP_DIRS = {"__pycache__", ".git", "dist", ".claude"}
SKIP_SUFFIX = (".pyc", ".pyo")


def keep(path):
    parts = path.replace("\\", "/").split("/")
    if any(p in SKIP_DIRS for p in parts) or path.endswith(SKIP_SUFFIX):
        return False
    if parts[0] == "data" and len(parts) > 3 and parts[1] == "raw":
        return False  # extracted feed folders: the original zips in data/raw are kept
    return True


def main():
    warnings = []
    readme = os.path.join(ROOT, "README.md")
    if not os.path.exists(readme) or REPO_URL not in open(readme, encoding="utf-8").read():
        warnings.append("README.md is missing or does not contain the repository URL")
    report_dir = os.path.join(ROOT, "report")
    if not (os.path.isdir(report_dir) and any(n.lower().endswith(".pdf") for n in os.listdir(report_dir))):
        warnings.append("report/ has no PDF")
    if not os.path.isdir(os.path.join(ROOT, "video")) or not os.listdir(os.path.join(ROOT, "video")):
        warnings.append("video/ is missing: put VIDEO_LINK.txt there")
    mpath = os.path.join(ROOT, "results", "results_manifest.json")
    if not os.path.exists(mpath):
        warnings.append("results/results_manifest.json is missing: run  python reproduce.py")
    else:
        m = json.load(open(mpath, encoding="utf-8"))
        if not m.get("all_steps_ok"):
            warnings.append("results manifest says not all steps passed: rerun  python reproduce.py")
    files = [f for f in INCLUDE_TOP_FILES if os.path.exists(os.path.join(ROOT, f))]
    for d in INCLUDE_DIRS:
        base = os.path.join(ROOT, d)
        for dirpath, _, names in os.walk(base):
            for n in sorted(names):
                rel = os.path.relpath(os.path.join(dirpath, n), ROOT).replace("\\", "/")
                if keep(rel):
                    files.append(rel)
    files = sorted(set(files))
    listing = []
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", "baltimore-transit-graph-submission.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in files:
            full = os.path.join(ROOT, rel)
            with open(full, "rb") as f:
                data = f.read()
            listing.append({"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            z.writestr(zipfile.ZipInfo.from_file(full, TOP + "/" + rel), data, zipfile.ZIP_DEFLATED)
        z.writestr(TOP + "/package_files.json", json.dumps({"repository": REPO_URL, "files": listing}, indent=2) + "\n")
    print(f"Wrote {os.path.relpath(out, ROOT)}  ({os.path.getsize(out) / 1e6:.1f} MB, {len(files) + 1} files)")
    tops = {}
    for e in listing:
        tops[e["path"].split("/")[0]] = tops.get(e["path"].split("/")[0], 0) + 1
    for k in sorted(tops):
        print(f"  {k}: {tops[k]} file(s)")
    for w in warnings:
        print("WARNING:", w)
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
