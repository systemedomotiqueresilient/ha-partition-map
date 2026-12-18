"""0.8.0 : liste des sauvegardes, blocage du Supervisor, réparation explicative."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from custom_components.partition_map import hub
from custom_components.partition_map.const import DOMAIN, ISSUE_SUPERVISOR_REPAIR, SITE_URL

from .conftest import GB, make_entry


async def _setup(hass: HomeAssistant):
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _state(hass: HomeAssistant, unique_id: str):
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)
    return hass.states.get(entity_id)


async def test_backups_listed(hass: HomeAssistant, supervisor, ha_deps) -> None:
    entry = await _setup(hass)
    data = entry.runtime_data.data
    assert [b.name for b in data.backups] == ["Automatic backup", "Addon"]  # plus récente d'abord
    assert data.backups[0].locations == {"": int(2.1 * GB), "BackUP_HAOS": int(2.1 * GB)}
    assert data.backups[0].type == "full"
    assert data.local_backups_bytes == int(2.1 * GB) + int(1.1 * GB)

    payload = data.as_dict()
    assert payload["local_backups_bytes"] == data.local_backups_bytes
    assert payload["backups"][1]["locations"] == {"": int(1.1 * GB)}

    sensor = _state(hass, f"{entry.entry_id}_local_backups")
    assert sensor.attributes["local_count"] == 2
    assert sensor.attributes["total_count"] == 2
    assert sensor.attributes["latest_local"].startswith("2026-12-17")


async def test_backups_unavailable(hass: HomeAssistant, supervisor, ha_deps) -> None:
    supervisor.backups = None
    entry = await _setup(hass)
    assert entry.runtime_data.data.backups is None
    assert entry.runtime_data.data.as_dict()["backups"] is None
    assert _state(hass, f"{entry.entry_id}_local_backups").state == "unavailable"


async def test_repair_issue_lifecycle(hass: HomeAssistant, supervisor, ha_deps) -> None:
    hass.config.language = "fr"
    registry = ir.async_get(hass)
    entry = await _setup(hass)
    coordinator = entry.runtime_data
    # Data à 83 % (seuil d'avertissement 85 %) : pas de réparation
    assert registry.async_get_issue(DOMAIN, ISSUE_SUPERVISOR_REPAIR) is None

    # Data critique : réparation explicative, jamais réparable par l'intégration
    supervisor.data_usage = (34 * GB, 35.4 * GB)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    issue = registry.async_get_issue(DOMAIN, ISSUE_SUPERVISOR_REPAIR)
    assert issue is not None
    assert issue.is_fixable is False
    assert issue.severity is ir.IssueSeverity.WARNING
    assert issue.translation_placeholders["percent"] == "96,0"
    assert issue.translation_placeholders["backups"] == "3,2 Go"

    # Retour à la normale : la réparation disparaît
    supervisor.data_usage = (10 * GB, 35.4 * GB)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert registry.async_get_issue(DOMAIN, ISSUE_SUPERVISOR_REPAIR) is None

    # Blocage signalé par le Supervisor (free_space) : réparation, même sans seuil atteint
    supervisor.issue_types = {"free_space"}
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.data.supervisor_free_space is True
    assert registry.async_get_issue(DOMAIN, ISSUE_SUPERVISOR_REPAIR) is not None
    assert hub.hub_status(hass, entry)["state"] == "error"
    assert "2 Gio" in hub.hub_status(hass, entry)["text"]

    # Déchargement : la réparation est retirée
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get_issue(DOMAIN, ISSUE_SUPERVISOR_REPAIR) is None


def test_descriptor_links_site_page() -> None:
    assert hub.descriptor()["substack_url"] == SITE_URL
    assert SITE_URL == "https://www.systemedomotiqueresilient.fr/integrations/partition-map/"
