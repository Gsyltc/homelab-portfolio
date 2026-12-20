# Plateforme — SAP (HANA / Datasphere / BW)

## Positionnement

SAP propose plusieurs solutions de données : **SAP HANA** (base de données in-memory), **SAP Datasphere** (data fabric cloud pour l'analytique embarquée), et **SAP BW/4HANA** (data warehouse traditionnel). SAP est particulièrement pertinent pour les organisations déjà investies dans l'écosystème SAP (ERP, S/4HANA, BW).

**Cas d'usage typiques** :
- Analytique temps réel sur données ERP (SAP HANA, S/4HANA).
- Data warehouse SAP (BW/4HANA) pour le reporting métier.
- Data fabric cloud (Datasphere) pour fédérer les sources SAP et non-SAP.
- Embedded analytics dans les applications SAP (Fiori, Analytics Cloud).

## Modèle de coût natif

SAP facture via plusieurs modèles selon la solution :

1. **SAP HANA** : licences perpetual ou cloud (HANA Enterprise Cloud, S/4HANA Cloud). Le coût dépend de la taille de la base (in-memory) et du nombre d'utilisateurs.
2. **SAP Datasphere** : facturation à l'usage (crédits SAP Cloud Platform) ou abonnement mensuel selon la capacité.
3. **SAP BW/4HANA** : licences traditionales (perpetual + maintenance) ou cloud (S/4HANA Cloud).

**Modèles de prix indicatifs (à vérifier à la date d'usage)** :
- SAP HANA : très variable selon la taille et le déploiement (on-premise vs cloud) ; typiquement 10k$ à 1M$+/an pour une PME/ETI.
- Datasphere : ~1000 à 5000 $/mois selon la capacité et les workloads.

**Optimisations de coût** :
- In-memory compression (SAP HANA compresse fortement les données).
- Reserved instances ou contrats pluriannuels pour réduire le coût.
- Mutualisation des capacités entre workloads (Datasphere).

## Intégration multiplateformes

SAP s'intègre avec :
- **Snowflake** : extraction via SAP Data Services, ou connectors JDBC/ODBC.
- **Microsoft Fabric** : federation via Denodo ou connectors dédiés.
- **Databricks** : exchange de données via Delta Lake sharing ou connectors tiers.
- **Denodo** : virtualisation au-dessus de SAP HANA/Datasphere (fédération de sources).

## Pièges

- **Vendor lock-in** : l'écosystème SAP pousse vers ses propres solutions (HANA, Datasphere, BW) ; la migration vers d'autres plateformes peut nécessiter des adaptations importantes.
- **Coûts in-memory** : SAP HANA est très performant mais coûteux en mémoire ; une base mal dimensionnée peut générer des coûts élevés.
- **Complexité d'intégration** : intégrer SAP avec des plateformes non-SAP nécessite souvent des connecteurs spécifiques ou des outils tiers (SAP Data Services, Denodo).

## Renvois

- Calculateur de coût : `scripts/cout_plateformes.py --plateforme sap`
- Patrons associés : CDC (via SAP LT/ODP ou SLT), Outbox/Inbox (via SAP IDocs ou event mesh).
