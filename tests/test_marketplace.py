"""Check both manifests using Core's bundled Marketplace on supported versions."""

import json
from importlib.util import find_spec
from pathlib import Path

import pytest


@pytest.mark.skipif(
    find_spec("homeassistant.components.marketplace") is None,
    reason="Core predates Marketplace",
)
def test_marketplace_manifests():
    from homeassistant.components.marketplace.repositories.integration import (
        _check_loadable_manifest,
    )
    from homeassistant.components.marketplace.utils.validate import (
        INTEGRATION_MANIFEST_VALUES,
        REPOSITORY_MANIFEST_VALUES,
    )

    root = Path(__file__).resolve().parents[1]
    [directory] = [
        p
        for p in (root / "custom_components").iterdir()
        if p.is_dir() and not p.name.startswith("_")
    ]
    _check_loadable_manifest(directory, directory.name)
    manifest = json.loads((directory / "manifest.json").read_text())
    repository = json.loads((root / "hacs.json").read_text())
    for key, value in repository.items():
        assert REPOSITORY_MANIFEST_VALUES[key](value) == value
    for key, validate in INTEGRATION_MANIFEST_VALUES.items():
        assert validate(manifest[key]) == manifest[key]
    assert manifest["name"] == repository["name"]
