"""Règles de publication de HA, norme SDR (vérificateur commun de ha-sdr/quality_scale)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT / "custom_components" / "partition_map"

# Empreinte publiée dans ha-sdr (CHANGELOG_quality_scale.md) pour la version copiée.
IQS_CHECK_VERSION = "1.1.0"
IQS_CHECK_SHA256 = "f4039d561eb45567d8b57dc568438434aa3bf8f680ea65c1f4b83b4cdf904376"

sys.path.insert(0, str(ROOT / "tools"))
import iqs_check  # noqa: E402


def test_iqs_check_copied_unchanged() -> None:
    path = ROOT / "tools" / "iqs_check.py"
    assert iqs_check.IQS_CHECK_VERSION == IQS_CHECK_VERSION
    assert hashlib.sha256(path.read_bytes()).hexdigest() == IQS_CHECK_SHA256


def test_publication_rules() -> None:
    """Pas de strings.json, en.json présent, plancher de HA dans hacs.json."""
    errors = iqs_check.check_publication(INTEGRATION)
    assert errors == [], "\n".join(errors)


def _keys(data: dict, prefix: str = "") -> set[str]:
    keys: set[str] = set()
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        keys |= _keys(value, path) if isinstance(value, dict) else {path}
    return keys


def test_translations_have_same_keys() -> None:
    """en.json est la référence anglaise ; fr.json a exactement les mêmes clés."""
    en = json.loads((INTEGRATION / "translations/en.json").read_text(encoding="utf-8"))
    fr = json.loads((INTEGRATION / "translations/fr.json").read_text(encoding="utf-8"))
    assert _keys(en) == _keys(fr)
