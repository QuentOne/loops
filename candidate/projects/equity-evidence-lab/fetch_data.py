"""Download the pinned PyPI packages and keep only their S&P 500 CSV files.

The packages are neither installed nor imported. One fixed wheel is requested,
so this works on any platform; the CSV's SHA-256 decides whether it is kept.
"""
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from lab.data import RAW_DIR, SOURCES, check_sha256, raw_path


def fetch(name):
    source = SOURCES[name]
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(
            [sys.executable, "-m", "pip", "download", "--quiet", "--no-deps",
             "--only-binary", ":all:", "--platform", "manylinux2014_x86_64",
             "--python-version", "3.13", "--dest", folder,
             f"{source['package']}=={source['version']}"],
            check=True,
        )
        (wheel,) = Path(folder).glob("*.whl")
        with zipfile.ZipFile(wheel) as archive:
            content = archive.read(source["member"])
    check_sha256(content, name)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_path(name).write_bytes(content)


if __name__ == "__main__":
    for source_name in SOURCES:
        fetch(source_name)
        print(f"{source_name}: SHA-256 verified, saved to {raw_path(source_name)}")
