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
- 0.7.5 : socle hub_sdr 0.3.2, plus aucun rechargement automatique de la page, panneau sans innerHTML, HA 2026.12 minimum.
- Entrée au catalogue du Marketplace le 18 décembre 2026 (PR hacs/default #16299).
- 0.8.0 : liste des sauvegardes et capteur de leur place sur la data, blocage « free_space » du Supervisor, réparation explicative « ha supervisor repair ».

## Prochaines étapes
- [ ] Tester en conditions réelles sur HAOS Proxmox LENOVO (2 disques, BackUP_HAOS en NFS).
- [ ] Réparation (Repairs) quand une partition orpheline est détectée, avec la marche à suivre pour récupérer l'espace (sans action automatique).
- [ ] Ajouter automatiquement les capteurs des montages réseau créés après l'installation (aujourd'hui : rechargement nécessaire).
- [ ] Notification de retour à la normale (optionnelle) et effacement de la notification sur le téléphone (`clear_notification` + tag).
- [ ] Panneau : utiliser les seuils configurés pour colorer les barres (aujourd'hui 85/95 fixes côté interface).
- [x] Icône (brand/) et workflows hassfest, HACS et tests prêts.
- [x] Publication GitHub (dépôt public `systemedomotiqueresilient/ha-partition-map`) et installation par HACS en dépôt personnalisé.
- [x] Soumission au catalogue (hacs/default) : fusionnée le 18 décembre 2026.
- [ ] 0.9.0 : alerte d'espace avant les mises à jour (voir ci-dessous).
- [ ] Proposer à home-assistant-libs/python-supervisor-client la lecture de /hardware/info et de l'occupation d'un montage, puis retirer l'exception passthrough.

## 0.9.0 : alerte d'espace avant les mises à jour (décisions de Mathieu du 18 décembre 2026)
- Mises à jour en attente lues dans les entités update (cœur, Supervisor, OS, applications, intégrations et cartes du Marketplace).
- Place nécessaire **apprise** : Partition Map mesure ce que chaque mise à jour a réellement pris sur la data ; tant qu'il n'y a pas d'historique, une marge par défaut, affichée comme une estimation.
- Intégrations et cartes : petite marge fixe, **sans connexion à GitHub** (aucun service tiers).
- Sauvegarde d'avant mise à jour : c'est un choix fait à chaque mise à jour dans la fenêtre de HA, pas un réglage lisible ; l'estimation est donc donnée avec et sans sauvegarde (taille de la dernière sauvegarde du même type).
- Scénarios : toutes les mises à jour, ou seulement celles qui passent ; comparaison au seuil de 2 Gio libres sous lequel le Supervisor bloque.

## Idées
- Exécution de « ha supervisor repair » : peut-être plus tard, dans une brique séparée, désactivée par défaut, avec écrans d'avertissement (décision de Mathieu du 6 décembre 2026 : explication seulement pour l'instant).
- [x] Module de référence publié dans ha-sdr (1.0.0, puis 1.1.0 par Entity Inventory) ; Partition Map en 1.1.0 depuis la 0.4.0.

## Hors périmètre
- Toute action sur les disques (formatage, suppression, redimensionnement) : Partition Map reste en lecture seule.
- Toute connexion à un service tiers.
