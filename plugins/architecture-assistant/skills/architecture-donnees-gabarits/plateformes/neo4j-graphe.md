# Plateforme — Neo4j et autres bases de données graphe

## Positionnement

Une base graphe stocke les entités (nœuds) et leurs relations (arêtes) comme éléments de premier ordre, et parcourt les relations sans jointures. **Neo4j** est la référence du modèle « graphe de propriétés » (langage Cypher, standard GQL en cours d'adoption). Alternatives :

| Base | Modèle / langage | Remarque |
|------|------------------|----------|
| **Neo4j** (Community, Enterprise, AuraDB) | Graphe de propriétés, Cypher | Édition Community : une base, sans clustering ; Enterprise et Aura pour la haute disponibilité et la sécurité fine. |
| **Amazon Neptune** | Graphe de propriétés (openCypher, Gremlin) et RDF (SPARQL) | Géré AWS ; Neptune Analytics pour l'analytique de graphes. |
| **Azure Cosmos DB (API Gremlin)** | Graphe de propriétés, Gremlin | Sur le modèle de coût RU de Cosmos DB. |
| **TigerGraph, JanusGraph, Memgraph, ArangoDB** | Selon le produit | À évaluer au cas par cas (échelle, licence, maturité). |

Voir aussi la famille « Bases graphe » de `references/bases-de-donnees.md`.

**Cas d'usage typiques** :
- Détection de fraude et d'anneaux de relations, graphe de connaissances.
- Recommandation, chemins et dépendances (réseaux, lignage, graphe de configuration).
- Gestion des identités et des droits.
- Appui aux applications d'IA générative (GraphRAG).

## Modèle de coût natif

- **Neo4j** : Community gratuite (GPLv3) ; Enterprise sous licence ; AuraDB en abonnement selon la taille d'instance.
- **Neptune** : instances à l'heure ou capacité serverless, stockage et E/S.
- **Cosmos DB Gremlin** : RU/s et stockage.

**Prix** : consulter chaque éditeur à la date d'usage. Aucun chiffre repris ici.

## Intégration multiplateformes

- **Chargement** : Spark (connecteur Neo4j), Kafka Connect (Neo4j Sink), Debezium → Kafka → Neo4j, import CSV, Neptune bulk loader depuis S3.
- **Lecture** : pilotes Bolt/HTTP, connecteurs BI, sortie vers Spark pour analytique à grande échelle.
- **Bases sources** : le graphe est en général un **modèle de lecture dérivé** d'une base relationnelle ou d'événements.

## Pièges

- **Mauvais usage** : analytique agrégée sur tout le jeu de données (préférer un entrepôt) ; données tabulaires sans relations pertinentes.
- **Modélisation** : supernœuds (nœuds à millions de relations) qui dégradent les parcours ; relations typées avec soin.
- **Mise à l'échelle horizontale** : limitée selon le produit et l'édition ; vérifier le partitionnement (sharding) et la composition de bases.
- **Langages divergents** (Cypher, Gremlin, SPARQL) : portage non trivial entre produits.
- **Droits** : sécurité fine (par étiquette ou propriété) selon l'édition.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : CQRS (le graphe comme modèle de lecture), CDC (alimentation), Event sourcing (projection en graphe).
- Voir aussi : `references/bases-de-donnees.md`, `azure-cosmos-db.md`, `debezium.md`.
