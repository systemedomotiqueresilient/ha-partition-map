# CLAUDE.md : Partition Map

Consignes pour une IA qui travaille sur ce dépôt.

## Le projet
Intégration Home Assistant personnalisée (domaine `partition_map`) :
- une vue façon GParted des disques et partitions de Home Assistant OS ;
- une surveillance de l'espace de stockage, avec alertes.

Elle est en **lecture seule** : aucune action sur les disques. Elle ne se connecte à aucun service tiers. Elle nécessite HAOS ou Supervised.

## Architecture
| Fichier | Rôle |
|---|---|
| `supervisor.py` | Seul point d'accès au Supervisor : client public `aiohasupervisor` (`async_host_info`, `async_data_usage`, `async_mounts`) et, en exception, `async_supervisor_get` (passthrough). |
| `layout.py` | Module **pur** (aucun import HA) : construit disques → partitions depuis `/hardware/info`. |
| `coordinator.py` | Occupation toutes les 5 min, partitions toutes les 30 min, puis appel aux alertes. |
| `alerts.py` | Seuils, hystérésis, persistance (`Store`), envoi des notifications. |
| `admin_phone.py` | **Module commun SDR, copié à l'identique** (voir plus bas). |
| `hub_sdr/` | **Socle commun du Hub SDR, copié à l'identique** depuis ha-sdr (0.1.4, empreintes vérifiées par `tests/test_hub.py`). Pose le panneau et le hub. |
| `hub.py` | Propre à Partition Map : descripteur de la brique et état pour la vue d'ensemble (`partition_map/hub_status`). |
| `repairs.py` | Délègue au socle la réparation de regroupement `hub_sdr_grouping`. |
| `config_flow.py` | Config flow (téléphone admin) et options flow (téléphone + seuils). |
| `sensor.py` / `binary_sensor.py` | Téléphone admin, occupation par stockage, partition orpheline. |
| `frontend/partition-map-panel.js` | Panneau sans build ; données via la commande WebSocket `partition_map/layout`. |

Endpoints utilisés : `/host/info`, `/host/disks/default/usage` et `/mounts` par le client public `aiohasupervisor` (`get_supervisor_client`) ; `/hardware/info` et `/host/disks/{montage}/usage` par le client passthrough.

**Exception à la règle « pas de bricolage »** (accordée par Mathieu le 2026-12-10, journal Evernote) : le client passthrough (`homeassistant.components.hassio.handler.get_supervisor_passthrough_client`, repli `hass.data["hassio"]`) est une API interne de HA. Il est limité aux deux lectures absentes d'`aiohasupervisor`, en GET seulement ; `tests/test_supervisor.py` échoue si une autre lecture l'utilise. Toute nouvelle lecture passe par `aiohasupervisor`. À retirer dès qu'`aiohasupervisor` propose ces lectures (proposition à home-assistant-libs/python-supervisor-client, faite par Mathieu depuis son compte).

## Convention « téléphone admin » (commune à toutes les intégrations SDR)
- `admin_phone.py` est copié **à l'identique** depuis le dépôt de référence `systemedomotiqueresilient/ha-sdr` (actuellement MODULE_VERSION 1.3.0, SHA-256 vérifié par `tests/test_admin_phone.py`). Ne jamais le modifier ici : toute évolution se fait dans ha-sdr, puis on recopie et on met à jour l'empreinte du test.
- Synchronisation entre agents : carnet Evernote « HA Intégrations – Synchro IA » (00 protocole, 01 spec, 02 journal, 10 fiche Partition Map à tenir à jour).
- Chaque intégration crée **sa propre** entité `sensor`, de catégorie `diagnostic` (HA refuse `config` sur un capteur), avec l'unique_id `<entry_id>_admin_notify_target`.
- État et attribut `notify_service` : le service choisi, ou `None` (état `unknown`).
- À l'installation : lecture seule des entités sœurs (`SIBLING_PLATFORMS`) pour préremplir. La valeur est **copiée** dans `entry.data[admin_notify_target]`.
- L'options flow écrit la cible dans `entry.data` (une seule source de vérité) et les seuils dans `entry.options`.
- Interdit : écrire dans une autre intégration ou modifier son entité.
- Envoi : toujours via `async_notify_admin` (service ou entité notify), jamais d'appel direct au service.

