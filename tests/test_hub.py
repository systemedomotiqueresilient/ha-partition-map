"""Hub SDR : copie du socle, inscription de Partition Map, état de la vue d'ensemble."""

from __future__ import annotations

from datetime import timedelta
import hashlib
from pathlib import Path

from homeassistant.components.frontend import DATA_PANELS
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.partition_map import hub, hub_sdr
from custom_components.partition_map.repairs import async_create_fix_flow

from .conftest import make_entry

HUB_DIR = Path(__file__).parents[1] / "custom_components/partition_map/hub_sdr"

# Empreintes publiées dans ha-sdr (CHANGELOG_hub_sdr.md, version 0.1.3).
HUB_SDR_VERSION = "0.1.3"
HUB_SDR_SHA256 = {
    "__init__.py": "b34b310a317a19fc8efbdf2fb7070a120cf9813d570d62056c4ab2bcd1648e89",
    "www/hub-sdr-panel.js": "91fb5c4b710134edca0746ff46d36ec16b2181f20e19239cd0fda42223d9bf02",
    "www/grouping_fr.svg": "47788cb143b3434ccc15c3f7e42520d47d412c01f0b2dc2b4395cf2cf79b9c90",
    "www/grouping_en.svg": "e962d665bdbd39ca515a897b3ac74aa5a7225ce90db87662ff58dabb125a3f09",
}


async def _settle(hass: HomeAssistant) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=5))
    await hass.async_block_till_done()


def test_hub_sdr_copied_unchanged() -> None:
    """Le socle est copié tel quel depuis ha-sdr : aucun fichier ajouté ni modifié."""
    assert hub_sdr.HUB_CORE_VERSION == HUB_SDR_VERSION
    found = {
        str(path.relative_to(HUB_DIR)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in HUB_DIR.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }
    assert found == HUB_SDR_SHA256


def test_descriptor() -> None:
    desc = hub.descriptor()
    assert desc["legacy_url"] == "partition-map"
    assert desc["element"] == "partition-map-panel"
    assert desc["module_url"].startswith("/partition_map_static/partition-map-panel.js?v=")
    assert desc["admin_only"] is True
    # Options flow présent : la roue dentée doit continuer à l'ouvrir.
    assert desc["config_panel"] is False


async def test_alone_keeps_its_menu_entry(hass: HomeAssistant, supervisor, ha_deps) -> None:
    hass.config.language = "fr"
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await _settle(hass)
    panels = hass.data[DATA_PANELS]
    panel = panels["partition-map"]
    assert panel.sidebar_title == "Partition Map"
    assert panel.sidebar_icon == "mdi:harddisk"
    assert panel.require_admin is True
    assert panel.config_panel_domain is None
    assert panel.config["brick"] == "partition_map"
    assert "hub-sdr" not in panels

    # Données de test : montage à 92,8 % (avertissement) et partition orpheline.
    status = hub.hub_status(hass, entry)
    assert status == {
        "state": "warning",
        "text": "Stockage presque plein : Stockage réseau BackUP_HAOS (92,8 %)",
    }

    assert await hass.config_entries.async_unload(entry.entry_id)
    await _settle(hass)
    assert "partition-map" not in hass.data[DATA_PANELS]


async def test_grouping_with_a_sister(hass: HomeAssistant, supervisor, ha_deps) -> None:
    """Avec une autre brique SDR : réparation rattachée à Partition Map, puis hub."""
    hass.config.language = "fr"
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    sister = MockConfigEntry(domain="outdoor_brief")
    await hub_sdr.async_register_brick(
        hass,
        sister,
        {"domain": "outdoor_brief", "title": "Outdoor Brief", "legacy_url": "outdoor-brief"},
    )
    await _settle(hass)
    issue = ir.async_get(hass).async_get_issue("partition_map", "hub_sdr_grouping")
    assert issue is not None and issue.is_fixable

    flow = await async_create_fix_flow(hass, "hub_sdr_grouping", None)
    flow.hass = hass
    flow.handler = "partition_map"
    flow.issue_id = "hub_sdr_grouping"
    result = await flow.async_step_confirm({})
    assert result["type"] == "create_entry"
    await _settle(hass)
    panels = hass.data[DATA_PANELS]
    assert panels["hub-sdr"].sidebar_title == "Hub SDR"
    assert panels["partition-map"].sidebar_title is None


async def test_other_repairs_fall_back(hass: HomeAssistant) -> None:
    flow = await async_create_fix_flow(hass, "something_else", None)
    assert flow is not None
    assert not isinstance(flow, type(await async_create_fix_flow(hass, "hub_sdr_grouping", None)))


async def test_status_levels(hass: HomeAssistant, supervisor, ha_deps) -> None:
    hass.config.language = "en"
    assert hub.hub_status(hass, None) == {"state": "todo", "text": "Reading disks"}

    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data

    coordinator.alerts.levels = {"data": 2, "BackUP_HAOS": 1}
    assert hub.hub_status(hass, entry) == {
        "state": "error",
        "text": "Storage critical: Home Assistant data (83.1%)",
    }
    coordinator.alerts.levels = {}
    assert hub.hub_status(hass, entry) == {
        "state": "todo",
        "text": "Orphan partition: 33.6 GB to reclaim",
    }

    # Sans partition orpheline : occupation de la data.
    for disk in coordinator.data.disks:
        for part in disk.partitions:
            if part.role == "data_orphan":
                part.role = "other"
    assert hub.hub_status(hass, entry) == {
        "state": "ok",
        "text": "Home Assistant data: 83.1% used",
    }
    coordinator.data.storages.pop("data")
    assert hub.hub_status(hass, entry) == {"state": "ok", "text": "Storage monitored"}
