# Référence — Mapping patrons d'architecture × plateformes

Objectif : pour chaque patron de `patrons/`, savoir **comment l'implémenter sur chacune des six plateformes principales** de `plateformes/`, ainsi que sur les plateformes Azure, AWS, d'intégration, de gouvernance et de bases spécialisées dont le rôle est pertinent pour le patron, avec complexité, effort et coût. Une seule lecture remplace le croisement manuel des fiches.

Les fiches `patrons/<nom>.md` décrivent aussi Azure et AWS (services natifs de cloud). Ici, la grille est par **plateforme data** ; pour Azure/AWS, voir « Prérequis > Infrastructure » de chaque fiche de patron.

## Échelles

| Mesure | Échelle | Lecture |
|--------|---------|---------|
| **Adéquation** | Native / Partielle / Contournée / Complément | Native : fonction de la plateforme dédiée au besoin. Partielle : faisable avec des limites connues. Contournée : montage avec un composant externe. Complément : la plateforme ne porte pas le patron mais l'accompagne (audit, classification, catalogue). Une plateforme à qui le patron ne convient pas n'a pas de ligne. |
| **Complexité** | 1 (faible) à 5 (élevée) | Nombre de composants à assembler, expertise requise, risque d'exploitation. |
| **Effort** | jours-personne (j-p), fourchette | Premier cas d'usage en production (conception, mise en place, tests, exploitation initiale), équipe qui connaît déjà la plateforme. Hors formation, hors migration de données existantes. |
| **Coût** | $ à $$$$ (relatif) | Surcoût récurrent d'exploitation et de licence attribuable au patron, à volumétrie moyenne. $ : marginal. $$ : visible sur la facture. $$$ : poste notable. $$$$ : poste dominant (licences, capacité dédiée). |

