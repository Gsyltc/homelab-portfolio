# Plateforme — Denodo (virtualisation de données)

## Positionnement

Denodo est une solution de **virtualisation de données** : elle fédère les sources de données hétérogènes (bases relationnelles, data warehouses, APIs, fichiers) sans les copier ni les déplacer. Denodo crée une vue unifiée au-dessus des sources existantes, avec mise en cache optionnelle pour améliorer les performances.

**Cas d'usage typiques** :
- Data fabric / data virtualization : accéder aux données sans les mover (data lake ou warehouse).
- Intégration de sources hétérogènes (SAP, Oracle, SQL Server, APIs REST, fichiers CSV/JSON).
- Réduction des copies de données et de la latence d'intégration.
- Governance centralisée (denodo contrôle l'accès aux sources sous-jacentes).

**Alternative** : **Dremio** (virtualisation + lakehouse, Apache Arrow pour les performances).

## Modèle de coût natif

Denodo est facturé via licences perpetual ou abonnement SaaS (Denodo Platform). Le coût dépend du nombre de sources connectées, du volume de données virtualisées, et des modules activés (cache, governance, etc.).

**Prix** : aucun chiffre repris dans cette fiche (les tarifs évoluent). Consulter la grille de l'éditeur à la date d'usage ; les hypothèses datées du calculateur `scripts/cout_plateformes.py` servent d'ordre de grandeur uniquement. Dremio : modèles comparables (licences et maintenance, ou SaaS).

**Optimisations de coût** :
- Mise en cache sélective (uniquement les données fréquemment accédées).
- Mutualisation des connecteurs entre plusieurs sources.
- Contrats pluriannuels pour réduire le coût annuel.

## Intégration multiplateformes

Denodo s'intègre avec :
- **Snowflake** : virtualisation au-dessus de Snowflake (fédération de sources).
- **Microsoft Fabric** : federation via Denodo ou connectors dédiés.
- **Databricks** : virtualisation au-dessus de Databricks (Delta Lake).
- **SAP** : virtualisation au-dessus de SAP HANA/Datasphere.

## Pièges

- **Latence** : la virtualisation ajoute une couche d'abstraction qui peut augmenter la latence des requêtes ; à évaluer selon les cas d'usage (temps réel vs batch).
- **Cache obsolète** : si le cache n'est pas invalidé correctement, les requêtes peuvent retourner des données périmées.
- **Complexité de gouvernance** : denodo contrôle l'accès aux sources sous-jacentes, mais la gouvernance fine (row-level, column-level) nécessite une configuration soignée.

## Renvois

- Calculateur de coût : `scripts/cout_plateformes.py --plateforme denodo`
- Patrons associés : CDC (pour tracer les modifications dans les sources virtualisées), Outbox/Inbox (via event mesh pour les alertes de fraîcheur du cache).
