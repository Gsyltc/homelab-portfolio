# Patron — CQRS (Command Query Responsibility Segregation)

## Définition

Le patron **CQRS** sépare les opérations d'écriture (commands) des opérations de lecture (queries). Les commands modifient l'état ; les queries lisent l'état. La séparation permet d'optimiser indépendamment les modèles d'écriture et de lecture (schémas différents, bases différentes, technologies différentes).

**Principe** : une command met à jour le modèle d'écriture (write model) ; un événement est publié ; une projection met à jour le modèle de lecture (read model), optimisé pour les requêtes. Le read model peut être dénormalisé, indexé différemment, ou stocké dans une base adaptée aux requêtes (ex. Elasticsearch pour la recherche full-text).

## Quand utiliser

- Quand les profils d'écriture et de lecture sont très différents (logique métier complexe en écriture, requêtes simples en lecture).
- Quand l'écriture et la lecture doivent passer à l'échelle indépendamment.
- Quand le modèle de lecture doit être optimisé pour des requêtes précises (dénormalisation, index).

## Quand ne pas utiliser

- Si les profils d'écriture et de lecture sont proches (application CRUD simple).
- Si la complexité ajoutée n'est pas justifiée par un besoin de performance ou d'échelle.
- Si la cohérence à terme est inacceptable (CQRS la suppose entre modèle d'écriture et modèle de lecture).

## Implémentation par plateforme

### Azure
- **CQRS** : Azure SQL Database (write model) + Cosmos DB ou Elasticsearch (read model) ; Event Hubs pour propager les événements entre modèles.
- **Outils** : MediatR (C#), Azure Functions pour orchestrer commands et queries.

### AWS
- **CQRS** : RDS/Aurora (write model) + DynamoDB ou OpenSearch (read model) ; SNS/SQS ou Kinesis pour propager les événements.
- **Outils** : AWS Lambda pour orchestrer commands et queries.

### Databricks
- **CQRS** : Delta Lake tables (write model) + Delta Lake ou external index (read model) ; Spark structured streaming pour propager les changements.
- **Outils** : Databricks Workflows pour orchestrer le pipeline write → read.

### Snowflake
- **CQRS** : table Snowflake (write model) + vues matérialisées ou tables dénormalisées (read model) ; Streams + Tasks pour propager les changements.
- **Outils** : Snowflake Tasks pour orchestrer la reconstruction du read model.

## Pièges

- **Cohérence à terme** : le modèle de lecture est cohérent à terme ; si la cohérence forte est requise entre write et read, utiliser des transactions distribuées (saga pattern) ou accepter une latence visible.
- **Complexité accrue** : CQRS ajoute une couche de complexité (projection, événements, orchestration) ; ne l'utiliser que si les bénéfices (scalabilité, optimisation) sont réels.
- **Reconstruction du read model** : si le read model est corrompu ou obsolète, il faut le reconstruire depuis le write model ; mettre en place un processus de reconstruction rapide.

## Intégrations possibles

- **CQRS + Event sourcing** : le journal d'événements alimente les projections de lecture.
- **CQRS + CDC** : le flux de changements de la base d'écriture alimente le modèle de lecture, sans événement applicatif dédié.
- **CQRS + Outbox/Inbox** : publication fiable des événements de l'écriture et projection idempotente en lecture.
- **CQRS + Denodo** : la couche de lecture peut être virtuelle (vues fédérées) quand les données restent dans leurs sources.
- **Plateformes** : modèle de lecture sur Snowflake, Fabric ou Databricks pour l'analytique ; base dédiée (recherche, cache) pour le temps réel applicatif.

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : Event sourcing (CQRS + Event sourcing est une combinaison fréquente), CDC (pour propager les changements du write model au read model).
