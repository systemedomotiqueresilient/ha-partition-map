"""Fixtures communes aux tests de Partition Map."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

from aiohasupervisor import SupervisorError
from homeassistant.components.hassio import handler as hassio_handler
from homeassistant.helpers import update_coordinator

# Les tests tournent sur HA 2026.2.3 (dernière version pour Python 3.13), mais
# Partition Map exige HA 2026.12 : on fournit ici les deux noms apparus depuis.
# Le client passthrough est de toute façon remplacé dans chaque test.
if not hasattr(update_coordinator, "UpdateFailedUnreachable"):
    update_coordinator.UpdateFailedUnreachable = update_coordinator.UpdateFailed
if not hasattr(hassio_handler, "get_supervisor_passthrough_client"):

    def _missing_passthrough(hass: Any) -> Any:
        raise RuntimeError("client passthrough non remplacé dans ce test")

    hassio_handler.get_supervisor_passthrough_client = _missing_passthrough
from aiohasupervisor.models import BackupType, MountType
from homeassistant.components.hassio.handler import HassioAPIError
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.partition_map.admin_phone import ATTR_NOTIFY_SERVICE
from custom_components.partition_map.const import DOMAIN

pytest_plugins = "pytest_homeassistant_custom_component"

HARDWARE = json.loads((Path(__file__).parent / "fixtures" / "hardware_haos_vm.json").read_text())
GB = 1_000_000_000


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Autorise le chargement de custom_components/ pendant les tests."""


class FakeSupervisor:
    """Réponses du Supervisor modifiables pendant un test."""

    def __init__(self) -> None:
        self.data_usage: tuple[float, float] | None = (29.4 * GB, 35.4 * GB)
        self.mounts: dict[str, tuple[float, float] | None] = {
            "BackUP_HAOS": (200 * GB, 215.51 * GB)
        }
        self.hardware_ok = True
        self.mounts_error = False
        # (nom, date ISO, type, {emplacement: taille}) ; None = emplacement local
        self.backups: list[tuple[str, str, str, dict[str | None, float]]] | None = [
            (
                "Automatic backup",
                "2026-12-17T03:00:00+00:00",
                "full",
                {None: 2.1 * GB, "BackUP_HAOS": 2.1 * GB},
            ),
            ("Addon", "2026-12-16T22:00:00+00:00", "partial", {".local": 1.1 * GB}),
        ]
        self.issue_types: set[str] = set()

    async def get(self, hass: HomeAssistant, path: str, timeout: int = 10) -> dict[str, Any]:
        if path == "/hardware/info":
            if not self.hardware_ok:
                raise HassioAPIError("boom")
            return HARDWARE["data"]
        if path.startswith("/host/disks/") and path.endswith("/usage"):
            name = path.split("/")[3]
            value = self.mounts.get(name)
            if value is None:
                raise HassioAPIError("mount down")
            used, total = value
            return {"id": name, "used_bytes": int(used), "total_bytes": int(total)}
        raise HassioAPIError(f"unexpected {path}")


class FakeSupervisorClient:
    """Double du client public aiohasupervisor (get_supervisor_client)."""

    def __init__(self, fake: FakeSupervisor) -> None:
        self.host = SimpleNamespace(info=self._host_info, get_disk_usage=self._disk_usage)
        self.mounts = SimpleNamespace(info=self._mounts_info)
        self.backups = SimpleNamespace(list=self._backups_list)
        self.resolution = SimpleNamespace(info=self._resolution_info)
        self._fake = fake

    async def _backups_list(self) -> Any:
        if self._fake.backups is None:
            raise SupervisorError("backups down")
        return [
            SimpleNamespace(
                slug=f"slug{i}",
                name=name,
                date=datetime.fromisoformat(date),
                type=BackupType(kind),
                location_attributes={
                    loc: SimpleNamespace(protected=False, size_bytes=int(size))
                    for loc, size in locations.items()
                },
            )
            for i, (name, date, kind, locations) in enumerate(self._fake.backups)
        ]

    async def _resolution_info(self) -> Any:
        return SimpleNamespace(
            issues=[SimpleNamespace(type=t) for t in sorted(self._fake.issue_types)]
        )

    async def _host_info(self) -> Any:
        return SimpleNamespace(hostname="haos-test")

    async def _disk_usage(self, max_depth: int = 1) -> Any:
        if self._fake.data_usage is None:
            raise SupervisorError("no usage")
        used, total = self._fake.data_usage
        return SimpleNamespace(id="root", used_bytes=int(used), total_bytes=int(total))

    async def _mounts_info(self) -> Any:
        if self._fake.mounts_error:
            raise SupervisorError("mounts down")
        return SimpleNamespace(
            default_backup_mount=None,
            mounts=[SimpleNamespace(name=n, type=MountType.CIFS) for n in self._fake.mounts],
        )


@pytest.fixture
def supervisor() -> Generator[FakeSupervisor]:
    fake = FakeSupervisor()
    client = FakeSupervisorClient(fake)
    with (
        patch(
            "custom_components.partition_map.supervisor.get_supervisor_client",
            return_value=client,
        ),
        patch(
            "custom_components.partition_map.coordinator.async_supervisor_get",
            side_effect=fake.get,
        ),
        patch(
            "custom_components.partition_map._async_register_frontend",
            new=AsyncMock(),
        ),
    ):
        yield fake


@pytest.fixture
async def ha_deps(hass: HomeAssistant) -> None:
    """Dépendances lourdes (hassio, http…) déclarées chargées sans les démarrer."""
    from homeassistant.setup import async_setup_component

    hass.config.components.update({"frontend", "hassio", "http", "repairs", "websocket_api"})
    assert await async_setup_component(hass, "persistent_notification", {})


def add_sibling_target(
    hass: HomeAssistant,
    platform: str,
    value: str | None,
    entry_id: str = "sibling",
    domain: str = "sensor",
) -> str:
    """Simule l'entité « téléphone admin » d'une intégration sœur."""
    registry = er.async_get(hass)
    entity = registry.async_get_or_create(
        domain,
        platform,
        f"{entry_id}_admin_notify_target",
        suggested_object_id=f"{platform}_{entry_id}_admin_phone",
    )
    hass.states.async_set(entity.entity_id, value or "unknown", {ATTR_NOTIFY_SERVICE: value})
    return entity.entity_id


def make_entry(**kwargs: Any) -> MockConfigEntry:
    params: dict[str, Any] = {
        "domain": DOMAIN,
        "title": "Partition Map",
        "data": {"admin_notify_target": None},
        "version": 1,
        "minor_version": 2,
    }
    params.update(kwargs)
    return MockConfigEntry(**params)
