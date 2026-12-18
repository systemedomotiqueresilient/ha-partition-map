"""Inscription de Partition Map dans le Hub SDR (socle commun hub_sdr).

Le socle (dossier hub_sdr/) est copié à l'identique depuis ha-sdr : ne jamais
le modifier ici. Ce module ne contient que ce qui est propre à Partition Map :
le descripteur de la brique et son état pour la vue d'ensemble du hub.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
import voluptuous as vol

from . import hub_sdr
from .alerts import LEVEL_CRITICAL, LEVEL_WARNING, TEXTS, format_bytes, format_number
from .const import (
    DOMAIN,
    NAME,
    PANEL_COMPONENT,
    PANEL_ICON,
    PANEL_URL_PATH,
    SITE_URL,
    STATIC_URL,
    STORAGE_DATA,
    VERSION,
)

PANEL_JS = "partition-map-panel.js"
WS_STATUS = f"{DOMAIN}/hub_status"

STATUS_TEXTS = {
    "fr": {
        "blocked": "Mises à jour et sauvegardes bloquées par le Supervisor : moins de 2 Gio libres",
        "critical": "Stockage critique",
        "warning": "Stockage presque plein",
        "orphan": "Partition orpheline : {size} récupérables",
        "ok": "{label} : {percent} % utilisé",
        "ok_plain": "Stockage surveillé",
        "loading": "Lecture des disques en cours",
    },
    "en": {
        "blocked": "Updates and backups blocked by the Supervisor: less than 2 GiB free",
        "critical": "Storage critical",
        "warning": "Storage almost full",
        "orphan": "Orphan partition: {size} to reclaim",
        "ok": "{label}: {percent}% used",
        "ok_plain": "Storage monitored",
        "loading": "Reading disks",
    },
}


def descriptor() -> dict[str, Any]:
    """Descripteur de la brique (contrat hub_sdr_api v1)."""
    return {
        "domain": DOMAIN,
        "title": NAME,
        "icon": PANEL_ICON,
        "legacy_url": PANEL_URL_PATH,
        "element": PANEL_COMPONENT,
        "module_url": f"{STATIC_URL}/{PANEL_JS}?v={VERSION}",
        "admin_only": True,
        # Partition Map a un options flow (téléphone admin, seuils) : la roue
        # dentée doit continuer à l'ouvrir.
        "config_panel": False,
        "sections": [],
        "status_command": WS_STATUS,
        "api": "partition_map_api v1",
        "version": VERSION,
        # Lien « Fiche de l'intégration » : page du site SDR (décision du 2026-12-14 ;
        # la clé garde son nom jusqu'au socle 0.4.0)
        "substack_url": SITE_URL,
    }


async def async_register(hass: HomeAssistant, entry: ConfigEntry) -> None:
    websocket_api.async_register_command(hass, ws_hub_status)
    await hub_sdr.async_register_brick(hass, entry, descriptor())


def hub_status(hass: HomeAssistant, entry: ConfigEntry | None) -> dict[str, str]:
    """État affiché sur la carte de Partition Map dans la vue d'ensemble du hub.

    Priorité : blocage du Supervisor faute de place, stockage critique, puis
    presque plein, puis partition orpheline, sinon l'occupation de la data.
    """
    lang = "fr" if str(hass.config.language or "").lower().startswith("fr") else "en"
    s = STATUS_TEXTS[lang]
    t = TEXTS[lang]
    coordinator = getattr(entry, "runtime_data", None) if entry else None
    data = getattr(coordinator, "data", None)
    if data is None:
        return {"state": "todo", "text": s["loading"]}

    if data.supervisor_free_space:
        return {"state": "error", "text": s["blocked"]}

    alerts = coordinator.alerts
    levels = alerts.levels if alerts else {}

    def label(sid: str) -> str:
        return t["data_label"] if sid == STORAGE_DATA else t["mount_label"].format(name=sid)

    sep = " : " if lang == "fr" else ": "
    pct_unit = " %" if lang == "fr" else "%"

    def usage(sid: str) -> str:
        storage = data.storages.get(sid)
        if storage is None or storage.percent is None:
            return label(sid)
        return f"{label(sid)} ({format_number(storage.percent, 1, t['decimal'])}{pct_unit})"

    for level, state, key in (
        (LEVEL_CRITICAL, "error", "critical"),
        (LEVEL_WARNING, "warning", "warning"),
    ):
        hit = sorted(sid for sid, value in levels.items() if value == level)
        if hit:
            return {"state": state, "text": s[key] + sep + ", ".join(usage(sid) for sid in hit)}

    orphans = sum(p.size for d in data.disks for p in d.orphans)
    if orphans:
        return {
            "state": "todo",
            "text": s["orphan"].format(size=format_bytes(orphans, t["units"], t["decimal"])),
        }

    storage = data.storages.get(STORAGE_DATA)
    if storage is not None and storage.percent is not None:
        return {
            "state": "ok",
            "text": s["ok"].format(
                label=t["data_label"], percent=format_number(storage.percent, 1, t["decimal"])
            ),
        }
    return {"state": "ok", "text": s["ok_plain"]}


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): WS_STATUS})
@callback
def ws_hub_status(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    connection.send_result(msg["id"], hub_status(hass, entries[0] if entries else None))
