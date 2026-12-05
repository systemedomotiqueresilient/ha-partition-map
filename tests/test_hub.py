"""Brique du Hub SDR : copie du socle, descripteur et état de la vue d'ensemble."""

from __future__ import annotations

import hashlib
from pathlib import Path

from homeassistant.core import HomeAssistant
import pytest

from custom_components.partition_map import hub
from custom_components.partition_map.const import VERSION

from .conftest import GB, make_entry

ROOT = Path(__file__).parents[1] / "custom_components/partition_map/hub_sdr"

# Socle hub_sdr 0.1.4, copié tel quel depuis ha-sdr (934839f) :
# empreintes de CHANGELOG_hub_sdr.md.
HUB_SDR_SHA256 = {
    "__init__.py": "9395d68db7cbcb7875b4566b84e874feadbe3706f11492077ec238472e4c15ee",
    "www/hub-sdr-panel.js": "daabbeba82259c104e96f748ac85c4a279ab35790a2c47161005489611fbdfd8",
    "www/grouping_fr.svg": "47788cb143b3434ccc15c3f7e42520d47d412c01f0b2dc2b4395cf2cf79b9c90",
    "www/grouping_en.svg": "e962d665bdbd39ca515a897b3ac74aa5a7225ce90db87662ff58dabb125a3f09",
}


@pytest.mark.parametrize(("name", "digest"), HUB_SDR_SHA256.items())
def test_hub_sdr_copy_is_reference(name: str, digest: str) -> None:
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest


def test_descriptor() -> None:
    desc = hub.descriptor()
    assert desc["domain"] == "partition_map"
    assert desc["legacy_url"] == "partition-map"
    assert desc["admin_only"] is True
    # Partition Map a un options flow : la roue dentée doit continuer à l'ouvrir.
    assert desc["config_panel"] is False
    assert desc["status_command"] == "partition_map/hub_status"
    assert desc["version"] == VERSION
    assert desc["module_url"].endswith(f"?v={VERSION}")


def test_status_without_data(hass: HomeAssistant) -> None:
    hass.config.language = "fr"
    assert hub.hub_status(hass, None) == {
        "state": "todo",
        "text": "Lecture des disques en cours",
    }


async def _setup(hass: HomeAssistant):
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_status_levels(hass: HomeAssistant, supervisor, ha_deps) -> None:
    hass.config.language = "fr"
    entry = await _setup(hass)
    coordinator = entry.runtime_data

    # BackUP_HAOS à 92,8 % : avertissement
    status = hub.hub_status(hass, entry)
    assert status["state"] == "warning"
    assert status["text"] == "Stockage presque plein : Stockage réseau BackUP_HAOS (92,8 %)"

    # Passage en critique
    supervisor.mounts["BackUP_HAOS"] = (210 * GB, 215.51 * GB)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hub.hub_status(hass, entry)["state"] == "error"

    # Stockages revenus à la normale : il reste la partition orpheline
    supervisor.mounts["BackUP_HAOS"] = (100 * GB, 215.51 * GB)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    status = hub.hub_status(hass, entry)
    assert status["state"] == "todo"
    assert status["text"].startswith("Partition orpheline : 33,6 Go")


async def test_status_english(hass: HomeAssistant, supervisor, ha_deps) -> None:
    hass.config.language = "en"
    supervisor.mounts = {}
    entry = await _setup(hass)
    status = hub.hub_status(hass, entry)
    assert status == {"state": "todo", "text": "Orphan partition: 33.6 GB to reclaim"}
