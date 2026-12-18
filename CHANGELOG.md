# Changelog

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions selon [SemVer](https://semver.org/lang/fr/).

## [0.8.0] - 2026-12-18

Première version après l'entrée au catalogue du Marketplace (18 décembre 2026, PR hacs/default #16299).

### Ajouté
- **Sauvegardes** : le panneau liste les sauvegardes du Supervisor (nom, date, type, taille par emplacement : la data ou un stockage réseau). Nouveau capteur « Sauvegardes sur la data » : place prise sur la partition de données, nombre de sauvegardes locales et totales, date de la plus récente. Lecture seule, par la bibliothèque officielle `aiohasupervisor`.
- **Blocage du Supervisor faute de place** : Partition Map lit le problème « free_space » du Supervisor (2 Gio libres ou moins sur la data : mises à jour et sauvegardes refusées) et l'affiche en tête du panneau et sur la carte du Hub SDR, en priorité.
- **Réparation explicative « ha supervisor repair »**, réservée aux administrateurs : quand la data atteint le seuil critique ou que le Supervisor bloque, elle propose d'abord de supprimer d'anciennes sauvegardes locales, puis explique ce que fait la commande, avec un avertissement (à vos risques et périls). Partition Map ne lance jamais la commande. La réparation disparaît d'elle-même, et à la suppression ou au déchargement de l'intégration.
- README : sections Sauvegardes, « Quand la data est presque pleine » et Désinstallation ; lien vers la fiche du site SDR.
- Workflow de validation : contrôle de la description et des topics du dépôt, zip de l'intégration à chaque push sur main (artefact du run).

### Modifié
- Le lien « Fiche de l'intégration » du Hub SDR mène à la page de Partition Map sur le site SDR.
- README : plus d'installation « par un lien » : Partition Map est au catalogue.

## [0.7.5] - 2026-12-18

Corrections demandées par la revue du catalogue sur une autre intégration SDR (PR hacs/default #15482), appliquées avant la revue de Partition Map. Aucune nouvelle fonction.

### Modifié
- **Version minimale : Home Assistant 2026.12.** C'est la première version qui fournit le client « passthrough » de l'intégration `hassio` par une fonction ; avant, il fallait lire `hass.data["hassio"]`, une donnée interne d'une autre intégration, ce que la revue du catalogue refuse. Ce repli est supprimé, comme celui de `UpdateFailedUnreachable`. Sur une version plus ancienne, le Marketplace propose de lui-même la 0.7.4. README : section HACS retirée, recherche dans le Marketplace en premier.
- **Panneau sans `innerHTML`** : il est construit élément par élément, toutes les données passent par `textContent` (règle du Hub SDR). Vérifié dans Chrome : rendu identique, et un nom de montage ou de partition contenant du HTML s'affiche comme du texte.
- **Plus aucun rechargement automatique de la page.** Après une mise à jour, le panneau rechargeait toute l'interface de Home Assistant une fois, sans action de l'utilisateur. Ce mécanisme propre au panneau est supprimé (`PANEL_VERSION`, `sessionStorage`, bandeau « Ctrl+F5 ») : le socle du Hub SDR affiche un bandeau avec un bouton « Recharger la page », et seul ce clic recharge.
- Socle `hub_sdr` 0.3.2, copié tel quel depuis ha-sdr (75eaf0b), empreintes vérifiées par `tests/test_hub.py`. Il apporte aussi, quand plusieurs intégrations SDR sont regroupées, la page « Compléments », l'aide à l'installation de l'application Companion dans les Réglages et les liens du site SDR dans l'À propos.

## [0.7.4] - 2026-12-17

### Corrigé
- **L'intégration ne se chargeait plus avec Home Assistant récent** (ImportError : `cannot import name 'HassioAPIError' from 'homeassistant.components.hassio'`). La 0.7.3 importait cette erreur depuis le paquet `hassio`, qui ne la réexporte plus ; elle vient maintenant de `hassio.handler`, où elle est définie. Un test vérifie que seul `get_supervisor_client` est importé depuis le paquet.

## [0.7.3] - 2026-12-13

Conformité avant l'inscription au catalogue. Aucune nouvelle fonction.

### Modifié
- Le nom d'hôte, l'occupation de la partition de données et la liste des stockages réseau sont lus par la bibliothèque officielle `aiohasupervisor` (client public de l'intégration `hassio`), au lieu du client « passthrough » interne.
- Exception documentée (README, CLAUDE.md), limitée aux deux lectures qu'`aiohasupervisor` ne propose pas : `/hardware/info` (table des partitions) et l'occupation d'un stockage réseau. Un test vérifie qu'aucune autre lecture n'utilise le client interne.

## [0.7.2] - 2026-12-05

Alignement sur les règles de publication de Home Assistant (note 04 d'Evernote, section 7), avant l'inscription au catalogue du Marketplace. Aucune nouvelle fonction.

### Modifié
- **Version minimale : Home Assistant 2026.3** (`hacs.json`), le plancher SDR.
- Plus de `strings.json` : comme le demande le guide du Marketplace, `translations/en.json` et `translations/fr.json` sont complets et ont les mêmes clés.
- Supervisor injoignable au premier chargement : `UpdateFailedUnreachable` (HA 2026.12 et plus, journalisé une fois en INFO), avec repli sur `UpdateFailed` avant 2026.12.
- README : sections d'installation Marketplace (HA 2026.11 et plus) et HACS (2026.3 à 2026.10), bouton « Ouvrir dans HACS », et passages masqués dans le Marketplace (`ha-marketplace:exclude`) pour l'installation et le badge.

### Ajouté
- `tools/iqs_check.py` 1.1.0, copié tel quel depuis ha-sdr. `tests/test_quality_scale.py` vérifie son empreinte et ses contrôles de publication (pas de `strings.json`, `en.json` présent, plancher de `hacs.json`).

## [0.7.1] - 2026-11-28

### Corrigé
- Socle commun `hub_sdr` passé en **0.1.4**, copié tel quel depuis ha-sdr (commit 934839f), empreintes vérifiées par un test. Avec une autre intégration SDR qui embarque une copie plus ancienne du socle (constaté sur l'instance de test, avec SDR Démo A en 0.1.1), les panneaux n'étaient pas mis à jour et la page affichait en boucle « Une nouvelle version est installée ».

## [0.7.0] - 2026-11-28

### Ajouté
- **Hub SDR.** Partition Map est la première brique du Hub SDR, le panneau latéral unique des intégrations SDR. Le socle commun `hub_sdr` **0.1.3** est copié tel quel depuis ha-sdr (commit e9b91d5), empreintes SHA-256 vérifiées par un test.
  - **Seule**, Partition Map garde son entrée « Partition Map » dans le menu, à la même adresse (`/partition-map`), réservée aux administrateurs.
  - **Avec une autre intégration SDR**, une réparation propose de les regrouper sous une seule entrée « Hub SDR » (`/hub-sdr`). Rien ne change avant validation. L'adresse `/partition-map` reste valable ensuite.
  - **Vue d'ensemble du hub** : l'état de Partition Map (stockage critique, presque plein, partition orpheline, sinon occupation de la data), par la nouvelle commande WebSocket `partition_map/hub_status` (administrateurs).
  - **À propos** dans le hub : version, code source, signalement d'un problème.
- `repairs.py` : la réparation de regroupement est gérée par le socle.

### Modifié
- Le panneau n'est plus enregistré par Partition Map elle-même mais par le socle commun. Dans le hub, la page laisse au hub la barre de titre et le bouton de menu, et garde ses boutons « Unités » et « Actualiser ».
- La roue dentée de l'intégration ouvre toujours les options (téléphone admin, seuils).
- `manifest.json` : `frontend` remplace `panel_custom` dans les dépendances ; `repairs` en `after_dependencies`.

## [0.6.0] - 2026-11-28

### Modifié
- Module commun `admin_phone.py` passé en **MODULE_VERSION 1.3.0**, copié tel quel depuis ha-sdr (commit bdbe0ec, SHA-256 `38f74609…8ddf8`, vérifié par un test). Le capteur « Téléphone admin » publie le marqueur `admin_phone_convention: 1` (`admin_sensor_attributes`) : Partition Map est reconnue par les intégrations SDR qui ne la listent pas. Avec une entité notify de l'application mobile, les alertes gardent leur tag et leur icône (envoi par le service du même appareil).
- **Supervisor momentanément indisponible** (mise à jour, redémarrage) : la dernière table des partitions connue est conservée et relue au cycle suivant, sans erreur dans le journal. Seul le tout premier chargement échoue encore. Évite qu'un incident passager devienne une réparation Bug Beacon.
- `manifest.json` : catégorie Marketplace `computers_network.monitoring`. Manifest vérifié par le contrôleur commun de ha-sdr (`tools/check_manifest.py`, lancé par les tests).
- `hacs.json` aligné sur le modèle commun : Home Assistant 2026.2 minimum, installation depuis le zip de la release (`partition_map.zip`).
- Licence : titulaire `systemedomotiqueresilient`.

### Ajouté
- Workflow `release.yaml` : construit `partition_map.zip` et le joint à chaque release publiée (vérifie aussi que le tag correspond à la version).
- Workflow `validate.yaml` (hassfest, HACS, ruff, pytest), absent du dépôt GitHub jusqu'ici.

## [0.5.0] - 2026-11-24

### Ajouté
- **Option « Détail du tableau des partitions »** (Simple / Détaillé) dans les options de l'intégration. En mode Simple, le tableau sous chaque barre ne liste que les partitions de données (`hassos-data`, `hassos-data-old`, `hassos-data-external`) et les partitions hors HAOS ; les partitions système (boot, noyaux, systèmes A/B, bootstate, overlay) sont masquées, avec une ligne qui indique combien. La barre, les alertes et les capteurs ne changent pas. Par défaut : Détaillé, comme avant.

## [0.4.1] - 2026-11-21

### Ajouté
- **Icône de l'intégration** dans `custom_components/partition_map/brand/` (`icon.png` 256 × 256 et `icon@2x.png` 512 × 512, fond transparent), affichée par Home Assistant 2026.3 et plus récent. Source modifiable : `assets/icon.svg`.
- Workflow GitHub `validate.yaml` : hassfest, validation HACS, ruff et pytest (couverture minimale 50 %).

### Modifié
- Module commun `admin_phone.py` passé en **MODULE_VERSION 1.2.0**, copié tel quel depuis ha-sdr (commit 77a8992, SHA-256 `1d720150…545b`, vérifié par un test). Outdoor Brief fait désormais partie des intégrations sœurs : le téléphone admin choisi dans Outdoor Brief est proposé à l'installation de Partition Map. Le code de Partition Map est inchangé.

## [0.4.0] - 2026-11-21

### Modifié
- Module commun `admin_phone.py` passé en **MODULE_VERSION 1.1.0**, copié tel quel depuis ha-sdr (commit dfc42ab, SHA-256 `32b3619e…e1f9`, vérifié par un test).
- **Le téléphone admin peut être un service** `notify.<service>` **ou une entité notify**, envoyée via `notify.send_message`. Les alertes partent par `async_notify_admin` ; un échec d'envoi est seulement journalisé.
- Le formulaire propose aussi les entités notify de l'application mobile.
- **Notifications en français : virgule décimale**, par exemple « 92,8 % utilisé (200 Go sur 216 Go, 15,5 Go libres) ». En anglais, le point est conservé.
- Notifications vers un service `notify.mobile_app_*` : ajout de `notification_icon: mdi:harddisk`, affiché par Android et ignoré par iOS.

### Corrigé
- **Panneau après une mise à jour** : le navigateur gardait l'ancien module JS, puisque l'élément personnalisé ne peut pas être redéfini et que `?v=` ne suffit pas. La commande WebSocket renvoie maintenant la version ; si elle diffère de `PANEL_VERSION`, le panneau recharge la page une fois, puis affiche un bandeau « Recharge la page ». Un test vérifie que `PANEL_VERSION` correspond à la version de l'intégration.

## [0.3.0] - 2026-11-20

### Ajouté
- Panneau : bouton **Unités : Go / Gio** pour basculer entre base 1000 (comme Home Assistant) et base 1024 (comme Proxmox et la plupart des hyperviseurs). Le choix est mémorisé dans le navigateur.
- Taille de chaque disque affichée dans les deux unités, par exemple `34,0 Gio (36,5 Go)`.
- Note explicative sous la légende : écart d'environ 7,4 % entre les deux bases, avec un exemple pris sur le premier disque. Les tailles sont lues à l'octet près, seul l'affichage est arrondi.

### Modifié
- Panneau : unités et séparateur décimal selon la langue (`Go`/`Gio` et virgule en français, `GB`/`GiB` et point en anglais).

## [0.2.0] - 2026-11-19

### Ajouté
- **Téléphone admin**, selon la convention commune aux intégrations SDR (module `admin_phone.py`, version 1.0.0) :
  - capteur diagnostic `<entry_id>_admin_notify_target`, dont l'état et l'attribut `notify_service` contiennent le service de notification choisi ;
  - à l'installation, le champ est prérempli avec la valeur publiée par une intégration sœur (Sentinel Report, Deferred Restart, Entity Inventory, Package Keeper). Plusieurs valeurs différentes donnent une liste de choix ; sans valeur, ce sont les services `notify.mobile_app_*` qui sont proposés ;
  - la valeur est copiée dans l'entrée de config et reste valable si l'intégration sœur est supprimée.
- **Options flow** : téléphone admin, seuil d'avertissement (85 % par défaut), seuil critique (95 % par défaut) et surveillance des stockages réseau.
- **Surveillance de l'espace** de la partition data active et des stockages réseau (sauvegardes, médias) :
  - un capteur « Occupation » en % par stockage ;
  - une alerte par franchissement de seuil, réarmée 2 points sous le seuil ;
  - les niveaux d'alerte sont conservés après un redémarrage ;
  - notification persistante, plus le téléphone admin s'il est défini. Le nom d'hôte figure dans le titre, et un tag `partition_map_<stockage>` remplace la notification précédente.
- Alerte unique à l'apparition d'une partition orpheline.
- Carte « Stockages réseau » dans le panneau.
- Tests pytest (36), configuration ruff, `requirements_test.txt`, fichier `VERSION`.

### Modifié
- L'occupation est relue toutes les 5 minutes, la table des partitions toutes les 30 minutes ou à la demande avec « Actualiser ».
- L'accès au Supervisor est regroupé dans `supervisor.py`.

### Migration
- Entrées 0.1.0 (config 1.1) migrées automatiquement en 1.2 : la cible du téléphone admin est ajoutée, non définie. À renseigner via **Configurer** dans l'options flow.

## [0.1.0] - 2026-11-19

### Ajouté
- Panneau latéral façon GParted : disques, partitions à l'échelle, slots A/B, partitions orphelines, espace non alloué.
- Capteur binaire « Partition orpheline ».
- Diagnostics (numéros de série masqués).
- `tools/check_layout.py` pour analyser un export `ha hardware info --raw-json` hors Home Assistant.
