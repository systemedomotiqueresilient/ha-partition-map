"""Accès en lecture à l'API du Supervisor.

Tout ce que la bibliothèque officielle aiohasupervisor sait lire passe par
elle (client public de l'intégration hassio : get_supervisor_client) :
nom d'hôte, occupation de la partition de données, liste des montages,
liste des sauvegardes et problèmes signalés par le Supervisor.

Exception, limitée à deux lectures qu'aiohasupervisor ne propose pas :
/hardware/info (disques et partitions, le cœur de Partition Map) et
/host/disks/<montage>/usage (occupation d'un stockage réseau). Elles passent
par le client « passthrough » de l'intégration hassio
(get_supervisor_passthrough_client, HA 2026.12 et plus), une API interne de
Home Assistant, en GET seulement ; jamais par les données internes de
l'intégration hassio dans hass.data. Exception accordée par Mathieu le
2026-12-10, documentée dans le README et le CLAUDE.md ; à retirer dès que
aiohasupervisor proposera ces lectures.
"""

from __future__ import annotations

from typing import Any

from aiohasupervisor import SupervisorError
from aiohasupervisor.models.backups import LOCATION_LOCAL_STORAGE
from homeassistant.components.hassio import get_supervisor_client
from homeassistant.components.hassio.handler import (
    HassioAPIError,
    get_supervisor_passthrough_client,
)
from homeassistant.core import HomeAssistant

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


async def async_backups(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Sauvegardes connues du Supervisor, avec leur taille par emplacement.

    Emplacement None ou ".local" : la partition de données ; sinon le nom du
    montage réseau.
    """
    backups = await get_supervisor_client(hass).backups.list()
    result = []
    for backup in backups:
        locations = {
            ("" if loc in (None, LOCATION_LOCAL_STORAGE) else str(loc)): int(attrs.size_bytes)
            for loc, attrs in (backup.location_attributes or {}).items()
        }
        result.append(
            {
                "slug": backup.slug,
                "name": backup.name,
                "date": backup.date.isoformat(),
                "type": str(backup.type),
                "locations": locations,
            }
        )
    return result


async def async_supervisor_issue_types(hass: HomeAssistant) -> set[str]:
    """Types des problèmes signalés par le Supervisor (« free_space »…)."""
    info = await get_supervisor_client(hass).resolution.info()
    return {str(issue.type) for issue in info.issues}


async def async_supervisor_get(hass: HomeAssistant, path: str, timeout: int = 10) -> dict[str, Any]:
    """GET par le client passthrough ; renvoie le contenu de "data".

    Réservé aux deux lectures de l'exception (voir l'en-tête du module).
    Lève HassioAPIError en cas d'échec.
    """
    client = get_supervisor_passthrough_client(hass)
    result = await client.send_command(path, method="get", timeout=timeout)
    if isinstance(result, dict) and "result" in result and "data" in result:
        return result["data"]
    return result
