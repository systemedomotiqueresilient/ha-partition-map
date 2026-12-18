"""Partition Map : vue façon GParted des disques de Home Assistant OS."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
import voluptuous as vol

from . import hub, hub_sdr
from .admin_phone import CONF_ADMIN_NOTIFY_TARGET
from .alerts import AlertManager
from .const import (
    CONF_DETAIL_LEVEL,
    DEFAULT_DETAIL_LEVEL,
    DOMAIN,
    ISSUE_SUPERVISOR_REPAIR,
    NAME,
    STATIC_URL,
)
from .coordinator import PartitionMapConfigEntry, PartitionMapCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]

FRONTEND_DIR = Path(__file__).parent / "frontend"


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """1.1 (v0.1.0, data vide) → 1.2 (cible du téléphone admin)."""
    if entry.version > 1:
        return False  # entrée créée par une version plus récente
    if entry.minor_version < 2:
        data = {**entry.data}
        data.setdefault(CONF_ADMIN_NOTIFY_TARGET, None)
        hass.config_entries.async_update_entry(entry, data=data, minor_version=2)
        _LOGGER.debug("Entrée %s migrée en 1.2", entry.entry_id)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PartitionMapConfigEntry) -> bool:
    """Configure l'intégration à partir de son entrée."""
    coordinator = PartitionMapCoordinator(hass, entry)
    coordinator.alerts = AlertManager(hass, entry)
    await coordinator.alerts.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await _async_register_frontend(hass)
    websocket_api.async_register_command(hass, ws_layout)
    # Hub SDR : la page est posée par le socle commun, à l'adresse /partition-map
    # tant que Partition Map est seule, puis dans le hub (/hub-sdr).
    await hub.async_register(hass, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # Cible ou seuils modifiés par l'options flow : on recharge.
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: PartitionMapConfigEntry) -> bool:
    """Décharge l'intégration ; le Hub SDR retire ou réorganise les panneaux."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await hub_sdr.async_unregister_brick(hass, entry)
        ir.async_delete_issue(hass, DOMAIN, ISSUE_SUPERVISOR_REPAIR)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Suppression définitive : on efface l'état des alertes et on quitte le hub."""
    await AlertManager(hass, entry).async_remove()
    await hub_sdr.async_remove_brick(hass, entry)


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Sert le JS de la page. Le panneau lui-même est posé par le Hub SDR."""
    if not hass.data.get(f"{DOMAIN}_static"):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
        )
        hass.data[f"{DOMAIN}_static"] = True


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/layout",
        vol.Optional("refresh", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_layout(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Renvoie le modèle des disques et des stockages au panneau."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", f"{NAME} n'est pas chargé")
        return
    coordinator: PartitionMapCoordinator = entries[0].runtime_data
    if msg["refresh"]:
        await coordinator.async_refresh_layout()
    if coordinator.data is None:
        connection.send_error(msg["id"], "no_data", "Aucune donnée disponible")
        return
    connection.send_result(msg["id"], layout_payload(entries[0], coordinator))


def layout_payload(entry: ConfigEntry, coordinator: PartitionMapCoordinator) -> dict[str, Any]:
    """Modèle complet + réglages d'affichage du panneau."""
    payload = coordinator.data.as_dict()
    payload[CONF_DETAIL_LEVEL] = entry.options.get(CONF_DETAIL_LEVEL, DEFAULT_DETAIL_LEVEL)
    return payload
