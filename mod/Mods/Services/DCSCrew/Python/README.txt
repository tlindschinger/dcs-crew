DCSCrew: the Python that comes with the mod (v1.23)
==================================================

The strip map's stripmap.py runs with this Python first (pythonw.exe here), then with the
Python installed on the PC. Nothing here needs installing; it is used from this folder.

What is in it
  * Python 3.12.10, the "Windows embeddable package (64-bit)" from python.org:
    https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip
    SHA-256 4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3
    (MD5 fe8ef205f2e9c3ba44d0cf9954e1abd3, as listed on https://www.python.org/downloads/release/python-31210/)
    3.12.10 is the last Python 3.12 release with Windows binaries.
  * Pillow 13.0.0 (cp312, win_amd64) from PyPI, unpacked into Lib\site-packages:
    https://files.pythonhosted.org/packages/ff/cd/73a79ecdc822076002eb24b5e1e4a530b0bb5310fcb6d239abbec877110b/pillow-13.0.0-cp312-cp312-win_amd64.whl
    SHA-256 ff3fe9eb621fbb9db4c4be33ab946f6bac5f98ab50ca8d3260503653656c961b
  * python312._pth: Lib\site-packages added and "import site" switched on, so Pillow is found.

Licences
  * Python: LICENSE.txt (PSF License; it also lists the licences of the parts Python
    includes, e.g. SQLite, OpenSSL, libffi).
  * Pillow: Lib\site-packages\pillow-13.0.0.dist-info\licenses\LICENSE (MIT-CMU), with the
    licences of the libraries in Pillow's wheel.

Rebuild / check: tools/fetch_python.py in the DCSCrew repository.
