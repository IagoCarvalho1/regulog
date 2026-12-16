"""Every Python snippet in the carveout docs runs (with carveout installed)."""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
DOCS = ["documentation/docs/carveout.md", "README.md", "packages/regulog-carveout/README.md"]
BLOCK = re.compile(r"^(?P<indent>[ \t]*)```python\n(?P<src>.*?)^(?P=indent)```", re.S | re.M)


@pytest.mark.parametrize("doc", DOCS)
def test_snippets_run(doc, monkeypatch, capsys):
    monkeypatch.chdir(ROOT)
    text = (ROOT / doc).read_text()
    ns: dict = {"__name__": "__doc_snippet__"}
    for m in BLOCK.finditer(text):
        src = textwrap.dedent(m.group("src"))
        line = text[: m.start("src")].count("\n") + 1
        exec(compile(src, f"{doc}:{line}", "exec"), ns)


def test_which_one_section_is_in_readme():
    readme = (ROOT / "README.md").read_text()
    assert "## Which one do I need?" in readme
    assert "carveout is the rulebook; regulog is the guard that consults it from inside an " \
           "agent" in readme
