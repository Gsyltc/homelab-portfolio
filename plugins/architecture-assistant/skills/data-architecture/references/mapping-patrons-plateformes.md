# Référence — Mapping patrons d'architecture × plateformes

Objectif : pour chaque patron de `patrons/`, savoir **comment l'implémenter sur chacune des six plateformes** de `plateformes/`, avec complexité, effort et coût. Une seule lecture remplace le croisement manuel des fiches.

Les fiches `patrons/<nom>.md` décrivent aussi Azure et AWS (services natifs de cloud). Ici, la grille est par **plateforme data** ; pour Azure/AWS, voir la section « Implémentation par plateforme » de chaque patron.

## Échelles

| Mesure | Échelle | Lecture |
|--------|---------|---------|
| **Adéquation** | Native / Partielle / Contournée / Non applicable | Native : fonction de la plateforme dédiée au besoin. Partielle : faisable avec des limites connues. Contournée : montage avec un composant externe. Non applicable : la plateforme n'a pas ce rôle. |
| **Complexité** | 1 (faible) à 5 (élevée) | Nombre de composants à assembler, expertise requise, risque d'exploitation. |
| **Effort** | jours-personne (j-p), fourchette | Premier cas d'usage en production (conception, mise en place, tests, exploitation initiale), équipe qui connaît déjà la plateforme. Hors formation, hors migration de données existantes. |
| **Coût** | $ à $$$$ (relatif) | Surcoût récurrent d'exploitation et de licence attribuable au patron, à volumétrie moyenne. $ : marginal. $$ : visible sur la facture. $$$ : poste notable. $$$$ : poste dominant (licences, capacité dédiée). |

**Statut des chiffres** : fourchettes d'effort et niveaux de coût **indicatifs**, issus d'un jugement d'architecte et non d'une mesure ou d'une grille tarifaire. Ils servent à comparer les options entre elles. Avant décision, les valider avec l'équipe projet, puis chiffrer le coût récurrent avec `scripts/cout_plateformes.py` (modèles de prix datés, à vérifier à la date d'usage). Les fonctions citées évoluent vite (Fabric, Snowflake, Databricks) : vérifier leur disponibilité par région et par édition.

## Vue d'ensemble

Chaque cellule : adéquation · complexité (1-5) · coût ($-$$$$).

| Patron | Fabric | Snowflake | Databricks | SAP | Denodo | Guardium |
|--------|--------|-----------|------------|-----|--------|----------|
| **Outbox/Inbox** | Contournée · 3 · $$ | Partielle · 3 · $$ | Partielle · 3 · $$ | Native (écosystème SAP) · 4 · $$$ | Non applicable | Non applicable (contrôle) |
| **CDC** | Native · 2 · $$ | Native · 2 · $$ | Native · 2 · $$ | Native (SLT/ODP) · 3 · $$$ | Non applicable (alternative : virtualisation) | Complément (audit) · 2 · $$$ |
| **Event sourcing** | Partielle · 3 · $$ | Partielle · 3 · $$ | Partielle · 3 · $$ | Contournée · 5 · $$$$ | Non applicable | Non applicable (contrôle) |
| **CQRS** | Partielle · 3 · $$ | Partielle · 3 · $$ | Partielle · 3 · $$ | Partielle · 3 · $$$ | Native côté lecture · 2 · $$ | Non applicable (contrôle) |
| **Medallion** | Native · 2 · $$ | Native · 2 · $$ | Native · 1 · $$ | Partielle (couches Datasphere/BW) · 3 · $$$ | Partielle (couches virtuelles) · 2 · $$ | Complément (classification) · 2 · $$$ |
| **Lambda/Kappa** | Native (Eventstream/Eventhouse) · 3 · $$$ | Partielle · 3 · $$$ | Native · 3 · $$$ | Contournée · 5 · $$$$ | Partielle (serving virtuel) · 3 · $$ | Non applicable |

Lecture rapide : les trois plateformes lakehouse/warehouse (Fabric, Snowflake, Databricks) couvrent bien CDC et Medallion. Les patrons transactionnels (Outbox/Inbox, Event sourcing, CQRS) s'appuient sur une base applicative ou un bus de messages **extérieurs** à la plateforme analytique : celle-ci en est la cible ou le consommateur. Denodo et Guardium ne portent pas ces patrons ; ils les complètent (lecture fédérée, contrôle).

## Détail par patron

### Outbox / Inbox

Le patron vit d'abord dans la base transactionnelle de l'application (écriture métier + événement dans une même transaction). La plateforme data sert de relais, de cible idempotente (Inbox) ou de consommateur.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Outbox dans Azure SQL / Fabric SQL database ; relais par Eventstream ou pipeline Data Factory ; Inbox : table Delta du Lakehouse alimentée par `MERGE` sur l'identifiant du message. | 3 | 10-20 | $$ (capacité Fabric) |
| Snowflake | Inbox : ingestion (Snowpipe Streaming ou connecteur Kafka) puis `MERGE` idempotent par Streams + Tasks. Outbox : Stream sur table + Task qui notifie un système externe ; Snowflake n'est pas une base transactionnelle, l'Outbox reste côté application. | 3 | 10-20 | $$ (crédits de calcul des Tasks) |
| Databricks | Inbox : `MERGE` Delta sur `message_id` dans un job Structured Streaming. Outbox : Change Data Feed sur table Delta, publication vers Kafka/Event Hubs dans `foreachBatch`. | 3 | 10-20 | $$ (clusters/jobs) |
| SAP | Outbox : événements métier S/4HANA vers SAP Event Mesh / Advanced Event Mesh, ou IDocs et files qRFC. Inbox : files d'entrée avec contrôle de doublon (numéro d'IDoc, clé de message). | 4 | 20-40 | $$$ (licences et connectivité) |
| Denodo | Non applicable : couche de lecture sans messagerie ni garantie transactionnelle. Peut exposer en lecture les tables Outbox/Inbox pour le suivi. | - | - | - |
| Guardium | Non applicable comme implémentation. Surveille l'accès aux tables Outbox/Inbox contenant des données sensibles. | - | 3-5 (politique d'audit) | $$$ |

