# Référence — Guide de choix et d'intégration des plateformes

Objectif : choisir la (ou les) plateforme(s) data en une seule lecture, sans charger
les 22 fiches `plateformes/<nom>.md`. Ce fichier est l'entrée de comparaison ;
une fiche individuelle ne se charge que pour approfondir une plateforme retenue
en short-list.

**Source de vérité** : le tableau ci-dessous est un **résumé** des fiches. En cas de
divergence, la fiche `plateformes/<nom>.md` fait foi et le tableau est à corriger.
La colonne « Catégorie » rappelle que l'on ne compare que des plateformes de même
catégorie (un CDC, un entrepôt et un outil de gouvernance se complètent, ils ne se
remplacent pas) ; `references/mapping-patrons-plateformes.md` situe chacune par patron.

## Tableau de sélection rapide

| Plateforme | Catégorie | Cas d'usage les mieux adaptés | Simplicité d'intégration | Sécurité / gouvernance native | Pièges principaux | Intégrations natives |
|-----------|-----------|-------------------------------|--------------------------|------------------------------|-------------------|----------------------|
| **Microsoft Fabric** | Plateforme analytique unifiée | Organisation déjà Microsoft (M365, Azure, Dynamics) ; analytics self-service Power BI ; lakehouse unifié OneLake ; pipelines low-code | **Élevée** dans l'écosystème Microsoft (SSO Entra ID, connecteurs natifs) ; faible en hors-Microsoft | Bonne : RBAC/ABAC via Microsoft Purview, chiffrement Azure, conformité héritée d'Azure | Coûts de capacités partagées entre workloads ; vendor lock-in Microsoft ; limites techniques de capacité | Azure (ADLS Gen2, SQL, Synapse), Power BI natif, Snowflake/Databricks/SAP par connecteurs ou Denodo |
| **Snowflake** | Entrepôt cloud | Data warehouse cloud multi-organisations ; partage de données sans copie entre entités ; isolation de workloads par virtual warehouse | **Élevée** : connecteurs JDBC/ODBC standards, écosystème tiers riche (Fivetran, Airbyte, dbt) | Bonne : contrôle d'accès granulaire, data sharing sans copie, time travel ; gouvernance à définir côté client | Coûts imprévisibles sans gouvernance des warehouses (auto-suspend obligatoire) ; gouvernance du partage à cadrer | Fabric, Databricks (Delta sharing, Snowpark), SAP (Data Services, JDBC/ODBC), Denodo (fédération) |
| **Databricks** | Lakehouse / calcul | Big data / Spark massif ; machine learning et IA à grande échelle ; lakehouse Delta Lake + Unity Catalog | **Moyenne** : excellente en Python/Spark, plus technique hors de cet écosystème | Bonne via Unity Catalog (gouvernance multi-cloud), mais configuration soignée requise pour éviter les accès non maîtrisés | Coûts de clusters all-purpose mal configurés ; Photon engine augmentant le coût par DBU ; Unity Catalog à bien paramétrer | Azure (ADLS Gen2, Synapse, Fabric via Delta sharing), Snowflake (Delta sharing, connecteurs tiers), SAP (Data Services, JDBC/ODBC), Denodo |
| **SAP (HANA / Datasphere / BW)** | Base et entrepôt ERP | Analytique temps réel sur données ERP ; reporting métier SAP ; embedded analytics (Fiori, Analytics Cloud) | **Faible en hors-SAP** : nécessite connecteurs spécifiques ou outils tiers (Data Services, Denodo) ; élevée dans l'écosystème SAP | Bonne dans l'écosystème SAP (autorisations HANA héritées de l'ERP) ; hétérogène au-delà | Vendor lock-in fort ; coût mémoire in-memory élevé ; complexité d'intégration non-SAP | Snowflake, Fabric, Databricks (connecteurs/Data Services), Denodo (fédération au-dessus de HANA/Datasphere) |
| **Denodo** (virtualisation)  | Virtualisation| Data fabric : accéder aux données sans les déplacer ; fédérer des sources hétérogènes (SAP, Oracle, SQL Server, APIs, fichiers) ; réduire copies et latence d'intégration | **Moyenne** : connecteurs nombreux mais la couche ajoutée complexifie chaque intégration | Bonne : gouvernance centralisée au-dessus des sources ; granularité fine (row/column level) à configurer soigneusement | Latence ajoutée par la virtualisation ; cache obsolète si invalidation mal réglée ; gouvernance fine complexe | Fédère Snowflake, Fabric, Databricks (Delta Lake), SAP HANA/Datasphere — c'est son rôle : s'installer au-dessus de tous |
| **IBM Guardium** (+ BigID, Collibra, Immuta, Varonis)  | Gouvernance et sécurité| Couche de gouvernance/sécurité au-dessus de bases existantes : classification PII/PCI/PHI, contrôle d'accès granulaire, détection d'anomalies (UEBA), conformité RGPD/HIPAA/PCI DSS | **Moyenne** : s'installe au-dessus des plateformes existantes ; agents à déployer et maintenir | C'est sa fonction : classification automatique, UEBA, conformité réglementaire | Surcharge des bases surveillées par les agents ; faux positifs UEBA sans réglage fin des seuils ; coûts cachés de déploiement/maintenance | Snowflake (agents/connexions API), Fabric (via Purview ou connecteurs), Databricks (Unity Catalog), SAP HANA (JDBC/ODBC) |
| **Azure Data Lake Storage Gen2** (stockage de lac)  | Stockage| Couches bronze/silver/gold ; stockage partagé entre moteurs Azure | **Élevée** en Azure (ABFS, shortcuts Fabric) | RBAC + ACL POSIX, chiffrement, Purview | Petits fichiers ; ACL mal gérées | Synapse, Fabric, Databricks, Spark, Snowflake (tables externes) |
| **Azure Synapse** (entrepôt MPP, SQL serverless, Spark)  | Entrepôt / SQL sur lac| Existant Azure ; SQL sur le lac | **Élevée** en Azure | RBAC Azure, sécurité ligne/colonne SQL | Cycle de vie face à Fabric ; pool dédié oublié en marche | ADLS, Power BI, Purview |
| **Power BI** (restitution, modèle sémantique)  | Restitution| BI self-service ; couche gold | **Élevée** en Microsoft ; connecteurs/passerelle ailleurs | Étiquettes de sensibilité, RLS | DirectQuery lent ; modèles dupliqués | Fabric, Synapse, Snowflake, Databricks, Redshift, Athena, SAP |
| **Azure Cosmos DB** (NoSQL opérationnel)  | Base NoSQL| Faible latence, multi-régions, change feed | **Moyenne** (API multiples) | RBAC, chiffrement, réseau privé | Clé de partition ; RU imprévisibles | Synapse Link, Fabric Mirroring, Spark, Event Hubs |
| **AWS Glue** (intégration serverless, catalogue)  | Intégration / catalogue| ETL sur S3 ; catalogue partagé | **Élevée** en AWS | IAM, Lake Formation | Crawlers ; verrouillage AWS | S3, Athena, Redshift, RDS/Aurora, DynamoDB, OpenSearch |
| **Amazon Athena** (SQL serverless sur S3)  | Moteur SQL sur stockage| Exploration ad hoc ; journaux | **Élevée** en AWS | IAM, Lake Formation | Coût au volume scanné ; petits fichiers | Glue Data Catalog, S3, Redshift Spectrum, Power BI |
| **Amazon Redshift** (entrepôt MPP)  | Entrepôt cloud| BI et reporting AWS ; zero-ETL depuis Aurora/DynamoDB | **Élevée** en AWS | IAM, ligne/colonne, chiffrement | Distribution/tri ; limites zero-ETL | S3, Glue, Athena, Aurora, DynamoDB, Power BI |
| **Amazon OpenSearch** (recherche, journaux)  | Recherche| Recherche plein texte ; observabilité ; vectoriel | **Moyenne** | IAM, sécurité fine, chiffrement | Pas une source de vérité ; fragments | Firehose, MSK, Glue, DynamoDB |
| **Amazon DynamoDB** (clé-valeur/document)  | Base NoSQL| Accès par clé à grande échelle ; Streams | **Moyenne** (modèle d'accès à concevoir) | IAM, chiffrement | Partition chaude ; scans | Streams, Lambda, Redshift (zero-ETL), OpenSearch, S3 |
| **Amazon RDS / Aurora** (relationnel géré)  | Base relationnelle| OLTP ; source Outbox et CDC | **Élevée** (SQL standard) | IAM, chiffrement, réseau privé | CDC alourdit la source ; RPO multi-régions | DMS, Debezium, Redshift (zero-ETL), Glue |
| **Talend** (intégration/ETL, qualité)  | Intégration / qualité| Intégration hétérogène ; qualité de données | **Moyenne** (jobs à gouverner) | Selon l'édition | Verrouillage éditeur ; évolution de l'offre | Snowflake, Redshift, Synapse, Databricks, SAP, Kafka |
| **Debezium** (CDC open source)  | CDC| Répliquer les changements d'une base vers un bus | **Moyenne** (Kafka à exploiter) | Hérite de la source et du bus | Slot de réplication ; doublons | Kafka, Event Hubs, Kinesis, Snowflake, Databricks, OpenSearch |
| **Microsoft Purview** (gouvernance, catalogue)  | Gouvernance / catalogue| Lignage et classification, écosystème Microsoft | **Élevée** en Microsoft ; inégale ailleurs | C'est sa fonction | Lignage incomplet hors Microsoft | Fabric, Power BI, Synapse, ADLS ; Snowflake, Databricks, AWS, SAP par connecteurs |
| **Apache Spark** (moteur de calcul)  | Moteur de calcul| Transformations à grande échelle ; streaming | **Moyenne** (hébergement à choisir) | Dépend de la plateforme hôte | Exploitation si auto-géré ; skew | Databricks, Glue, EMR, Synapse, Fabric ; ADLS, S3 |
| **Neo4j / bases graphe** (Neptune, Cosmos Gremlin…)  | Base graphe| Relations profondes : fraude, graphe de connaissances | **Moyenne** | Selon l'édition | Mauvais pour l'analytique agrégée ; supernœuds | Spark, Kafka Connect, Debezium |
| **Elasticsearch** (recherche, journaux)  | Recherche| Recherche plein texte ; observabilité | **Moyenne** | Droits par index, chiffrement | Pas une source de vérité ; licence | Logstash, Beats, Kafka, Spark |

## Matrice d'intégrations inter-plateformes

Mécanismes concrets pour relier deux plateformes (symétrique : la ligne A→B
implique B→A par le même mécanisme ou son équivalent) :

| De → Vers | Mécanisme principal | Alternative |
|-----------|--------------------|-------------|
| Fabric ↔ Azure | Natif (ADLS Gen2, Azure SQL, Synapse) | — |
| Fabric ↔ Snowflake / Databricks | Connecteurs ODBC/JDBC ; Delta Lake sharing (Databricks) | Fédérer via Denodo |
| Fabric ↔ SAP | Connecteurs JDBC/ODBC | SAP Data Services ; Denodo |
| Snowflake ↔ Databricks | Delta Lake sharing ; external tables ; Snowpark | Connecteurs tiers (Fivetran, Airbyte) |
| Snowflake / Databricks ↔ SAP | SAP Data Services ; JDBC/ODBC | Denodo (fédération au-dessus de HANA/Datasphere) |
| Toute plateforme ↔ Denodo | Denodo fédère en lecture (virtualisation), sans copie | — |
| Guardium → toute base | Agents déployés sur les bases/warehouses ou connexions API | Unity Catalog / Purview selon l'écosystème |
| Base transactionnelle (RDS/Aurora, Cosmos DB, DynamoDB) → entrepôt ou lac | Debezium + bus, DMS, change feed / Streams ; zero-ETL (Aurora/DynamoDB → Redshift) ; Fabric Mirroring | Export de snapshots vers S3/ADLS |
| ADLS / S3 ↔ moteurs (Synapse, Athena, Spark, Databricks, Snowflake) | Tables externes ou Delta/Iceberg sur le stockage commun | Shortcuts Fabric |
| Glue / Talend / Spark → entrepôt | Jobs ETL/ELT avec pushdown | dbt, Airbyte, Fivetran |
| Base source → recherche (OpenSearch, Elasticsearch) ou graphe (Neo4j) | CDC vers Kafka puis connecteur Sink (modèle de lecture dérivé) | Chargement par jobs Spark/Glue |
| Purview ↔ sources hors Microsoft | Connecteurs d'analyse (catalogue, classification) | Catalogue tiers (Collibra, BigID) |

**Règle de décision d'intégration** : dans un écosystème unique (tout Microsoft,
tout SAP), préférer l'intégration native — la simplicité y est maximale. En
multi-plateforme, deux stratégies : (1) connecteurs pairs à pair si peu de
liaisons, (2) Denodo comme couche de fédération si le nombre de sources ou
d'hétérogénéité grandit (évite les N×N de connecteurs, au prix d'une latence
ajoutée).

