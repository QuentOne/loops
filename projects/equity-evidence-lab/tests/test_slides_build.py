import re
import shutil
import subprocess
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
COMMANDS = {
    "latexmk": ["latexmk", "-norc", "-pdf", "-interaction=nonstopmode", "-halt-on-error"],
    "tectonic": ["tectonic", "--keep-logs"],
}


def test_slides_build_without_overfull_boxes(tmp_path):
    tool = next((name for name in COMMANDS if shutil.which(name)), None)
    if tool is None:
        pytest.skip("neither latexmk nor tectonic is installed, so main.tex cannot be built")
    # Build a copy, so that nothing is written to the project folder.
    shutil.copy(PROJECT / "main.tex", tmp_path)
    shutil.copytree(PROJECT / "results", tmp_path / "results")
    built = subprocess.run([*COMMANDS[tool], "main.tex"], cwd=tmp_path, timeout=300,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, errors="replace")
    assert built.returncode == 0, built.stdout[-3000:]
    pdf = tmp_path / "main.pdf"
    assert pdf.exists() and pdf.read_bytes().startswith(b"%PDF")
    log = (tmp_path / "main.log").read_text(errors="replace")
    assert re.findall(r"^Overfull .*", log, flags=re.M) == []