## Hub SDR (spec : note 03 d'Evernote)
- Le panneau n'est **plus** enregistré par Partition Map : `hub.async_register` l'inscrit dans le socle, qui pose `/partition-map` (et `/hub-sdr` quand plusieurs intégrations SDR sont regroupées). Ne pas réintroduire `panel_custom.async_register_panel`.
- `hub_sdr/` ne se modifie jamais ici : évolution dans ha-sdr, puis recopie et mise à jour des empreintes de `tests/test_hub.py`.
- `config_panel` reste `False` : Partition Map a un options flow, que la roue dentée doit continuer à ouvrir.
- Le bloc `issues.hub_sdr_grouping` des traductions (`en.json` et `fr.json`) est imposé par le socle (textes fournis par lui).

## Règles
- Aucune dépendance d'exécution (`manifest.json` → `"requirements": []`).
- Manifest conforme au modèle commun de ha-sdr : `python tools/check_manifest.py custom_components/partition_map/manifest.json VERSION` (copie du vérificateur de ha-sdr, lancé aussi par `tests/test_manifest.py`). `hacs.json` suit `manifest/hacs.template.json` (zip_release : chaque release doit porter `partition_map.zip`, construit par `.github/workflows/release.yaml`).
- Logs (consigne Bug Beacon) : tout message de niveau WARNING ou plus du logger `custom_components.partition_map` devient une réparation chez l'utilisateur. Les cas normaux ou passagers (Supervisor momentanément indisponible, montage injoignable) restent en DEBUG ; `_LOGGER.exception` est réservé aux vrais bugs.
- Ne jamais modifier le code de Sentinel ni de Spook.
- Ne jamais envoyer l'adresse e-mail du compte à un service externe.
- Textes FR et EN : pas de `strings.json` (guide du Marketplace : une intégration personnalisée livre des traductions complètes). `translations/en.json` est la référence anglaise, `translations/fr.json` a exactement les mêmes clés (un test le vérifie).
- Version minimale de HA : plancher SDR 2026.3 (`hacs.json`), vérifié par `tools/iqs_check.py` (copie de ha-sdr 1.1.0, empreinte dans `tests/test_quality_scale.py`). Une API plus récente s'importe avec un repli (exemple : `UpdateFailedUnreachable` dans `coordinator.py`).
- Flows : toujours `async_show_form`, `async_create_entry`, `async_abort` ; jamais un type en simple chaîne (TypeError depuis HA 2026.12).
- Gel : tant que Partition Map n'est pas au catalogue du Marketplace, seulement des travaux d'alignement, pas de nouvelle fonction.
- Version cohérente partout : `VERSION`, `manifest.json`, `const.py` (`VERSION`), `PANEL_VERSION` dans `frontend/partition-map-panel.js`, `pyproject.toml`, README, CHANGELOG. Si `PANEL_VERSION` est oublié, le panneau affiche « mis à jour » en permanence (un test le vérifie).
- Toute évolution de `entry.data` : incrémenter `MINOR_VERSION` du config flow et compléter `async_migrate_entry`.

## Vérifications avant livraison
```bash
pip install -r requirements_test.txt
pytest --cov            # couverture >= 50 %
python3 tools/iqs_check.py custom_components/partition_map   # niveau argent : pas encore adopté (pas de quality_scale.yaml)
ruff check custom_components/ tests/
ruff format --check custom_components/ tests/
python3 tools/check_layout.py hw.json   # sur un export réel
```
Les exports `hw*.json` ne sont pas versionnés : ils contiennent des numéros de série.
