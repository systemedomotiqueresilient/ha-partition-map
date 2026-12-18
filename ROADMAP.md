# Roadmap

## Fait
- 0.1.0 : vue façon GParted, partitions orphelines, espace non alloué, diagnostics.
- 0.2.0 : téléphone admin (convention commune), alertes d'espace avec seuils et hystérésis, stockages réseau.
- 0.3.0 : bouton d'unités Go / Gio dans le panneau.
- 0.4.0 : admin_phone 1.1.0 (service ou entité notify), virgule décimale en français, rechargement automatique du panneau après une mise à jour.
- 0.4.1 : admin_phone 1.2.0 (Outdoor Brief ajouté aux intégrations sœurs).
- 0.5.0 : niveau de détail du tableau (Simple / Détaillé).
- 0.6.0 : admin_phone 1.3.0, manifest et hacs.json au modèle commun, zip de release, tolérance à une indisponibilité passagère du Supervisor.
- 0.7.0 : première brique du Hub SDR (socle hub_sdr 0.1.3).
- 0.7.1 : socle hub_sdr 0.1.4 (cohabitation avec une copie plus ancienne du socle).
- 0.7.2 : alignement sur les règles de publication de HA (plancher 2026.3, plus de strings.json, README Marketplace et HACS).
- 0.7.3 : lectures du Supervisor par la bibliothèque officielle aiohasupervisor ; exception limitée à /hardware/info et à l'occupation des montages.
- 0.7.4 : correctif de chargement (import de HassioAPIError).
- 0.7.5 : socle hub_sdr 0.3.2, plus aucun rechargement automatique de la page.

## Prochaines étapes
- [ ] Hub SDR : tester la 0.7.0 sur l'instance de test (RPi 4), puis en production ; renseigner la fiche Substack de Partition Map (`substack_url`) quand elle existera.
- [ ] Tester en conditions réelles sur HAOS Proxmox LENOVO (2 disques, BackUP_HAOS en NFS).
- [ ] Réparation (Repairs) quand une partition orpheline est détectée, avec la marche à suivre pour récupérer l'espace (sans action automatique).
- [ ] Ajouter automatiquement les capteurs des montages réseau créés après l'installation (aujourd'hui : rechargement nécessaire).
- [ ] Notification de retour à la normale (optionnelle) et effacement de la notification sur le téléphone (`clear_notification` + tag).
- [ ] Panneau : utiliser les seuils configurés pour colorer les barres (aujourd'hui 85/95 fixes côté interface).
- [x] Icône (brand/) et workflows hassfest, HACS et tests prêts.
- [x] Publication GitHub (dépôt public `systemedomotiqueresilient/ha-partition-map`) et installation par HACS en dépôt personnalisé.
- [ ] Soumission au catalogue (hacs/default), avec la 0.7.3.
- [ ] Proposer à home-assistant-libs/python-supervisor-client la lecture de /hardware/info et de l'occupation d'un montage, puis retirer l'exception passthrough.

## Idées (après l'entrée au catalogue)
- Alerte d'espace avant des mises à jour : estimer la place des mises à jour en attente (apprise à partir des mesures d'occupation, taille des zips GitHub des intégrations si Mathieu accepte cette connexion), cumuler, envisager les scénarios partiels, compter la sauvegarde d'avant mise à jour, et comparer au seuil de 2 Gio libres sous lequel le Supervisor bloque mises à jour et sauvegardes.
- Lire la liste des sauvegardes (taille, emplacement) et les problèmes signalés par le Supervisor (free_space).
- Réparation explicative, réservée à l'administrateur, sur ce que ferait « ha supervisor repair » (purge Docker, réinstallation d'images), avec avertissement. Son exécution, éventuellement plus tard, dans une brique séparée, désactivée par défaut.
- [x] Module de référence publié dans ha-sdr (1.0.0, puis 1.1.0 par Entity Inventory) ; Partition Map en 1.1.0 depuis la 0.4.0.

## Hors périmètre
- Toute action sur les disques (formatage, suppression, redimensionnement) : Partition Map reste en lecture seule.
- Toute connexion à un service tiers.
