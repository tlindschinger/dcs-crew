#!/usr/bin/env python3
"""Builds the Python that ships with DCSCrew (v1.23): mod/Mods/Services/DCSCrew/Python/
(after the v1.23 move: mod/Mods/Services/DCSCrew/Python/).

  * python.org's embeddable Python 3.12.10 for Windows amd64 (the last 3.12 release with
    Windows binaries), unpacked as it is;
  * Pillow 13.0.0, the cp312 win_amd64 wheel from PyPI, unpacked into Lib\\site-packages;
  * python312._pth with Lib\\site-packages and "import site" switched on;
  * the licences: LICENSE.txt (Python, from the embed zip) and the Pillow wheel's
    dist-info\\licenses\\LICENSE; README.txt with the sources and SHA-256 sums.

stripmap.py needs: argparse, csv, math, os, sqlite3 (_sqlite3.pyd + sqlite3.dll, both in the
embed zip), io, json, re, PIL (Image, ImageDraw, ImageFont). test/common/python_bundle_test.py
checks the folder.

Use: python3 tools/fetch_python.py [--cache DIR] [--check]
  --cache DIR  where the two downloads are kept (default /tmp/pybundle); a file already
               there with the right SHA-256 is not downloaded again
  --check      only check the folder against the downloads (no writing)
"""
import argparse
import hashlib
import io
import os
import shutil
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
CANDIDATES = [os.path.join(REPO, "mod", "Mods", "Services", "DCSCrew")]

EMBED = {
    "name": "python-3.12.10-embed-amd64.zip",
    "url": "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip",
    "sha256": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
    "md5": "fe8ef205f2e9c3ba44d0cf9954e1abd3",     # as listed on python.org/downloads/release/python-31210/
}
PILLOW = {
    "name": "pillow-13.0.0-cp312-cp312-win_amd64.whl",
    "url": "https://files.pythonhosted.org/packages/ff/cd/73a79ecdc822076002eb24b5e1e4a530b0bb5310fcb6d239abbec877110b/"
           "pillow-13.0.0-cp312-cp312-win_amd64.whl",
    "sha256": "ff3fe9eb621fbb9db4c4be33ab946f6bac5f98ab50ca8d3260503653656c961b",
}
PTH = "python312.zip\r\n.\r\nLib\\site-packages\r\n\r\n# Uncomment to run site.main() automatically\r\nimport site\r\n"

README = """DCSCrew: the Python that comes with the mod (v1.23)
==================================================

The strip map's stripmap.py runs with this Python first (pythonw.exe here), then with the
Python installed on the PC. Nothing here needs installing; it is used from this folder.

What is in it
  * Python 3.12.10, the "Windows embeddable package (64-bit)" from python.org:
    {embed_url}
    SHA-256 {embed_sha}
    (MD5 {embed_md5}, as listed on https://www.python.org/downloads/release/python-31210/)
    3.12.10 is the last Python 3.12 release with Windows binaries.
  * Pillow 13.0.0 (cp312, win_amd64) from PyPI, unpacked into Lib\\site-packages:
    {pillow_url}
    SHA-256 {pillow_sha}
  * python312._pth: Lib\\site-packages added and "import site" switched on, so Pillow is found.

Licences
  * Python: LICENSE.txt (PSF License; it also lists the licences of the parts Python
    includes, e.g. SQLite, OpenSSL, libffi).
  * Pillow: Lib\\site-packages\\pillow-13.0.0.dist-info\\licenses\\LICENSE (MIT-CMU), with the
    licences of the libraries in Pillow's wheel.

Rebuild / check: tools/fetch_python.py in the DCSCrew repository.
"""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def get(spec, cache):
    path = os.path.join(cache, spec["name"])
    if os.path.exists(path):
        with open(path, "rb") as f:
            data = f.read()
        if sha256(data) == spec["sha256"]:
            return data
    print("downloading", spec["url"])
    with urllib.request.urlopen(spec["url"]) as r:
        data = r.read()
    if sha256(data) != spec["sha256"]:
        sys.exit("SHA-256 mismatch for " + spec["name"])
    os.makedirs(cache, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return data


def expected_files(embed, wheel):
    """relative path (with /) -> bytes"""
    out = {}
    with zipfile.ZipFile(io.BytesIO(embed)) as z:
        for n in z.namelist():
            if not n.endswith("/"):
                out[n] = z.read(n)
    with zipfile.ZipFile(io.BytesIO(wheel)) as z:
        for n in z.namelist():
            if not n.endswith("/"):
                out["Lib/site-packages/" + n] = z.read(n)
    out["python312._pth"] = PTH.encode("ascii")
    out["README.txt"] = README.format(embed_url=EMBED["url"], embed_sha=EMBED["sha256"], embed_md5=EMBED["md5"],
                                      pillow_url=PILLOW["url"], pillow_sha=PILLOW["sha256"]
                                      ).replace("\n", "\r\n").encode("ascii")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="/tmp/pybundle")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=None, help="mod root (default: the first that exists)")
    a = ap.parse_args()
    root = a.root or next((c for c in CANDIDATES if os.path.isdir(os.path.join(c, "Common"))), CANDIDATES[-1])
    dest = os.path.join(root, "Python")
    files = expected_files(get(EMBED, a.cache), get(PILLOW, a.cache))
    if a.check:
        bad = []
        for rel, data in files.items():
            p = os.path.join(dest, *rel.split("/"))
            if not os.path.isfile(p):
                bad.append("missing " + rel)
            else:
                with open(p, "rb") as f:
                    if f.read() != data:
                        bad.append("differs " + rel)
        for d, _, names in os.walk(dest):
            for n in names:
                rel = os.path.relpath(os.path.join(d, n), dest).replace(os.sep, "/")
                if rel not in files:
                    bad.append("extra " + rel)
        print("\n".join(bad) if bad else "Python folder OK: %d files" % len(files))
        sys.exit(1 if bad else 0)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    for rel, data in files.items():
        p = os.path.join(dest, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
    print("wrote", dest, len(files), "files", sum(len(v) for v in files.values()), "bytes")


if __name__ == "__main__":
    main()
