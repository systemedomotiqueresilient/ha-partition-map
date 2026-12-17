"""Accès en lecture à l'API du Supervisor.

Tout ce que la bibliothèque officielle aiohasupervisor sait lire passe par
elle (client public de l'intégration hassio : get_supervisor_client) :
nom d'hôte, occupation de la partition de données, liste des montages.

Exception, limitée à deux lectures qu'aiohasupervisor ne propose pas :
/hardware/info (disques et partitions, le cœur de Partition Map) et
/host/disks/<montage>/usage (occupation d'un stockage réseau). Elles passent
par le client « passthrough » de l'intégration hassio, une API interne de
Home Assistant, en GET seulement. Exception accordée par Mathieu le
2026-12-10, documentée dans le README et le CLAUDE.md ; à retirer dès que
aiohasupervisor proposera ces lectures.
"""

from __future__ import annotations

from typing import Any

from aiohasupervisor import SupervisorError
from homeassistant.components.hassio import get_supervisor_client
from homeassistant.components.hassio.handler import HassioAPIError
from homeassistant.core import HomeAssistant

try:  # Core récent : client passthrough (non réexporté par hassio/__init__.py)
    from homeassistant.components.hassio.handler import (
        get_supervisor_passthrough_client,
    )
except ImportError:  # Core plus ancien : l'instance HassIO est dans hass.data
    get_supervisor_passthrough_client = None

# Erreurs de lecture, quel que soit le client utilisé
SUPERVISOR_ERRORS: tuple[type[Exception], ...] = (HassioAPIError, SupervisorError)


async def async_host_info(hass: HomeAssistant) -> dict[str, Any]:
    """Nom d'hôte (client public)."""
    info = await get_supervisor_client(hass).host.info()
    return {"hostname": info.hostname}


async def async_data_usage(hass: HomeAssistant) -> dict[str, Any]:
    """Occupation de la partition de données active (client public)."""
    usage = await get_supervisor_client(hass).host.get_disk_usage()
    return {"used_bytes": usage.used_bytes, "total_bytes": usage.total_bytes}


async def async_mounts(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Montages réseau déclarés dans le Supervisor (client public)."""
    info = await get_supervisor_client(hass).mounts.info()
    return [
        {"name": mount.name, "type": str(getattr(mount, "type", "") or "") or None}
        for mount in info.mounts
    ]


async def async_supervisor_get(hass: HomeAssistant, path: str, timeout: int = 10) -> dict[str, Any]:
    """GET par le client passthrough ; renvoie le contenu de "data".

    Réservé aux deux lectures de l'exception (voir l'en-tête du module).
    Lève HassioAPIError en cas d'échec.
    """
    if get_supervisor_passthrough_client is not None:
        client = get_supervisor_passthrough_client(hass)
    else:
        client = hass.data["hassio"]
    result = await client.send_command(path, method="get", timeout=timeout)
    if isinstance(result, dict) and "result" in result and "data" in result:
        return result["data"]
    return result
