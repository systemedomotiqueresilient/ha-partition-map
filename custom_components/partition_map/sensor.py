"""Capteurs : téléphone admin (convention commune), occupation des stockages, sauvegardes."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfInformation
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .admin_phone import (
    ADMIN_TARGET_SUFFIX,
    CONF_ADMIN_NOTIFY_TARGET,
    admin_sensor_attributes,
    normalize_target,
)
from .const import DOMAIN, NAME, STORAGE_DATA
from .coordinator import PartitionMapConfigEntry, PartitionMapCoordinator


def device_info(entry_id: str) -> DeviceInfo:
    return DeviceInfo(identifiers={(DOMAIN, entry_id)}, name=NAME)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PartitionMapConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [AdminNotifyTargetSensor(entry)]
    # Les montages ajoutés plus tard apparaissent au prochain rechargement.
    entities.extend(StorageUsageSensor(coordinator, sid) for sid in coordinator.data.storages)
    entities.append(LocalBackupsSensor(coordinator))
    async_add_entities(entities)


class AdminNotifyTargetSensor(SensorEntity):
    """Cible de notification de l'administrateur (convention commune SDR)."""

    _attr_has_entity_name = True
    _attr_translation_key = "admin_notify_target"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False

    def __init__(self, entry: PartitionMapConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}{ADMIN_TARGET_SUFFIX}"
        self._attr_device_info = device_info(entry.entry_id)

    @property
    def _target(self) -> str | None:
        return normalize_target(self._entry.data.get(CONF_ADMIN_NOTIFY_TARGET))

    @property
    def native_value(self) -> str | None:
        return self._target  # None → état "unknown"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        # notify_service + marqueur admin_phone_convention (reconnaissance ouverte 1.3.0)
        return admin_sensor_attributes(self._target)


class StorageUsageSensor(CoordinatorEntity[PartitionMapCoordinator], SensorEntity):
    """Occupation en % de la data active ou d'un montage réseau."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: PartitionMapCoordinator, storage_id: str) -> None:
        super().__init__(coordinator)
        self._sid = storage_id
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_usage_{storage_id}"
        self._attr_device_info = device_info(entry_id)
        if storage_id == STORAGE_DATA:
            self._attr_translation_key = "data_usage"
        else:
            self._attr_translation_key = "mount_usage"
            self._attr_translation_placeholders = {"name": storage_id}

    @property
    def available(self) -> bool:
        return super().available and self._sid in self.coordinator.data.storages

    @property
    def native_value(self) -> float | None:
        storage = self.coordinator.data.storages.get(self._sid)
        return storage.percent if storage else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        storage = self.coordinator.data.storages.get(self._sid)
        if storage is None:
            return {}
        return {
            "used_bytes": storage.used_bytes,
            "total_bytes": storage.total_bytes,
            "free_bytes": storage.free_bytes,
            "kind": storage.kind,
            "mount_type": storage.mount_type,
        }


class LocalBackupsSensor(CoordinatorEntity[PartitionMapCoordinator], SensorEntity):
    """Place prise sur la partition de données par les sauvegardes locales."""

    _attr_has_entity_name = True
    _attr_translation_key = "local_backups"
    _attr_device_class = SensorDeviceClass.DATA_SIZE
    _attr_native_unit_of_measurement = UnitOfInformation.BYTES
    _attr_suggested_unit_of_measurement = UnitOfInformation.GIGABYTES
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: PartitionMapCoordinator) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_local_backups"
        self._attr_device_info = device_info(entry_id)

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.backups is not None

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.local_backups_bytes

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        backups = self.coordinator.data.backups or []
        local = [b for b in backups if "" in b.locations]
        return {
            "local_count": len(local),
            "total_count": len(backups),
            "latest_local": local[0].date if local else None,
        }
