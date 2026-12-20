# Patron — CQRS (Command Query Responsibility Segregation)

## Définition

Le patron **CQRS** sépare les opérations d'écriture (commands) des opérations de lecture (queries). Les commands modifient l'état ; les queries lisent l'état. La séparation permet d'optimiser indépendamment les modèles d'écriture et de lecture (schémas différents, bases différentes, technologies différentes).

**Principe** : une command met à jour le modèle d'écriture (write model) ; un événement est publié ; une projection met à jour le modèle de lecture (read model), optimisé pour les requêtes. Le read model peut être dénormalisé, indexé différemment, ou stocké dans une base adaptée aux requêtes (ex. Elasticsearch pour la recherche full-text).

## Quand utiliser

- When write and read patterns are very different (e.g., complex domain logic for writes, simple queries for reads).
- When you need to scale writes and reads independently.
- When you want to optimize the read model for specific query patterns (denormalization, indexing).

## Quand ne pas utiliser

- If write and read patterns are similar (simple CRUD application).
- If the added complexity is not justified by performance or scalability needs.
- If eventual consistency is unacceptable (CQRS implies eventual consistency between write and read models).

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

- **Cohérence eventual** : le read model est eventually consistent ; si la cohérence forte est requise entre write et read, utiliser des transactions distribuées (saga pattern) ou accepter une latence visible.
- **Complexité accrue** : CQRS ajoute une couche de complexité (projection, événements, orchestration) ; ne l'utiliser que si les bénéfices (scalabilité, optimisation) sont réels.
- **Reconstruction du read model** : si le read model est corrompu ou obsolète, il faut le reconstruire depuis le write model ; mettre en place un processus de reconstruction rapide.

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : Event sourcing (CQRS + Event sourcing est une combinaison fréquente), CDC (pour propager les changements du write model au read model).
