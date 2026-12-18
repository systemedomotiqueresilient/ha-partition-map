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
| `hub_sdr/` | **Socle commun du Hub SDR, copié à l'identique** depuis ha-sdr (0.3.2, empreintes vérifiées par `tests/test_hub.py`). Pose le panneau et le hub, et signale seul une nouvelle version (bandeau avec bouton « Recharger la page »). |
| `hub.py` | Propre à Partition Map : descripteur de la brique et état pour la vue d'ensemble (`partition_map/hub_status`). |
| `repairs.py` | Délègue au socle la réparation de regroupement `hub_sdr_grouping`. |
| `config_flow.py` | Config flow (téléphone admin) et options flow (téléphone + seuils). |
| `sensor.py` / `binary_sensor.py` | Téléphone admin, occupation par stockage, partition orpheline. |
| `frontend/partition-map-panel.js` | Panneau sans build ; données via la commande WebSocket `partition_map/layout`. |

Endpoints utilisés : `/host/info`, `/host/disks/default/usage` et `/mounts` par le client public `aiohasupervisor` (`get_supervisor_client`) ; `/hardware/info` et `/host/disks/{montage}/usage` par le client passthrough.

**Exception à la règle « pas de bricolage »** (accordée par Mathieu le 2026-12-10, journal Evernote) : le client passthrough (`homeassistant.components.hassio.handler.get_supervisor_passthrough_client`, apparu en HA 2026.12) est une API interne de HA. Jamais de repli sur `hass.data["hassio"]` (donnée interne d'une autre intégration, refusée par la revue du catalogue). Il est limité aux deux lectures absentes d'`aiohasupervisor`, en GET seulement ; `tests/test_supervisor.py` échoue si une autre lecture l'utilise. Toute nouvelle lecture passe par `aiohasupervisor`. À retirer dès qu'`aiohasupervisor` propose ces lectures (proposition à home-assistant-libs/python-supervisor-client, faite par Mathieu depuis son compte).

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
- Version minimale de HA : **2026.12** pour Partition Map (décision de Mathieu du 2026-12-18, au-dessus du plancher commun SDR 2026.3) : c'est la première version qui fournit le client passthrough sans passer par `hass.data`. `hacs.json` et `tools/iqs_check.py` (copie de ha-sdr 1.1.0, empreinte dans `tests/test_quality_scale.py`). Pas de repli pour les versions plus anciennes ; README sans section HACS.
- Tests : `requirements_test.txt` installe HA 2026.2.3 (dernière version pour Python 3.13) ; `tests/conftest.py` fournit les deux noms apparus depuis (`UpdateFailedUnreachable`, `get_supervisor_passthrough_client`). Vérifier aussi le chargement sur une instance HA à jour avant chaque release.
- Flows : toujours `async_show_form`, `async_create_entry`, `async_abort` ; jamais un type en simple chaîne (TypeError depuis HA 2026.12).
- Statut : **au catalogue du Marketplace** depuis le 2026-12-18 (PR hacs/default #16299). Nom et domaine figés.
- Lecture seule : Partition Map ne modifie rien (disques, sauvegardes, Supervisor). La réparation `supervisor_repair_info` explique `ha supervisor repair` sans jamais la lancer.
- Aucun accès disque sur la boucle principale (`Path.resolve()`, `exists()`, `os.path.isdir()`… compris) : tout passe par le Supervisor ou `hass.async_add_executor_job`.
- CHANGELOG au format Keep a Changelog 1.1.0 (phrase d'en-tête commune, rubriques Ajouté / Modifié / Obsolète / Supprimé / Corrigé / Sécurité), SemVer.
- Dépôt GitHub : description en anglais, topics `home-assistant` et `hacs` au minimum (contrôlés par le job `repo-metadata`), zip de l'intégration à chaque push sur main (job `build-zip`).
- Version cohérente partout : `VERSION`, `manifest.json`, `const.py` (`VERSION`), `pyproject.toml`, README, CHANGELOG.
- Panneau : DOM construit élément par élément (`h()`), données en `textContent` uniquement, **jamais `innerHTML`** (un test le vérifie).
- **Jamais de rechargement de page sans action de l'utilisateur** (revue du catalogue, PR #15482) : le panneau n'a plus de mécanisme de version propre, le socle hub_sdr s'en charge ; un test interdit `location.reload`, `sessionStorage` et `PANEL_VERSION` dans le panneau.
- Revue du catalogue (note 00, « Leçons de la revue ») : pas d'`allowlist_external_dirs`, pas de données internes d'une autre intégration (`hass.data` d'une autre intégration, signaux), imports limités au `__all__` de la version courante de HA.
- Toute évolution de `entry.data` : incrémenter `MINOR_VERSION` du config flow et compléter `async_migrate_entry`.

## Liste de fin de version (obligatoire, note 00)
Une version n'est terminée que lorsque tout est fait, dans le même tour de travail que le code :
1. CHANGELOG et versions cohérents partout (`VERSION`, manifest, `const.py`, `pyproject.toml`, badge du README).
2. Fiche Notion « Fiche intégration — Partition Map » (dossier Intégration_SDR) : version couverte, statut, HA minimum, installation, date, journal des versions.
3. Fichier `partition-map.md` remis à Mathieu pour le site (modèle de la note 25, règles de la note 26).
4. Ligne de Partition Map dans la page Notion « Suivi des intégrations SDR au Marketplace ».
5. Entrée dans la note 02 (version, commit, points 2 à 4 faits ou impossibles).
6. Bundle avec HEAD et la branche, identité `systemedomotiqueresilient <317274367+systemedomotiqueresilient@users.noreply.github.com>` sur tous les commits.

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
