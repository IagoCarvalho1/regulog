"""Run every Python snippet in the integration docs.

Each file's ```python blocks run in order in one namespace, from the repo
root, so a later block can use names from an earlier one. Top-level
``await`` is allowed. A block directly after ``<!-- doctest: live-llm -->``
calls a live model: it is compiled and its imports are run, but the block
itself is not. A file is skipped when a framework it needs is not installed.
"""

import ast
import asyncio
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]

#: doc file -> modules its snippets need
DOCS = {
    "packages/regulog-integrations/README.md": [
        "langchain", "langgraph", "crewai", "autogen_agentchat", "claude_agent_sdk"],
    "README.md": [],
    "documentation/docs/integrations/index.md": [],
    "documentation/docs/integrations/langchain.md": ["langchain"],
    "documentation/docs/integrations/langgraph.md": ["langgraph"],
    "documentation/docs/integrations/crewai.md": ["crewai"],
    "documentation/docs/integrations/autogen.md": ["autogen_agentchat", "autogen_ext"],
    "documentation/docs/integrations/claude-sdk.md": ["claude_agent_sdk"],
    "documentation/docs/reference/agent-sdk.md": ["claude_agent_sdk"],
}

BLOCK = re.compile(r"(<!-- doctest: (?P<mark>[\w-]+) -->\s*\n)?```python\n(?P<src>.*?)```", re.S)


def snippets(path: Path):
    for m in BLOCK.finditer(path.read_text()):
        line = path.read_text()[: m.start("src")].count("\n") + 1
        yield line, m.group("mark"), m.group("src")


def _run(src: str, ns: dict, name: str) -> None:
    code = compile(src, name, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    result = eval(code, ns)
    if asyncio.iscoroutine(result):
        asyncio.run(result)


def _imports_only(src: str) -> str:
    tree = ast.parse(src)
    return "\n".join(ast.unparse(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)))


@pytest.mark.parametrize("doc", sorted(DOCS))
def test_doc_snippets_run(doc, monkeypatch, capsys):
    for module in DOCS[doc]:
        pytest.importorskip(module, reason=f"{doc} needs {module}")
    monkeypatch.chdir(ROOT)
    path = ROOT / doc
    ns: dict = {"__name__": "__doc_snippet__"}
    ran = 0
    for line, mark, src in snippets(path):
        name = f"{doc}:{line}"
        if mark == "live-llm":
            compile(src, name, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
            _run(_imports_only(src), dict(ns), name)
            continue
        assert mark is None, f"{name}: unknown doctest marker {mark!r}"
        try:
            _run(src, ns, name)
        except Exception as exc:  # pragma: no cover - the message is the point
            raise AssertionError(f"snippet at {name} failed: {exc!r}") from exc
        ran += 1
    if not ran and doc != "README.md":
        pytest.skip(f"{doc} has no runnable snippet")


def test_every_integration_page_is_covered():
    pages = {str(p.relative_to(ROOT)) for p in (ROOT / "documentation/docs/integrations").glob("*.md")}
    assert pages <= set(DOCS)
