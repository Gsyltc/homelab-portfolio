# Références — Bases de données (7 familles)

## Vue d'ensemble

Les architectures de données modernes combinent plusieurs familles de bases de données, chacune adaptée à des patterns d'accès spécifiques. Le choix de la famille dépend du **pattern d'accès dominant** (lectures/écritures, structure des données, latence requise).

## 1. Bases relationnelles (SQL)

**Modèle** : tables normalisées (formes normales 1NF → BCNF), schéma rigide, transactions ACID.

**Quand utiliser** :

- Données structurées avec relations complexes (jointures fréquentes).
- Transactions ACID requises (finance, commande, inventory).
- Requêtes ad-hoc complexes (SQL standard).

**Exemples** : PostgreSQL, MySQL, Oracle, SQL Server, SAP HANA.

**Formes normales** :

- **1NF** : atomicité des colonnes (pas de listes dans une cellule).
- **2NF** : dépendance fonctionnelle partielle éliminée (clé primaire composite → tables séparées).
- **3NF** : dépendance transitive éliminée (colonnes non-clés ne dépendent pas d'autres colonnes non-clés).
- **BCNF (Boyce-Codd)** : généralisation de 3NF, toutes les dépendances fonctionnelles ont une clé primaire comme déterminant.

**ACID** :

- **Atomicité** : une transaction est tout ou rien.
- **Cohérence** : les contraintes sont toujours satisfaites avant et après transaction.
- **Isolation** : les transactions concurrentes ne se perturbent pas mutuellement.
- **Durabilité** : une transaction validée survit aux pannes.

## 2. Bases colonne (columnar / OLAP)

**Modèle** : données organisées par colonnes plutôt que par lignes ; compression efficace pour les agrégations.

**Quand utiliser** :

- Analytics et BI (agrégations sur des millions de lignes).
- Requêtes analytiques (SELECT avec GROUP BY, SUM, AVG sur de grandes tables).
- Data warehousing (schéma en étoile, flocon).

**Exemples** : ClickHouse, Apache Druid, Amazon Redshift, Snowflake (stockage colonne), Microsoft Fabric (OneLake columnaires).

**Avantages** : compression élevée (données similaires côte à côte), scans colonnaires rapides (pas de lecture des colonnes non utilisées).

**Inconvénients** : écritures plus lentes que les bases relationnelles (update in-place coûteux) ; pas adapté aux transactions OLTP.

## 3. Bases document

**Modèle** : documents JSON/BSON auto-décrits ; schéma flexible (pas de schema rigide).

**Quand utiliser** :

- Données semi-structurées (JSON, logs événements).
- Schémas évolutifs (ajout de champs sans migration).
- Imbrication naturelle (objets dans objets, tableaux).

**Exemples** : MongoDB, Couchbase, Elasticsearch (index JSON), Cloud Firestore.

**Avantages** : flexibilité du schéma, requêtes riches sur documents imbriqués, scalabilité horizontale native (sharding).

**Inconvénients** : jointures coûteuses (pas de JOIN natif efficace) ; cohérence eventual par défaut (transactions limitées selon la base).

## 4. Bases clé-valeur

**Modèle** : paires clé → valeur ; accès O(1) via la clé ; pas de requêtes complexes.

**Quand utiliser** :

- Cache (sessions, résultats de requêtes).
- Files d'attente simples (queue FIFO/LIFO).
- Comptesurs et compteurs distribués (rate limiting, analytics temps réel).

**Exemples** : Redis, Valkey, Amazon DynamoDB (mode clé-valeur), Apache Ignite.

**Avantages** : latence très faible (microsecondes), scalabilité horizontale simple.

**Inconvénients** : pas de requêtes complexes (pas de WHERE, JOIN, GROUP BY) ; structure de données limitée (valeur opaque).

## 5. Bases time series

**Modèle** : optimisées pour les séries temporelles (données horodatées, append-only).

**Quand utiliser** :

- Métriques et monitoring (CPU, mémoire, latence).
- IoT (capteurs, telemetry).
- Finance (cours boursiers, transactions horodatées).

**Exemples** : InfluxDB, TimescaleDB (extension PostgreSQL), Amazon Timestream, Google BigQuery (partitionnement temporel).

**Avantages** : compression efficace des séries temporelles, requêtes temporelles rapides (range queries, agrégations par fenêtre glissante).

**Inconvénients** : pas adapté aux transactions complexes ; modèle rigide (clé = timestamp + tags).

## 6. Bases graphe

**Modèle** : nœuds et arêtes ; optimisées pour les requêtes de traversée (graph traversal).

**Quand utiliser** :

- Réseaux sociaux (amis d'amis, recommandations).
- Détection de fraude (schémas de collusion).
- Connaissance et ontologies (taxonomies, héarchies).

**Exemples** : Neo4j, Amazon Neptune, Azure Cosmos DB (mode Gremlin), TigerGraph.

**Avantages** : requêtes de traversée efficaces (Cypher, Gremlin, SPARQL) ; modélisation naturelle des relations complexes.

**Inconvénients** : pas adapté aux agrégations massives (GROUP BY sur millions de lignes) ; scalabilité horizontale plus complexe que les bases clé-valeur.

## 7. Bases vectorielles

**Modèle** : vecteurs de nombres à haute dimension (embeddings) ; recherche de similarité (cosine, euclidean).

**Quand utiliser** :

- Recherche sémantique (recherche de documents similaires, Q&A).
- Recommandations (produits similaires, utilisateurs similaires).
- Détection d'anomalies (distance dans l'espace vectoriel).

**Exemples** : Pinecone, Weaviate, Milvus, pgvector (extension PostgreSQL), Azure Cognitive Search (vector search).

**Avantages** : recherche de similarité efficace (ANN — Approximate Nearest Neighbor) ; sémantique capture par embeddings.

**Inconvénients** : pas adapté aux requêtes structurées (WHERE, JOIN) ; embeddings nécessitent un modèle d'embedding (coût de calcul).

## Choix hybride

Les architectures modernes combinent plusieurs familles :

- **Relationnel + colonne** : OLTP (PostgreSQL) + OLAP (Snowflake, Redshift).
- **Document + vectoriel** : MongoDB (documents) + Pinecone (embeddings pour recherche sémantique).
- **Time series + graphe** : InfluxDB (métriques) + Neo4j (relations entre métriques et entités).

Le choix dépend du **pattern d'accès dominant** et des **contraintes de latence, cohérence, coût**.

## Renvois

- Plateformes associées : toutes (chaque plateforme supporte une ou plusieurs familles).
- Patrons liés : Medallion (bronze/silver/gold peut combiner plusieurs familles), CQRS (write model relationnel, read model colonne ou vectoriel).
