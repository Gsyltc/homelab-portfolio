# CQRS (Command Query Responsibility Segregation)

> Patron d'architecture cloud documenté dans le [catalogue des patrons de l'Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs), vu sous l'angle des données et des plateformes. Les patrons sont agnostiques à la technologie : applicables sur Azure, AWS, sur site et en hybride.

## Objectif du patron

Le patron **CQRS** sépare les opérations d'écriture (commands) des opérations de lecture (queries). Les commands modifient l'état ; les queries lisent l'état. La séparation permet d'optimiser indépendamment les modèles d'écriture et de lecture (schémas différents, bases différentes, technologies différentes).

**Principe** : une command met à jour le modèle d'écriture (write model) ; un événement est publié ; une projection met à jour le modèle de lecture (read model), optimisé pour les requêtes. Le read model peut être dénormalisé, indexé différemment, ou stocké dans une base adaptée aux requêtes (ex. Elasticsearch pour la recherche full-text).

## Quand l'envisager

- Quand les profils d'écriture et de lecture sont très différents (logique métier complexe en écriture, requêtes simples en lecture).
- Quand l'écriture et la lecture doivent passer à l'échelle indépendamment.
- Quand le modèle de lecture doit être optimisé pour des requêtes précises (dénormalisation, index).
- **CQRS + Event sourcing** : le journal d'événements alimente les projections de lecture.
- **CQRS + CDC** : le flux de changements de la base d'écriture alimente le modèle de lecture, sans événement applicatif dédié.
- **CQRS + Outbox/Inbox** : publication fiable des événements de l'écriture et projection idempotente en lecture.
- **CQRS + Denodo** : la couche de lecture peut être virtuelle (vues fédérées) quand les données restent dans leurs sources.

## Quand ne PAS l'envisager

- Si les profils d'écriture et de lecture sont proches (application CRUD simple).
- Si la complexité ajoutée n'est pas justifiée par un besoin de performance ou d'échelle.
- Si la cohérence à terme est inacceptable (CQRS la suppose entre modèle d'écriture et modèle de lecture).

## Prérequis

### Logiciel

- Modèle d'écriture (commands) et modèle de lecture (queries) séparés, éventuellement dans des magasins distincts avec synchronisation (par exemple Event Sourcing).
- Mécanisme de propagation (événements, CDC) et de reconstruction du modèle de lecture.

### Infrastructure

- **Azure** (CQRS) : Azure SQL Database (write model) + Cosmos DB ou Elasticsearch (read model) ; Event Hubs pour propager les événements entre modèles.
- **Azure** (Outils) : MediatR (C#), Azure Functions pour orchestrer commands et queries.
- **AWS** (CQRS) : RDS/Aurora (write model) + DynamoDB ou OpenSearch (read model) ; SNS/SQS ou Kinesis pour propager les événements.
- **AWS** (Outils) : AWS Lambda pour orchestrer commands et queries.
- **Databricks** (CQRS) : Delta Lake tables (write model) + Delta Lake ou external index (read model) ; Spark structured streaming pour propager les changements.
- **Databricks** (Outils) : Databricks Workflows pour orchestrer le pipeline write → read.
- **Snowflake** (CQRS) : table Snowflake (write model) + vues matérialisées ou tables dénormalisées (read model) ; Streams + Tasks pour propager les changements.
- **Snowflake** (Outils) : Snowflake Tasks pour orchestrer la reconstruction du read model.
- **Amazon RDS / Aurora** (CQRS) : Côté écriture (base applicative) ; propagation par CDC.
- **Amazon DynamoDB** (CQRS) : Côté écriture ; Streams pour propager vers les modèles de lecture.
- **Azure Cosmos DB** (CQRS) : Côté écriture ; change feed pour propager.
- **Debezium** (CQRS) : Propage les changements du côté écriture vers le côté lecture.
- **Apache Spark** (CQRS) : Propagation par Structured Streaming vers les modèles de lecture.
- **Azure Synapse** (CQRS) : Modèle de lecture analytique alimenté depuis le côté écriture.
- **Amazon Athena** (CQRS) : Modèle de lecture SQL sur tables S3 dénormalisées.
- **Amazon Redshift** (CQRS) : Modèle de lecture analytique (zero-ETL, vues matérialisées).
- **AWS Glue** (CQRS) : Propagation batch ou streaming vers les modèles de lecture.
- **Amazon OpenSearch** (CQRS) : Modèle de lecture de recherche plein texte, reconstruit depuis la source de vérité.
- **Elasticsearch** (CQRS) : Modèle de lecture de recherche plein texte, reconstruit depuis la source de vérité.
- **Neo4j / bases graphe** (CQRS) : Modèle de lecture orienté relations alimenté par CDC.
- **Power BI** (CQRS) : Modèle sémantique comme modèle de lecture ; pas de propagation propre.
- Plateformes : modèle de lecture sur Snowflake, Fabric ou Databricks pour l'analytique ; base dédiée (recherche, cache) pour le temps réel applicatif.
- Détail par plateforme (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Mise à l'échelle indépendante de l'écriture et de la lecture. | Cohérence à terme entre écriture et lecture. |
| Modèle de lecture optimisé (dénormalisé, indexé, base adaptée). | Complexité accrue (projection, orchestration). |
| Évolution indépendante des deux modèles ; contrats d'écriture simplifiés (commande plutôt que CRUD). | Reconstruction du modèle de lecture à prévoir ; discipline de conception solide requise. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Efficacité des performances | Lectures et écritures optimisées séparément. |
| Fiabilité | Isolation des charges de lecture et d'écriture. |

## Source

[CQRS pattern – Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs)