**Statut des chiffres** : fourchettes d'effort et niveaux de coût **indicatifs**, issus d'un jugement d'architecte et non d'une mesure ou d'une grille tarifaire. Ils servent à comparer les options entre elles. Avant décision, les valider avec l'équipe projet, puis chiffrer le coût récurrent avec `scripts/cout_plateformes.py` (modèles de prix datés, à vérifier à la date d'usage). Les fonctions citées évoluent vite (Fabric, Snowflake, Databricks) : vérifier leur disponibilité par région et par édition.

## Vue d'ensemble

Chaque cellule : adéquation · complexité (1-5) · coût ($-$$$$). « - » : la plateforme ne convient pas à ce patron (aucune ligne dans le détail).

| Plateforme | **Outbox/Inbox** | **CDC** | **Event sourcing** | **CQRS** | **Medallion** | **Lambda/Kappa** | **ETL / ELT** | **Data virtualization** | **Reverse ETL** | **Data sharing** | **Data mesh** | **Data Vault et modélisation dimensionnelle** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fabric | Contournée · 3 · $$ | Native · 2 · $$ | Partielle · 3 · $$ | Partielle · 3 · $$ | Native · 2 · $$ | Native (Eventstream/Eventhouse) · 3 · $$$ | Native · 2 · $$ | Partielle · 2 · $$ | Partielle · 3 · $$ | Partielle · 2 · $ | Partielle · 3 · $$$ | Native · 2 · $$ |
| Snowflake | Partielle · 3 · $$ | Native · 2 · $$ | Partielle · 3 · $$ | Partielle · 3 · $$ | Native · 2 · $$ | Partielle · 3 · $$$ | Native · 2 · $$ | Partielle · 2 · $$ | Partielle · 2 · $$ | Native · 2 · $$ | Partielle · 3 · $$$ | Native · 2 · $$ |
| Databricks | Partielle · 3 · $$ | Native · 2 · $$ | Partielle · 3 · $$ | Partielle · 3 · $$ | Native · 1 · $$ | Native · 3 · $$$ | Native · 2 · $$ | Partielle · 2 · $$ | Partielle · 3 · $$ | Native · 2 · $ | Partielle · 3 · $$$ | Native · 2 · $$ |
| SAP | Native (écosystème SAP) · 4 · $$$ | Native (SLT/ODP) · 3 · $$$ | Contournée · 5 · $$$$ | Partielle · 3 · $$$ | Partielle (couches Datasphere/BW) · 3 · $$$ | Contournée · 5 · $$$$ | Partielle · 3 · $$$ | Partielle · 3 · $$$ | - | - | - | Partielle · 3 · $$$ |
| Denodo | - | - | - | Native côté lecture · 2 · $$ | Partielle (couches virtuelles) · 2 · $$ | Partielle (serving virtuel) · 3 · $$ | - | Native · 2 · $$$ | - | - | Partielle · 3 · $$$ | - |
| Guardium | - | Complément (audit) · 2 · $$$ | - | - | Complément (classification) · 2 · $$$ | - | - | - | - | - | - | - |
| Azure Data Lake Storage Gen2 | - | Partielle · 2 · $ | Partielle · 2 · $ | - | Native · 1 · $ | - | - | - | - | - | - | - |
| Azure Synapse | - | Partielle · 2 · $$ | - | Partielle · 3 · $$ | Native · 2 · $$ | Partielle · 3 · $$$ | Native · 2 · $$ | Partielle · 2 · $$ | - | - | - | Native · 2 · $$ |
| Power BI | - | - | - | Partielle · 2 · $$ | Partielle · 2 · $$ | - | Partielle · 2 · $$ | Partielle · 2 · $$ | - | - | - | Native · 2 · $$ |
| Azure Cosmos DB | Native · 3 · $$ | Native · 2 · $$ | Partielle · 3 · $$ | Native · 3 · $$ | - | - | - | - | - | - | - | - |
| AWS Glue | - | Native · 3 · $$ | - | Partielle · 3 · $$ | Native · 2 · $$ | Partielle · 3 · $$ | Native · 2 · $$ | - | Partielle · 3 · $$ | - | - | - |
| Amazon Athena | - | Partielle · 2 · $ | - | Partielle · 2 · $ | Partielle · 2 · $ | Partielle · 2 · $ | Partielle · 2 · $ | Partielle · 2 · $ | - | - | - | - |
| Amazon Redshift | - | Native · 2 · $$ | - | Partielle · 3 · $$ | Partielle · 2 · $$ | Partielle · 3 · $$$ | Native · 2 · $$ | Partielle · 2 · $$ | Partielle · 3 · $$ | Native · 2 · $$ | - | Native · 2 · $$ |
| Amazon OpenSearch | - | Native · 2 · $$ | - | Native · 3 · $$ | - | Partielle · 3 · $$ | - | - | - | - | - | - |
| Amazon DynamoDB | Native · 3 · $$ | Native · 2 · $$ | Partielle · 3 · $$ | Native · 3 · $$ | - | - | - | - | - | - | - | - |
| Amazon RDS / Aurora | Native · 3 · $ | Native · 2 · $ | Contournée · 3 · $$ | Native · 3 · $$ | - | - | - | - | - | - | - | - |
| Talend | - | Partielle · 3 · $$$ | - | - | Partielle · 3 · $$$ | - | Native · 2 · $$$ | - | Native · 2 · $$$ | - | - | - |
| Debezium | Native · 3 · $$ | Native · 2 · $$ | - | Native · 2 · $$ | - | - | - | - | - | - | - | - |
| Microsoft Purview | - | - | - | - | Complément · 2 · $$ | - | - | - | - | - | Complément · 3 · $$$ | - |
| Apache Spark | Partielle · 3 · $$ | Native · 3 · $$ | Partielle · 3 · $$ | Partielle · 3 · $$ | Native · 2 · $$ | Native · 3 · $$$ | Native · 2 · $$ | - | Partielle · 3 · $$ | - | - | - |
| Neo4j / bases graphe | - | Partielle · 3 · $$ | Partielle · 3 · $$ | Native · 3 · $$ | - | - | - | - | - | - | - | - |
| Elasticsearch | - | Native · 2 · $$ | - | Native · 3 · $$ | - | Partielle · 3 · $$ | - | - | - | - | - | - |

Une plateforme sans ligne dans le détail d'un patron ne convient pas à ce patron. Lecture rapide : les trois plateformes lakehouse/warehouse (Fabric, Snowflake, Databricks) couvrent bien CDC et Medallion. Les patrons transactionnels (Outbox/Inbox, Event sourcing, CQRS) s'appuient sur une base applicative ou un bus de messages **extérieurs** à la plateforme analytique : celle-ci en est la cible ou le consommateur. Denodo et Guardium ne portent pas ces patrons ; ils les complètent (lecture fédérée, contrôle).

## Détail par patron

### Outbox / Inbox

Le patron vit d'abord dans la base transactionnelle de l'application (écriture métier + événement dans une même transaction). La plateforme data sert de relais, de cible idempotente (Inbox) ou de consommateur.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Outbox dans Azure SQL / Fabric SQL database ; relais par Eventstream ou pipeline Data Factory ; Inbox : table Delta du Lakehouse alimentée par `MERGE` sur l'identifiant du message. | 3 | 10-20 | $$ (capacité Fabric) |
| Snowflake | Inbox : ingestion (Snowpipe Streaming ou connecteur Kafka) puis `MERGE` idempotent par Streams + Tasks. Outbox : Stream sur table + Task qui notifie un système externe ; Snowflake n'est pas une base transactionnelle, l'Outbox reste côté application. | 3 | 10-20 | $$ (crédits de calcul des Tasks) |
| Databricks | Inbox : `MERGE` Delta sur `message_id` dans un job Structured Streaming. Outbox : Change Data Feed sur table Delta, publication vers Kafka/Event Hubs dans `foreachBatch`. | 3 | 10-20 | $$ (clusters/jobs) |
| SAP | Outbox : événements métier S/4HANA vers SAP Event Mesh / Advanced Event Mesh, ou IDocs et files qRFC. Inbox : files d'entrée avec contrôle de doublon (numéro d'IDoc, clé de message). | 4 | 20-40 | $$$ (licences et connectivité) |
| RDS / Aurora | Table outbox et table inbox écrites dans la même transaction que l'écriture métier ; publication par Debezium ou DMS, Inbox par clé d'idempotence. | 3 | 8-15 | $ |
| DynamoDB | Écritures conditionnelles et transactions pour l'outbox ; Streams pour publier ; Inbox par clé d'idempotence. | 3 | 10-20 | $$ |
| Cosmos DB | Document outbox écrit dans la même partition que l'entité ; change feed pour publier ; transactions limitées à une partition. | 3 | 10-20 | $$ |
| Debezium | Routeur d'outbox : lit la table outbox et publie vers Kafka ; Kafka Connect et supervision à exploiter. | 3 | 8-15 | $$ |
| Spark | Inbox : `MERGE` idempotent sur l'identifiant du message dans un job Structured Streaming. | 3 | 10-20 | $$ |

