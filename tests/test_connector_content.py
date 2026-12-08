"""Packaged content (FR-008).

The connector declares its identity and content explicitly through SDK
entry points, and ships prompts, skills, and ontology in-package. Prompts
are validated with the SDK's own content reader (``prompt_document`` /
``composed_text``): a prompt without ``instructions.core_directive`` is an
error, not a skipped warning.
"""

from __future__ import annotations

import importlib
import pathlib
import tomllib

import pytest
from scion_sdk.manifest.prompt_source import composed_text, prompt_document

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R008")

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGE_DIR = ROOT / "agfields_mcp"


def _pyproject() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text())


def test_entry_points_declared():
    data = _pyproject()
    entry_points = data["project"]["entry-points"]
    assert (
        entry_points["scion_sdk.connector"]["agfields-mcp"] == "agfields_mcp:connector"
    )
    assert (
        entry_points["scion_sdk.prompt_providers"]["agfields-mcp"]
        == "agfields_mcp.prompts"
    )
    assert data["project"]["scripts"]["agfields-mcp"] == "scion_sdk.cli:serve"
    dependencies = " ".join(data["project"]["dependencies"])
    assert "scion-sdk[mcp]" in dependencies

    # The declared targets resolve at runtime.
    module = importlib.import_module("agfields_mcp")
    assert hasattr(module, "connector")
    importlib.import_module("agfields_mcp.prompts")
    from scion_sdk.cli import serve  # noqa: F401 (the console-script target)


def test_packaged_content_present():
    # Prompts: present, valid JSON, and readable by the SDK content contract.
    prompts = sorted((PACKAGE_DIR / "prompts").glob("*.json"))
    assert len(prompts) == 2, "the connector ships two persona prompts"
    for path in prompts:
        document = prompt_document(path)
        assert document["type"] == "prompt"
        assert document["source"] == "agfields-mcp"
        assert composed_text(path, document).strip()

    # Skills: one trigger-oriented skill with front matter.
    skills = sorted((PACKAGE_DIR / "skills").glob("*/SKILL.md"))
    assert len(skills) == 1
    skill_text = skills[0].read_text()
    assert skill_text.startswith("---\n")
    assert "name: agfields-field-intelligence" in skill_text

    # Ontology + the ingest mapping declaration the contract digest binds.
    assert (PACKAGE_DIR / "ontology" / "agfields.ttl").is_file()
    assert (PACKAGE_DIR / "ontology" / "mappings" / "source.yaml").is_file()

    # package-data actually ships all of it.
    package_data = _pyproject()["tool"]["setuptools"]["package-data"]["agfields_mcp"]
    for pattern in ("prompts/**", "skills/**", "ontology/**"):
        assert pattern in package_data
