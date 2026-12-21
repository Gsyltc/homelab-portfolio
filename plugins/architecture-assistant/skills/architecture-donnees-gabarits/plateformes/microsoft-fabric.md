# Plateforme — Microsoft Fabric

## Positionnement

Microsoft Fabric est une plateforme unifiée d'analytique SaaS (Software as a Service) qui regroupe Power BI, Azure Synapse, et d'autres services de données sous une même expéience utilisateur. Elle est particulièrement adaptée aux organisations déjà investies dans l'écosystème Microsoft (Azure, M365, Dynamics 365).

**Cas d'usage typiques** :
- Analytics self-service avec Power BI intégré.
- Data lakehouse unifié (OneLake) avec stockage columnaires et tabulaires.
- Pipelines de données sans code ou low-code (Data Factory intégré).
- Workloads de science de données (notebooks, MLflow intégré).

## Modèle de coût natif

Microsoft Fabric facture via **capacités** (Capacities) : une capacité Fabric est un pool de ressources partagé entre plusieurs workloads (Power BI, Synapse, Data Factory, etc.). Les capacités sont mesurées en **Capacity Units (CU)**.

**Modèles de prix indicatifs (à vérifier à la date d'usage)** :
- Capacités Fabric : facturation à l'heure ou réservation annuelle (remises importantes).
- Exemple : F64 (~8 CU) ≈ 9 $/heure on-demand ; réservation annuelle ≈ 5-6 $/heure équivalent.
- Stockage OneLake : inclus dans la capacité jusqu'à un certain seuil, puis facturé au Go-mois.

**Optimisations de coût** :
- Réservation de capacités (reserved capacity) pour réduire le coût horaire.
- Auto-stop des capacités en dehors des heures ouvrées (pour les workloads non critiques).
- Mutualisation des capacités entre plusieurs workloads (Power BI + Data Factory + Synapse sur la même capacité).

## Intégration multiplateformes

Microsoft Fabric s'intègre nativement avec :
- **Azure** : synchrone avec Azure Data Lake Storage, Azure SQL, Azure Synapse.
- **Snowflake** : connectors ODBC/JDBC, ou federation via Denodo.
- **Databricks** : exchange de données via Delta Lake sharing ou connectors tiers.
- **SAP** : extraction via SAP Data Services ou connectors JDBC/ODBC.

## Pièges

- **Coûts de capacités** : une capacité Fabric est partagée entre tous les workloads ; un workload gourmand (ex. refresh Power BI massif) peut impacter les autres.
- **Vendor lock-in** : Fabric pousse vers l'écosystème Microsoft (Power BI, Azure AD, Dynamics 365) ; la migration vers d'autres plateformes peut nécessiter des adaptations.
- **Limites de capacités** : les capacités Fabric ont des limites techniques (taille des notebooks, mémoire, concurrence) qui doivent être prises en compte dans la conception.

## Renvois

- Calculateur de coût : `scripts/cout_plateformes.py --plateforme fabric`
- Patrons associés : Medallion (architecture lakehouse native avec OneLake), Outbox/Inbox (via Data Factory pipelines).