### CDC (Change Data Capture)

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Mirroring (réplication quasi temps réel vers OneLake, pour les sources prises en charge) ; sinon Eventstream avec connecteurs CDC, ou Copy job incrémental. | 2 | 5-10 | $$ |
| Snowflake | Interne : Streams + Tasks (ou Dynamic Tables). Depuis une source externe : connecteurs de base de données ou Debezium/Kafka vers Snowpipe Streaming, ou outil tiers (Fivetran, Airbyte). | 2 | 5-15 | $$ (plus le coût de l'outil d'ingestion) |
| Databricks | Delta Change Data Feed en interne ; depuis l'extérieur : connecteurs gérés (Lakeflow Connect) ou Auto Loader sur fichiers CDC ; application des changements par `APPLY CHANGES` / `AUTO CDC` dans les pipelines déclaratifs. | 2 | 5-15 | $$ |
| SAP | SLT (SAP Landscape Transformation) ou extraction delta ODP ; réplication en temps réel via les replication flows de Datasphere. | 3 | 15-30 | $$$ |
| Guardium | Ne réplique pas. Complète le CDC en journalisant qui modifie les données sensibles (audit d'activité). | 2 | 5-10 | $$$ |
| RDS / Aurora | Source : réplication logique ou binlog ; DMS ou Debezium en aval ; zero-ETL vers Redshift. | 2 | 3-8 | $ |
| DynamoDB | Streams (rétention 24 h) vers Lambda ou Kinesis ; export vers S3. | 2 | 5-10 | $$ |
| Cosmos DB | Change feed ; Synapse Link ou Fabric Mirroring pour l'analytique. | 2 | 5-10 | $$ |
| Debezium | Lecture du journal de transactions (PostgreSQL, MySQL, SQL Server, Oracle, MongoDB) vers Kafka ou Debezium Server ; coût de l'infrastructure Kafka. | 2 | 5-15 | $$ |
| Spark | Structured Streaming + `MERGE` sur tables Delta/Iceberg. | 3 | 10-20 | $$ |
| ADLS Gen2 | Cible de fichiers de changements (Parquet, Delta) ; pas de moteur de capture. | 2 | 3-8 | $ |
| Synapse | Cible : chargement des changements par pipelines ou Spark. | 2 | 5-10 | $$ |
| Athena | Lecture des tables Iceberg alimentées par les changements ; pas de capture. | 2 | 5-10 | $ |
| Redshift | Cible : zero-ETL depuis Aurora/RDS/DynamoDB, ou DMS. | 2 | 3-10 | $$ |
| Glue | Applique les changements sur Iceberg, Hudi ou Delta (`MERGE`) ; jobs batch ou streaming. | 3 | 10-20 | $$ |
| Talend | Composants CDC selon l'édition ; sinon extraction incrémentale. | 3 | 10-25 | $$$ |
| OpenSearch | Cible dérivée : index alimenté par Kafka Connect ou Firehose. | 2 | 5-10 | $$ |
| Elasticsearch | Cible dérivée : index alimenté par Kafka Connect ou Logstash. | 2 | 5-10 | $$ |
| Neo4j / bases graphe | Cible dérivée : graphe alimenté par Kafka Connect ; modélisation nœuds/relations à concevoir. | 3 | 10-20 | $$ |

### Event sourcing

L'état est dérivé d'un journal d'événements immuable. Le journal de référence doit être un composant durable (Event Hubs, Kafka, EventStoreDB). Les fonctions de rétention des plateformes (Time Travel Snowflake, Time Travel Delta) ne remplacent pas ce journal : leur durée est bornée et nettoyée (`VACUUM`, fin de période).

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Journal : Event Hubs/Kafka hors Fabric ; Eventstream pour l'ingestion ; Eventhouse (KQL) ou Lakehouse Delta append-only pour stocker et rejouer ; projections par notebooks ou Real-Time Intelligence. | 3 | 15-30 | $$ |
| Snowflake | Table d'événements append-only, Streams pour la propagation, Dynamic Tables ou Tasks pour reconstruire les projections. Adapté au stockage analytique des événements, pas comme event store transactionnel. | 3 | 15-30 | $$ |
| Databricks | Table Delta append-only, Structured Streaming pour rejouer et projeter, jobs Workflows pour le replay. | 3 | 15-30 | $$ |
| SAP | Pas de support natif. Approches : documents de modification, tables temporelles HANA, événements via Event Mesh ; reconstruction d'état à développer. | 5 | 40-80 | $$$$ |
| RDS / Aurora | Journal en table append-only ; convient à une échelle modeste, pas un event store dédié. | 3 | 15-30 | $$ |
| DynamoDB | Journal par clé (partition = agrégat) ; Streams pour projeter ; rétention du flux 24 h. | 3 | 15-30 | $$ |
| Cosmos DB | Journal par agrégat ; change feed pour les projections. | 3 | 15-30 | $$ |
| Spark | Rejeu des événements et reconstruction des projections. | 3 | 15-30 | $$ |
| ADLS Gen2 | Archive durable du journal (Parquet/Delta) pour le rejeu à long terme. | 2 | 3-8 | $ |
| Neo4j / bases graphe | Projection des événements en graphe (modèle de lecture). | 3 | 10-20 | $$ |

### CQRS

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Écriture : base transactionnelle (Azure SQL, Fabric SQL database). Lecture : Lakehouse/Warehouse + modèle sémantique Power BI ; propagation par Mirroring ou pipelines. | 3 | 10-25 | $$ |
| Snowflake | Écriture dans la base applicative (ou tables hybrides, selon disponibilité) ; lecture : tables dénormalisées, vues matérialisées, Dynamic Tables alimentées par Streams. | 3 | 10-25 | $$ |
| Databricks | Écriture : table Delta ; lecture : vues matérialisées / tables gold servies par SQL Warehouse ; propagation par Structured Streaming. | 3 | 10-25 | $$ |
| SAP | Séparation naturelle S/4HANA (écriture) et Datasphere/BW (lecture), vues CDS pour les modèles de lecture. Plus lourd hors scénario SAP. | 3 | 15-35 | $$$ |
| Denodo | Natif côté lecture : vues dérivées et cache jouent le rôle de modèle de lecture sur plusieurs sources. L'écriture reste dans les systèmes sources. | 2 | 5-15 | $$ |
| RDS / Aurora | Côté écriture (base applicative) ; propagation par CDC. | 3 | 10-25 | $$ |
| DynamoDB | Côté écriture ; Streams pour propager vers les modèles de lecture. | 3 | 10-25 | $$ |
| Cosmos DB | Côté écriture ; change feed pour propager. | 3 | 10-25 | $$ |
| Debezium | Propage les changements du côté écriture vers le côté lecture. | 2 | 5-10 | $$ |
| Spark | Propagation par Structured Streaming vers les modèles de lecture. | 3 | 10-20 | $$ |
| Synapse | Modèle de lecture analytique alimenté depuis le côté écriture. | 3 | 10-25 | $$ |
| Athena | Modèle de lecture SQL sur tables S3 dénormalisées. | 2 | 5-15 | $ |
| Redshift | Modèle de lecture analytique (zero-ETL, vues matérialisées). | 3 | 10-25 | $$ |
| Glue | Propagation batch ou streaming vers les modèles de lecture. | 3 | 10-20 | $$ |
| OpenSearch | Modèle de lecture de recherche plein texte, reconstruit depuis la source de vérité. | 3 | 10-20 | $$ |
| Elasticsearch | Modèle de lecture de recherche plein texte, reconstruit depuis la source de vérité. | 3 | 10-20 | $$ |
| Neo4j / bases graphe | Modèle de lecture orienté relations alimenté par CDC. | 3 | 10-20 | $$ |
| Power BI | Modèle sémantique comme modèle de lecture ; pas de propagation propre. | 2 | 5-15 | $$ |

### Medallion (bronze / silver / gold)

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Un Lakehouse (ou Warehouse) par couche dans OneLake, shortcuts, pipelines Data Factory, Dataflows Gen2 ou notebooks, Direct Lake pour le gold. | 2 | 10-20 | $$ (stockage ×3 + capacité) |
| Snowflake | Bases ou schémas bronze/silver/gold, Dynamic Tables ou Streams + Tasks, dbt pour les transformations, vues matérialisées pour le gold. | 2 | 10-20 | $$ |
| Databricks | Natif : catalogues/schémas Unity Catalog par couche, tables Delta, pipelines déclaratifs Lakeflow, Auto Loader en bronze. | 1 | 5-15 | $$ |
| SAP | Équivalent conceptuel : couches d'ingestion, d'harmonisation et de reporting dans Datasphere ou BW/4HANA. La notion de couches est connue, mais le vocabulaire et les outils diffèrent. | 3 | 20-40 | $$$ |
| Denodo | Couches virtuelles (vues de base, vues d'harmonisation, vues métier) sans copie. Pas de bronze immuable sauf à le matérialiser dans le cache ou une plateforme de stockage. | 2 | 10-20 | $$ |
| Guardium | Complément : classification et politiques par couche (bronze plus exposé, gold souvent agrégé). | 2 | 5-10 | $$$ |
| Spark | Moteur de transformation entre couches (Delta/Iceberg). | 2 | 10-20 | $$ |
| ADLS Gen2 | Stockage des couches (conteneurs ou dossiers par couche, Delta/Parquet). | 1 | 3-8 | $ |
| Synapse | Pools Spark ou SQL serverless sur les couches ; voir le cycle de vie du produit face à Fabric. | 2 | 10-20 | $$ |
| Athena | SQL sur les couches S3 ; transformations par CTAS/Iceberg. | 2 | 5-15 | $ |
| Redshift | Couche gold dans Redshift ; Spectrum pour lire bronze et silver sur S3. | 2 | 10-20 | $$ |
| Glue | Jobs de transformation bronze → silver → gold ; catalogue partagé. | 2 | 10-20 | $$ |
| Talend | Jobs de transformation entre couches ; gouvernance du code à prévoir. | 3 | 15-30 | $$$ |
| Power BI | Consomme la couche gold (Direct Lake sur Fabric). | 2 | 3-8 | $$ |
| Microsoft Purview | Classification et lignage par couche. | 2 | 5-10 | $$ |

### Lambda / Kappa

Kappa (un seul chemin streaming) est à préférer si la plateforme gère batch et streaming avec le même moteur ; Lambda se justifie si le batch doit corriger le streaming.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Lambda : Lakehouse (batch) + Eventhouse via Eventstream (speed), serving par Warehouse ou Power BI. Kappa : Eventstream vers Eventhouse. | 3 | 20-40 | $$$ (capacité continue) |
| Snowflake | Kappa : Snowpipe Streaming + Dynamic Tables avec latence cible. Lambda : Tasks batch + chemin streaming séparé, serving par vues matérialisées. | 3 | 15-35 | $$$ (warehouses et ingestion continus) |
| Databricks | Kappa : Structured Streaming sur Delta (même code batch/stream). Lambda : jobs batch + streaming, serving Delta. | 3 | 15-35 | $$$ (clusters continus) |
| SAP | Pas de support de bout en bout. Streaming via Event Mesh et replication flows Datasphere, batch via BW ; montage à construire. | 5 | 50-100 | $$$$ |
| Denodo | Couche de serving virtuelle qui fédère un chemin batch et un chemin temps réel ; ne calcule pas le streaming. | 3 | 10-20 | $$ |
| Spark | Structured Streaming ; même code batch et flux (Kappa). | 3 | 15-35 | $$$ |
| Synapse | Spark pour le flux, pool SQL pour le serving. | 3 | 20-40 | $$$ |
| Athena | Serving SQL de la couche batch ; pas de traitement de flux. | 2 | 5-10 | $ |
| Redshift | Ingestion de flux (Kinesis, MSK) ; serving analytique. | 3 | 15-30 | $$$ |
| Glue | Glue Streaming ; ETL batch pour la couche batch. | 3 | 15-30 | $$ |
| OpenSearch | Serving de recherche et de journaux sur le chemin rapide. | 3 | 10-25 | $$ |
| Elasticsearch | Serving de recherche et de journaux sur le chemin rapide. | 3 | 10-25 | $$ |

### ETL / ELT

Traitement par lots : extraire, (transformer,) charger, (transformer). Pour la faible latence, voir CDC et Lambda/Kappa.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Data Factory pipelines, Dataflows Gen2 ou notebooks ; ELT dans le Warehouse ou le Lakehouse. | 2 | 5-15 | $$ |
| Snowflake | ELT : chargement (stages, Snowpipe) puis transformations SQL, Dynamic Tables, Tasks ou dbt. | 2 | 5-15 | $$ |
| Databricks | Pipelines déclaratifs Lakeflow, jobs Spark, dbt ; ELT sur Delta. | 2 | 5-15 | $$ |
| SAP | Replication flows et flux de transformation Datasphere, SAP Data Services ; plus lourd hors scénario SAP. | 3 | 15-30 | $$$ |
| Azure Synapse | Pipelines Synapse, pools Spark ou SQL (CTAS) ; ELT dans le pool dédié. | 2 | 5-15 | $$ |
| AWS Glue | Jobs ETL Spark et catalogue ; chargement vers S3, Redshift, RDS. | 2 | 5-15 | $$ |
| Amazon Redshift | ELT en SQL dans l'entrepôt (COPY, procédures stockées, vues matérialisées). | 2 | 5-15 | $$ |
| Amazon Athena | Transformations SQL sur S3 (CTAS, INSERT INTO) ; sans orchestrateur intégré. | 2 | 3-8 | $ |
| Apache Spark | Moteur de transformation distribué ; orchestration à ajouter. | 2 | 5-15 | $$ |
| Talend | Jobs ETL/ELT à conception graphique, pushdown vers l'entrepôt, qualité de données. | 2 | 5-15 | $$$ |
| Power BI | Dataflows pour la préparation légère ; pas un moteur d'ETL général. | 2 | 3-8 | $$ |

### Data virtualization

Lecture sans copie sur les sources. À privilégier quand la fraîcheur prime ; sinon matérialiser (ETL/ELT, CDC).

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Denodo | Vues en couches (base, harmonisation, métier), cache sélectif, sécurité centralisée. | 2 | 10-25 | $$$ |
| Fabric | Shortcuts OneLake et Mirroring pour lire sans copier ; moins de sources que Denodo. | 2 | 5-10 | $$ |
| Snowflake | Tables externes et Iceberg ; lecture de données hors Snowflake sans chargement. | 2 | 5-10 | $$ |
| Databricks | Lakehouse Federation : requêtes sur bases externes via Unity Catalog. | 2 | 5-10 | $$ |
| SAP | Tables virtuelles et fédération Datasphere vers HANA et sources externes. | 3 | 10-20 | $$$ |
| Azure Synapse | Pool SQL serverless sur fichiers du lac, sans chargement. | 2 | 3-8 | $$ |
| Amazon Athena | Requêtes fédérées par connecteurs vers RDS, DynamoDB, etc. | 2 | 3-8 | $ |
| Amazon Redshift | Spectrum et requêtes fédérées vers S3 et bases relationnelles. | 2 | 3-8 | $$ |
| Power BI | DirectQuery et modèles composites : lecture à la demande des sources. | 2 | 2-5 | $$ |

### Reverse ETL

Renvoi de données de l'entrepôt vers les applications. Souvent assuré par un outil tiers ; coût de l'outil non inclus.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Fabric | Pipelines Data Factory ou notebooks vers les API ou bases cibles. | 3 | 5-15 | $$ |
| Snowflake | Vues « prêtes à synchroniser » + outil tiers (Census, Hightouch) ou fonctions externes. | 2 | 5-10 | $$ |
| Databricks | Jobs Spark ou outil tiers vers CRM et applications. | 3 | 5-15 | $$ |
| Amazon Redshift | Export UNLOAD vers S3 puis Lambda ou outil tiers. | 3 | 5-15 | $$ |
| AWS Glue | Jobs d'écriture JDBC ou API vers les cibles. | 3 | 5-15 | $$ |
| Apache Spark | Connecteurs JDBC ou API ; gestion des limites de débit à coder. | 3 | 5-15 | $$ |
| Talend | Composants de connexion aux applications (CRM, ERP) et jobs de synchronisation. | 2 | 5-10 | $$$ |

### Data sharing

Partage en lecture sans copie. Le coût inclut la lecture et la sortie réseau, non le stockage dupliqué.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Snowflake | Secure Data Sharing, listings, reader accounts ; sans copie. | 2 | 3-8 | $$ |
| Databricks | Delta Sharing (protocole ouvert) via Unity Catalog. | 2 | 3-8 | $ |
| Fabric | Shortcuts OneLake et partage externe de données ; options selon la version. | 2 | 3-8 | $ |
| Amazon Redshift | Datashares entre clusters, groupes de travail et comptes. | 2 | 3-8 | $$ |

### Data mesh

Patron surtout organisationnel : l'effort inclut la plateforme libre-service et la gouvernance, pas le changement d'organisation.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Databricks | Catalogues Unity Catalog par domaine, Delta Sharing entre domaines, modèles de pipelines. | 3 | 40-80 | $$$ |
| Snowflake | Comptes ou bases par domaine, partage sécurisé, balises et politiques de gouvernance. | 3 | 40-80 | $$$ |
| Fabric | Domaines Fabric, espaces de travail par domaine, OneLake partagé. | 3 | 40-80 | $$$ |
| Microsoft Purview | Catalogue des produits de données, glossaire, politiques de gouvernance fédérée. | 3 | 15-30 | $$$ |
| Denodo | Vues virtuelles par domaine exposées comme produits de données. | 3 | 30-60 | $$$ |

### Data Vault et modélisation dimensionnelle

Organisation logique de l'entrepôt ; effort par domaine de données, première livraison.

| Plateforme | Mise en œuvre | Compl. | Effort (j-p) | Coût |
|------------|---------------|--------|--------------|------|
| Snowflake | Hubs, liens, satellites ; étoiles en gold ; Dynamic Tables ou dbt. | 2 | 15-40 | $$ |
| Fabric | Warehouse ou Lakehouse ; modèle en étoile et Direct Lake pour Power BI. | 2 | 15-40 | $$ |
| Databricks | Tables Delta pour hubs, liens, satellites ; étoiles en gold. | 2 | 15-40 | $$ |
| SAP | BW/4HANA et Datasphere : modèles en couches, vocabulaire propre. | 3 | 20-50 | $$$ |
| Azure Synapse | Pool SQL dédié : tables hachées, répliquées ; étoiles. | 2 | 15-40 | $$ |
| Amazon Redshift | Clés de distribution et de tri adaptées ; étoiles. | 2 | 15-40 | $$ |
| Power BI | Modèle sémantique en étoile, natif du moteur. | 2 | 5-15 | $$ |

## Comment utiliser ce mapping

1. Identifier le patron à partir du besoin (fiche `patrons/<nom>.md`, « Quand l'envisager »).
2. Lire la ligne de la plateforme déjà en place ou en short-list (`references/choix-plateforme.md`).
3. Si l'adéquation est « Contournée » ou si la plateforme n'a pas de ligne pour le patron, chercher un autre patron, un composant externe, ou une autre plateforme.
4. Chiffrer le récurrent avec `scripts/cout_plateformes.py` et consigner la décision via `references/aide-a-la-decision.md`.
5. Plusieurs plateformes : additionner les efforts de chaque patron par plateforme, puis ajouter le coût de l'intégration entre elles (matrice d'intégrations de `references/choix-plateforme.md`).

## Limites

- Les fourchettes d'effort et de coût sont indicatives (voir « Statut des chiffres »).
- Le coût ne comprend pas les licences d'outils tiers (Fivetran, Airbyte, Kafka géré, EventStoreDB) ni la formation.
- Les services Azure et AWS de calcul natif (Event Hubs, Kinesis, Functions, Lambda, DMS) ne sont pas repris ici ; ils figurent dans chaque fiche de patron.
