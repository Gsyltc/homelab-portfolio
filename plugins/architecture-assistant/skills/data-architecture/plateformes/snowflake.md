# Plateforme — Snowflake

## Positionnement

Snowflake est une plateforme de data warehouse cloud native, séparée du calcul et du stockage, avec un modèle de coût basé sur les crédits (consommation de calcul) et le stockage. Elle est particulièrement adaptée aux charges analytiques lourdes, au partage de données entre organisations, et à la séparation des workloads.

**Cas d'usage typiques** :
- Data warehouse cloud pour BI et analytics.
- Data sharing sécurisé entre entités (sans copie).
- Workloads séparés par virtual warehouse (isolation des charges).
- Time travel et zero-copy cloning pour le développement et les tests.

## Modèle de coût natif

Snowflake facture deux composantes principales :

1. **Crédits de calcul** : consommés par les virtual warehouses lors de l'exécution de requêtes. Le coût dépend de la taille du warehouse (X-Small, Small, Medium, Large, etc.) et du temps d'utilisation.
2. **Stockage** : facturé au Go-mois pour les données stockées (compression automatique, pas de facturation sur les données non compressées).

**Modèles de prix indicatifs (à vérifier à la date d'usage)** :
- Crédits de calcul : ~2 à 4 $/crédit selon la région et le type de compte (on-demand vs reserved).
- Stockage : ~23 à 40 $/To/mois (tarifs on-demand ; les contrats réservés offrent des remises).

**Optimisations de coût** :
- Auto-suspend et auto-resume des warehouses.
- Reserved capacity (contrats annuels ou multi-annuels) pour réduire le coût par crédit.
- Time-limited warehouse scaling (scale up pendant les pics, scale down en dehors).

## Intégration multiplateformes

Snowflake s'intègre nativement avec :
- **Microsoft Fabric** : connecteur ODBC/JDBC, partage de données via Snowflake Data Cloud ou connectors dédiés.
- **Databricks** : exchange de données via external tables, Snowpark for Python/Scala, ou connectors tiers (Fivetran, Airbyte).
- **SAP** : extraction via SAP Data Services, ou connectors JDBC/ODBC vers HANA/Datasphere.
- **Denodo** : virtualisation au-dessus de Snowflake (fédération de sources).

## Pièges

- **Coûts imprévisibles** sans gouvernance des warehouses : un warehouse mal dimensionné ou sans auto-suspend peut générer des crédits en continu.
- **Data sharing** : le partage entre comptes Snowflake est natif et sans copie, mais nécessite une gouvernance claire (qui accède à quoi, avec quels droits).
- **Time travel** : conserve les versions des données pendant la période configurée (1 jour à 90 jours selon le plan), ce qui peut augmenter les coûts de stockage.

## Renvois

- Calculateur de coût : `scripts/cout_plateformes.py --plateforme snowflake`
- Patrons associés : Outbox/Inbox (via Snowpipe ou tasks), CDC (via streams et tasks), Medallion (architecture lakehouse possible avec Snowflake + external tables).