### CDC (Change Data Capture)

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Mirroring (réplication quasi temps réel vers OneLake, pour les sources prises en charge) ; sinon Eventstream avec connecteurs CDC, ou Copy job incrémental. | 2 | 5-10 | $$ |
| Snowflake | Interne : Streams + Tasks (ou Dynamic Tables). Depuis une source externe : connecteurs de base de données ou Debezium/Kafka vers Snowpipe Streaming, ou outil tiers (Fivetran, Airbyte). | 2 | 5-15 | $$ (plus le coût de l'outil d'ingestion) |
| Databricks | Delta Change Data Feed en interne ; depuis l'extérieur : connecteurs gérés (Lakeflow Connect) ou Auto Loader sur fichiers CDC ; application des changements par `APPLY CHANGES` / `AUTO CDC` dans les pipelines déclaratifs. | 2 | 5-15 | $$ |
| SAP | SLT (SAP Landscape Transformation) ou extraction delta ODP ; réplication en temps réel via les replication flows de Datasphere. | 3 | 15-30 | $$$ |
| Denodo | Pas de capture de changements. Alternative : virtualiser la source pour éviter la copie, avec cache à rafraîchissement incrémental si la latence de la source l'exige. | - | 3-8 (vues + cache) | $$ |
| Guardium | Ne réplique pas. Complète le CDC en journalisant qui modifie les données sensibles (audit d'activité). | 2 | 5-10 | $$$ |

### Event sourcing

L'état est dérivé d'un journal d'événements immuable. Le journal de référence doit être un composant durable (Event Hubs, Kafka, EventStoreDB). Les fonctions de rétention des plateformes (Time Travel Snowflake, Time Travel Delta) ne remplacent pas ce journal : leur durée est bornée et nettoyée (`VACUUM`, fin de période).

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Journal : Event Hubs/Kafka hors Fabric ; Eventstream pour l'ingestion ; Eventhouse (KQL) ou Lakehouse Delta append-only pour stocker et rejouer ; projections par notebooks ou Real-Time Intelligence. | 3 | 15-30 | $$ |
| Snowflake | Table d'événements append-only, Streams pour la propagation, Dynamic Tables ou Tasks pour reconstruire les projections. Adapté au stockage analytique des événements, pas comme event store transactionnel. | 3 | 15-30 | $$ |
| Databricks | Table Delta append-only, Structured Streaming pour rejouer et projeter, jobs Workflows pour le replay. | 3 | 15-30 | $$ |
| SAP | Pas de support natif. Approches : documents de modification, tables temporelles HANA, événements via Event Mesh ; reconstruction d'état à développer. | 5 | 40-80 | $$$$ |
| Denodo | Non applicable. Peut servir des vues de projection en lecture sur des événements déjà stockés. | - | - | - |
| Guardium | Non applicable. Apporte l'audit d'intégrité du journal si sa conformité l'exige. | - | - | - |

### CQRS

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Écriture : base transactionnelle (Azure SQL, Fabric SQL database). Lecture : Lakehouse/Warehouse + modèle sémantique Power BI ; propagation par Mirroring ou pipelines. | 3 | 10-25 | $$ |
| Snowflake | Écriture dans la base applicative (ou tables hybrides, selon disponibilité) ; lecture : tables dénormalisées, vues matérialisées, Dynamic Tables alimentées par Streams. | 3 | 10-25 | $$ |
| Databricks | Écriture : table Delta ; lecture : vues matérialisées / tables gold servies par SQL Warehouse ; propagation par Structured Streaming. | 3 | 10-25 | $$ |
| SAP | Séparation naturelle S/4HANA (écriture) et Datasphere/BW (lecture), vues CDS pour les modèles de lecture. Plus lourd hors scénario SAP. | 3 | 15-35 | $$$ |
| Denodo | Natif côté lecture : vues dérivées et cache jouent le rôle de modèle de lecture sur plusieurs sources. L'écriture reste dans les systèmes sources. | 2 | 5-15 | $$ |
| Guardium | Non applicable. Appliquer des politiques d'accès distinctes aux modèles d'écriture et de lecture. | - | - | - |

### Medallion (bronze / silver / gold)

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Un Lakehouse (ou Warehouse) par couche dans OneLake, shortcuts, pipelines Data Factory, Dataflows Gen2 ou notebooks, Direct Lake pour le gold. | 2 | 10-20 | $$ (stockage ×3 + capacité) |
| Snowflake | Bases ou schémas bronze/silver/gold, Dynamic Tables ou Streams + Tasks, dbt pour les transformations, vues matérialisées pour le gold. | 2 | 10-20 | $$ |
| Databricks | Natif : catalogues/schémas Unity Catalog par couche, tables Delta, pipelines déclaratifs Lakeflow, Auto Loader en bronze. | 1 | 5-15 | $$ |
| SAP | Équivalent conceptuel : couches d'ingestion, d'harmonisation et de reporting dans Datasphere ou BW/4HANA. La notion de couches est connue, mais le vocabulaire et les outils diffèrent. | 3 | 20-40 | $$$ |
| Denodo | Couches virtuelles (vues de base, vues d'harmonisation, vues métier) sans copie. Pas de bronze immuable sauf à le matérialiser dans le cache ou une plateforme de stockage. | 2 | 10-20 | $$ |
| Guardium | Complément : classification et politiques par couche (bronze plus exposé, gold souvent agrégé). | 2 | 5-10 | $$$ |

### Lambda / Kappa

Kappa (un seul chemin streaming) est à préférer si la plateforme gère batch et streaming avec le même moteur ; Lambda se justifie si le batch doit corriger le streaming.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Lambda : Lakehouse (batch) + Eventhouse via Eventstream (speed), serving par Warehouse ou Power BI. Kappa : Eventstream vers Eventhouse. | 3 | 20-40 | $$$ (capacité continue) |
| Snowflake | Kappa : Snowpipe Streaming + Dynamic Tables avec latence cible. Lambda : Tasks batch + chemin streaming séparé, serving par vues matérialisées. | 3 | 15-35 | $$$ (warehouses et ingestion continus) |
| Databricks | Kappa : Structured Streaming sur Delta (même code batch/stream). Lambda : jobs batch + streaming, serving Delta. | 3 | 15-35 | $$$ (clusters continus) |
| SAP | Pas de support de bout en bout. Streaming via Event Mesh et replication flows Datasphere, batch via BW ; montage à construire. | 5 | 50-100 | $$$$ |
| Denodo | Couche de serving virtuelle qui fédère un chemin batch et un chemin temps réel ; ne calcule pas le streaming. | 3 | 10-20 | $$ |
| Guardium | Non applicable. | - | - | - |

## Comment utiliser ce mapping

1. Identifier le patron à partir du besoin (fiche `patrons/<nom>.md`, « Quand utiliser »).
2. Lire la ligne de la plateforme déjà en place ou en short-list (`references/choix-plateforme.md`).
3. Si l'adéquation est « Contournée » ou « Non applicable », chercher un autre patron, un composant externe, ou une autre plateforme.
4. Chiffrer le récurrent avec `scripts/cout_plateformes.py` et consigner la décision via `references/aide-a-la-decision.md`.
5. Plusieurs plateformes : additionner les efforts de chaque patron par plateforme, puis ajouter le coût de l'intégration entre elles (matrice d'intégrations de `references/choix-plateforme.md`).

## Limites

- Les fourchettes d'effort et de coût sont indicatives (voir « Statut des chiffres »).
- Le coût ne comprend pas les licences d'outils tiers (Fivetran, Airbyte, Kafka géré, EventStoreDB) ni la formation.
- Les services Azure et AWS ne sont pas repris ici ; ils figurent dans chaque fiche de patron.