## Sélection en trois critères

L'issue de départ vise trois critères : **simplicité d'intégration**,
**sécurité**, **cas d'usage les mieux adaptés**. Lecture rapide :

1. **Cas d'usage d'abord** — le tableau ci-dessus élimine d'emblée les options
   hors sujet (ex. Guardium n'est pas un warehouse ; Denodo ne stocke pas).
2. **Simplicité d'intégration** — pondérer par l'écosystème existant du client :
   une organisation Microsoft obtient la simplicité maximale avec Fabric ; une
   organisation SAP avec HANA/Datasphere ; hors de ces écosystèmes, Snowflake est
   le plus « neutre » (JDBC/ODBC standards, connecteurs tiers riches).
3. **Sécurité** — comparer la sécurité *native* (contrôle d'accès, chiffrement,
   conformité) plutôt que déclarative : Fabric/Purview, Snowflake (ACCès
   granulaire + partage sans copie), Databricks (Unity Catalog), Guardium comme
   couche dédiée si la conformité (RGPD, loi 25, PCI DSS) est le driver
   principal. Voir `references/protection-donnees.md` pour les obligations
   réglementaires applicables.

Pour une décision formelle et traçable (poids, notes justifiées, TCO), suivre la
méthode complète : `references/aide-a-la-decision.md` + gabarit
`gabarits/matrice-decision-donnees.md`. Le critère « Sécurité » y est désormais
une ligne de matrice à part entière (en plus de « Gouvernance et conformité »).

## Renvois

- Fiches détaillées : `plateformes/<nom>.md` (une par plateforme).
- Méthode de décision pondérée complète : `references/aide-a-la-decision.md`.
- Matrice prête à remplir : `gabarits/matrice-decision-donnees.md`.
- Calculateur TCO : `scripts/cout_plateformes.py`.
- Obligations réglementaires : `references/protection-donnees.md`.
