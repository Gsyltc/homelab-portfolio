# Plateforme — IBM Guardium (et solutions similaires)

## Positionnement

IBM Guardium est une solution de **gouvernance et de sécurité des données** : classification, contrôle d'accès, détection d'anomalies, conformité réglementaire. Elle n'est pas une plateforme de données au sens traditionnel (pas de stockage ni de calcul), mais un **couche de gouvernance** qui s'installe au-dessus des bases de données et data warehouses existants.

**Cas d'usage typiques** :
- Classification automatique des données sensibles (PII, PCI, PHI).
- Contrôle d'accès granulaire (row-level, column-level).
- Détection d'anomalies et d'activités suspectes (User and Entity Behavior Analytics — UEBA).
- Conformité réglementaire (RGPD, HIPAA, PCI DSS, etc.).

**Solutions similaires** :
- **BigID** : classification et gouvernance des données (data discovery, data lineage).
- **Collibra** : data catalog et gouvernance (metadata management, stewardship).
- **Immuta** : contrôle d'accès unifié (attribute-based access control — ABAC).
- **Varonis** : sécurité des données et détection d'anomalies.

## Modèle de coût natif

IBM Guardium est facturé via licences perpetual ou abonnement SaaS (Guardium SaaS). Le coût dépend du nombre de bases de données surveillées, du volume de données, et des modules activés (classification, UEBA, etc.).

**Prix** : aucun chiffre repris dans cette fiche (les tarifs évoluent). Consulter la grille de l'éditeur à la date d'usage ; les hypothèses datées du calculateur `scripts/cout_plateformes.py` servent d'ordre de grandeur uniquement. Solutions similaires (BigID, Collibra, Immuta) : modèles comparables (licences et maintenance, ou SaaS).

**Optimisations de coût** :
- Mutualisation des agents Guardium entre plusieurs bases de données.
- Activation sélective des modules (classification uniquement vs classification + UEBA).
- Contrats pluriannuels pour réduire le coût annuel.

## Intégration multiplateformes

IBM Guardium s'intègre avec :
- **Snowflake** : agents Guardium déployés sur les virtual warehouses ou via connectors API.
- **Microsoft Fabric** : intégration via Azure Purview (gouvernance Microsoft) ou connectors dédiés.
- **Databricks** : agents Guardium ou integration via Unity Catalog.
- **SAP** : agents Guardium sur SAP HANA ou via connectors JDBC/ODBC.

## Pièges

- **Surcharge des bases de données** : les agents Guardium peuvent impacter les performances des bases surveillées ; à évaluer selon la charge.
- **Faux positifs** : la détection d'anomalies (UEBA) peut générer beaucoup de faux positifs sans réglage fin des seuils.
- **Coûts cachés** : au-delà des licences, le déploiement et la maintenance des agents Guardium nécessitent des ressources internes ou prestataires.

## Renvois

- Calculateur de coût : `scripts/cout_plateformes.py --plateforme guardium`
- Patrons associés : Outbox/Inbox (via event mesh pour les alertes de sécurité), CDC (pour tracer les modifications de données sensibles).
