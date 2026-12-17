"""Accès au Supervisor : client public d'abord, exception passthrough limitée."""

from __future__ import annotations

from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant

from custom_components.partition_map import supervisor

from .conftest import make_entry

PACKAGE = Path(__file__).parents[1] / "custom_components/partition_map"

# Seules lectures autorisées par le client passthrough (API interne de HA) :
# exception accordée le 2026-12-10, absentes d'aiohasupervisor.
PASSTHROUGH_ALLOWED = {'"/hardware/info"', 'f"/host/disks/{name}/usage"'}


def test_passthrough_limited_to_exception() -> None:
    """Le client passthrough ne sert qu'aux deux lectures de l'exception."""
    calls: set[str] = set()
    for path in PACKAGE.glob("*.py"):
        if path.name == "supervisor.py":
            continue
        source = path.read_text(encoding="utf-8")
        calls |= set(re.findall(r"async_supervisor_get\(\s*self\.hass,\s*([^,)]+)", source))
        assert "get_supervisor_passthrough_client" not in source, path.name
        assert 'hass.data["hassio"]' not in source, path.name
    assert calls == PASSTHROUGH_ALLOWED


async def test_passthrough_unwraps_data(hass: HomeAssistant) -> None:
    client = SimpleNamespace(
        send_command=AsyncMock(return_value={"result": "ok", "data": {"devices": []}})
    )
    with patch.object(supervisor, "get_supervisor_passthrough_client", return_value=client):
        assert await supervisor.async_supervisor_get(hass, "/hardware/info") == {"devices": []}
    client.send_command.assert_awaited_once_with("/hardware/info", method="get", timeout=10)


async def test_passthrough_fallback_older_core(hass: HomeAssistant) -> None:
    hass.data["hassio"] = SimpleNamespace(send_command=AsyncMock(return_value={"x": 1}))
    with patch.object(supervisor, "get_supervisor_passthrough_client", None):
        assert await supervisor.async_supervisor_get(hass, "/hardware/info") == {"x": 1}


async def test_mounts_unavailable_keeps_data(hass: HomeAssistant, supervisor, ha_deps) -> None:
    supervisor.mounts_error = True
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    storages = entry.runtime_data.data.storages
    assert set(storages) == {"data"}
    assert entry.runtime_data.data.hostname == "haos-test"


def test_hassio_public_imports_only() -> None:
    """Depuis le paquet hassio, n'importer que ce qu'il réexporte en public.

    HA a retiré HassioAPIError des réexports de hassio/__init__.py : la 0.7.3
    ne se chargeait plus (ImportError). Seul get_supervisor_client vient du
    paquet ; le reste de l'exception passthrough vient de hassio.handler.
    """
    for path in PACKAGE.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        for names in re.findall(
            r"from homeassistant\.components\.hassio import \(?([^)\n]+)", source
        ):
            imported = {n.strip() for n in names.split(",") if n.strip()}
            assert imported <= {"get_supervisor_client"}, (path.name, imported)
