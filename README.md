<img src="custom_components/partition_map/brand/icon.png" alt="" width="96" align="right">

# Partition Map

<!-- ha-marketplace:exclude-start -->
![Version](https://img.shields.io/badge/version-0.8.0-blue)
<!-- ha-marketplace:exclude-end -->

Vue façon GParted des disques et partitions de Home Assistant OS : partitions orphelines, espace non alloué, slots A/B, sur un seul écran.

Fiche de l'intégration sur le site SDR : <https://www.systemedomotiqueresilient.fr/integrations/partition-map/>

La carte « Stockage » de Home Assistant ne montre que la partition de données active. Après un « Déplacer le disque de données », l'ancienne partition reste sur le disque de démarrage, non montée, et l'espace ajouté en agrandissant un disque virtuel peut rester non alloué. Rien de tout ça n'apparaît dans l'interface. Partition Map l'affiche.

## Ce que ça montre

- Chaque disque avec ses partitions à l'échelle, dans l'ordre réel sur le disque
- Le rôle de chaque partition HAOS : boot, noyau et système (slot A/B, actif ou inactif), overlay, données
- L'occupation de la partition de données active
- **Les partitions orphelines** : ancienne `hassos-data` (label `hassos-data-old`) non montée
- **L'espace non alloué**, par exemple après l'agrandissement d'un disque dans Proxmox
- Deux niveaux de détail pour le tableau sous chaque barre, au choix dans les options : **Simple** ne liste que les partitions de données (`hassos-data…`), **Détaillé** liste toutes les partitions. La barre reste toujours complète.
- Les tailles en **Go** (base 1000, comme le reste de Home Assistant) ou en **Gio** (base 1024, comme Proxmox), au choix avec le bouton « Unités ». Un disque de 34 Gio dans Proxmox s'affiche 36,5 Go dans Home Assistant : c'est la même capacité, comptée dans une autre base.

Un capteur binaire `Partition orpheline` (catégorie diagnostic) passe à `on` quand de l'espace mort est détecté. Ses attributs donnent les partitions concernées, l'espace mort et l'espace non alloué en octets.

## Alertes de stockage

Partition Map surveille l'occupation de la partition data active et, si l'option est activée, des stockages réseau (partages de sauvegarde et de médias) :

- un capteur **Occupation** (%) par stockage, avec les octets utilisés, totaux et libres en attributs ;
- une alerte à **85 %** (avertissement) puis à **95 %** (critique), seuils réglables dans les options ;
- une seule notification par franchissement de seuil ; l'alerte se réarme quand l'occupation redescend de 2 points sous le seuil ;
- les niveaux sont mémorisés : un redémarrage de Home Assistant ne renvoie pas la même alerte ;
- une notification persistante dans tous les cas, plus le **téléphone admin** s'il est défini. Le titre contient le nom d'hôte, par exemple `⚠️ HAOS-Proxmox-LENOVO - Stockage presque plein`. Le tag `partition_map_<stockage>` fait remplacer la notification précédente sur le téléphone ;
- une alerte unique quand une partition orpheline apparaît.

## Sauvegardes

Le panneau liste les sauvegardes connues du Supervisor : nom, date, type (complète ou partielle) et taille sur chaque emplacement (la data ou un stockage réseau). Un capteur **Sauvegardes sur la data** donne la place qu'elles prennent sur la partition de données, avec en attributs le nombre de sauvegardes locales, le nombre total et la date de la plus récente sur la data. Rien n'est supprimé ni déplacé : la gestion des sauvegardes reste dans Paramètres → Système → Sauvegardes.

## Quand la data est presque pleine

Sous 2 Gio libres sur la data, le Supervisor refuse les mises à jour et les sauvegardes. Partition Map lit ce blocage (problème « free_space » du Supervisor) et l'affiche en tête du panneau et sur la carte du Hub SDR.

Quand la data atteint le seuil critique, ou quand le Supervisor bloque, une **réparation explicative** apparaît dans Paramètres → Système → Réparations (administrateurs). Elle propose d'abord de libérer de la place sans risque (anciennes sauvegardes stockées sur la data), puis explique ce que ferait la commande `ha supervisor repair` : suppression des conteneurs, images, cache et volumes Docker inutilisés, puis réinstallation des images manquantes. Avec un avertissement : la commande agit sur le système, à lancer à vos risques et périls, de préférence après une sauvegarde stockée ailleurs ; Système Domotique Résilient ne peut être tenu responsable d'une perte de données ou d'une panne qui en résulterait. **Partition Map ne lance jamais cette commande** : elle reste en lecture seule. La réparation disparaît d'elle-même quand l'espace redevient suffisant.

## Téléphone admin (convention commune)

Le téléphone admin est la cible de notification de l'administrateur, partagée par convention entre mes intégrations (Sentinel Report, Deferred Restart, Entity Inventory, Package Keeper, Outdoor Brief, Partition Map) :

- chaque intégration crée **sa propre** entité diagnostic « Téléphone admin » (`<entry_id>_admin_notify_target`) ; son état et son attribut `notify_service` contiennent le service choisi ;
- la cible peut être un service (`notify.mobile_app_…`) ou une entité notify de l'application mobile ;
- à l'installation, le champ est **prérempli** avec la valeur déjà définie par une autre de ces intégrations. Si plusieurs valeurs différentes existent, elles sont proposées dans une liste ; sinon, ce sont les services `notify.mobile_app_*` disponibles ;
- la valeur est **copiée** dans la configuration de Partition Map : elle reste valable si l'autre intégration est supprimée ;
- elle se modifie ensuite par **Paramètres → Appareils et services → Partition Map → Configurer** ;
- rien n'est jamais écrit dans une autre intégration.

Le module `admin_phone.py` (version 1.3.0) est copié tel quel depuis le dépôt de référence `ha-sdr` ; il ne se modifie jamais dans Partition Map.

Partition Map est **en lecture seule** : aucune action sur les disques.

## Prérequis

- Home Assistant OS ou Supervised (les données viennent du Supervisor)
- Home Assistant 2026.12 ou plus récent (sur une version plus ancienne, le Marketplace propose de lui-même la dernière version compatible de Partition Map)

<!-- ha-marketplace:exclude-start -->
## Installation

[![Ouvrir dans le Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=systemedomotiqueresilient&repository=ha-partition-map&category=integration)

### Marketplace

1. Paramètres → Marketplace → recherche **Partition Map**.
2. Installe **Partition Map** : la page d'ajout de l'intégration s'ouvre ensuite.

### Manuelle

Copie `custom_components/partition_map` dans `/config/custom_components/`, redémarre, puis ajoute l'intégration.
<!-- ha-marketplace:exclude-end -->

Le panneau **Partition Map** apparaît dans la barre latérale (administrateurs uniquement).

### Hub SDR

Partition Map fait partie des intégrations SDR (Système Domotique Résilient). Seule, elle garde son entrée « Partition Map » dans le menu. Si une autre intégration SDR est installée, une réparation propose de les regrouper sous une seule entrée « Hub SDR » : chaque intégration y garde sa page, avec une vue d'ensemble de leur état. Rien ne change sans votre accord, et l'adresse `/partition-map` reste valable.

## Désinstallation

1. Paramètres → Appareils et services → Partition Map → ⋮ → **Supprimer**. Les capteurs, la réparation explicative et l'état mémorisé des alertes sont retirés.
2. Paramètres → Marketplace → Partition Map → ⋮ → **Désinstaller** (le Marketplace propose aussi « Supprimer et désinstaller » en une étape), puis redémarre Home Assistant si une réparation le demande.

## Fonctionnement

L'intégration lit le Supervisor, en lecture seule : l'occupation toutes les 5 minutes, la table des partitions toutes les 30 minutes ou à la demande avec le bouton « Actualiser ».

Par la bibliothèque officielle `aiohasupervisor` (client public de l'intégration `hassio`) :

- `/host/disks/default/usage` : occupation de la partition de données active.
- `/mounts` : liste des stockages réseau.
- `/host/info` : nom d'hôte affiché dans les alertes.
- `/backups` : liste des sauvegardes et taille par emplacement.
- `/resolution/info` : problèmes signalés par le Supervisor, dont « free_space ».

Par le client « passthrough » de l'intégration `hassio` (voir l'encadré) :

- `/hardware/info` : disques (UDisks2) et périphériques bloc (udev). Les attributs udev donnent pour chaque partition son nom GPT, sa position, sa taille et son type de système de fichiers, y compris les partitions sans système de fichiers comme `hassos-bootstate`. Les points de montage viennent d'UDisks2. Les deux sources sont reliées par le numéro de série du disque.
- `/host/disks/<montage>/usage` : occupation de chaque stockage réseau.

> **Exception, limitée à ces deux lectures.** `aiohasupervisor` ne sait pas encore lire `/hardware/info` (la table des partitions, sans laquelle Partition Map n'a pas de raison d'être) ni l'occupation d'un montage. Ces deux lectures passent donc par le client « passthrough » de l'intégration `hassio`, une API interne de Home Assistant, en GET seulement. Elle peut changer d'une version de Home Assistant à l'autre ; un test vérifie qu'aucune autre lecture ne l'utilise. L'exception sera retirée dès qu'`aiohasupervisor` proposera ces lectures (une demande est prévue auprès de ses mainteneurs).

## Développement

```bash
pip install -r requirements_test.txt
pytest --cov
ruff check custom_components/ tests/
```

Voir aussi [CHANGELOG.md](CHANGELOG.md), [ROADMAP.md](ROADMAP.md) et [CLAUDE.md](CLAUDE.md).

## Tester l'analyse hors Home Assistant

```bash
# Sur l'hôte HAOS (console Proxmox → login) :
ha hardware info --raw-json > /mnt/data/supervisor/share/hw.json

# Sur ton poste :
python3 tools/check_layout.py hw.json
```

`layout.py` ne dépend pas de Home Assistant : il se teste avec n'importe quel export `ha hardware info --raw-json`.

## Licence

MIT
