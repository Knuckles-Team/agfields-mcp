"""Import hygiene (row R009).

Two guarantees:

1. **Negative test** — the package (and its packaging metadata) contains no
   retired connector-helper imports: no ``agent_utilities.*``, no
   ``agent-connector-sdk``, no ``native_ingest``. The scaffold generation
   those belong to is explicitly rejected here.
2. Every ``scion_sdk`` import in the package resolves against the runtime
   SDK (mirrors the fleet golden pattern).
"""

from __future__ import annotations

import ast
import importlib
import pathlib

import pytest

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R009")

PACKAGE_DIR = pathlib.Path(__file__).resolve().parent.parent / "agfields_mcp"

_RETIRED_PREFIXES = (
    "agent_utilities",
    "agent_connector_sdk",
    "agent-connector-sdk",
    "native_ingest",
)


def _python_files():
    return sorted(PACKAGE_DIR.rglob("*.py"))


def _imported_modules(tree: ast.AST) -> list[str]:
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                modules.append(node.module)
    return modules


def test_no_retired_imports():
    offenders: list[str] = []
    for path in _python_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        for module in _imported_modules(tree):
            root = module.split(".")[0]
            if root in _RETIRED_PREFIXES or module in _RETIRED_PREFIXES:
                offenders.append(f"{path.name}: {module}")
    assert not offenders, f"retired connector-helper imports found: {offenders}"


def test_packaging_metadata_has_no_retired_names():
    pyproject = (PACKAGE_DIR.parent / "pyproject.toml").read_text()
    for retired in ("agent-connector-sdk", "agent_utilities", "native_ingest"):
        assert retired not in pyproject, f"pyproject still references {retired!r}"


def test_scion_sdk_imports_resolve():
    unresolved: list[str] = []
    seen: set[str] = set()
    for path in _python_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        for module in _imported_modules(tree):
            if module == "scion_sdk" or module.startswith("scion_sdk."):
                if module in seen:
                    continue
                seen.add(module)
                try:
                    importlib.import_module(module)
                except ImportError as exc:
                    unresolved.append(f"{path.name}: {module} ({exc})")
    assert not unresolved, f"unresolved scion_sdk imports: {unresolved}"
    assert "scion_sdk.connector" in seen, (
        "the connector entry point module must be imported"
    )
