# Plateforme — Amazon RDS / Aurora

## Positionnement

RDS fournit des bases relationnelles gérées (PostgreSQL, MySQL, MariaDB, SQL Server, Oracle, Db2). **Aurora** est le moteur relationnel natif AWS, compatible MySQL et PostgreSQL, avec stockage distribué sur trois zones de disponibilité, réplicas de lecture rapides, version Serverless v2 et bases globales.

**Cas d'usage typiques** :
- Base transactionnelle (OLTP) d'application, ACID.
- Source des patrons Outbox/Inbox (même transaction métier + événement).
- Source CDC vers un lac ou un entrepôt.

## Modèle de coût natif

- **Instances** à l'heure (à la demande ou réservées) ou **Aurora Serverless v2** (ACU à la seconde).
- Stockage au Go-mois (Aurora : selon la configuration, avec ou sans facturation des E/S), sauvegardes au-delà de l'espace inclus, transfert inter-régions.
- Licences incluses ou à apporter pour SQL Server et Oracle.

**Prix** : consulter la grille AWS à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : instances réservées, Serverless v2 pour les charges variables, réplicas de lecture plutôt que sur-dimensionnement de l'instance primaire, arrêt des environnements de test.

## Intégration multiplateformes

- **DMS** et **Debezium** : CDC vers S3, Kinesis, Kafka, Redshift (voir `debezium.md`).
- **Zero-ETL Aurora → Redshift** : réplication analytique sans pipeline (vérifier les versions).
- **Glue, Athena** : export de snapshots vers S3.
- **Lambda** : appel depuis la base.

## Pièges

- **Le CDC alourdit la source** : réplication logique ou binlog, rétention des journaux (risque de saturation du disque si un consommateur est à l'arrêt).
- **Pas d'analytique lourd sur le primaire** : utiliser un réplica ou un entrepôt.
- **Compatibilité Aurora** : certaines fonctions de PostgreSQL ou MySQL diffèrent ; tester les extensions.
- **Bascule multi-régions** : bases globales avec réplication asynchrone, perte de données possible (RPO non nul).

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : Outbox/Inbox, CDC (source), CQRS (côté écriture), Event sourcing (journal en table append-only).
- Voir aussi : `aws-redshift.md`, `debezium.md`, `references/bases-de-donnees.md`.
