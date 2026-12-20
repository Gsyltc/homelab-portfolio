# Référence — Guide de choix et d'intégration des plateformes

Objectif : choisir la (ou les) plateforme(s) data en un seul lecture, sans charger
les six fiches `plateformes/<nom>.md`. Ce fichier est l'entrée de comparaison ;
une fiche individuelle ne se charge que pour le approfondissement d'une
plateforme retenue en short-list.

## Tableau de sélection rapide

| Plateforme | Cas d'usage les mieux adaptés | Simplicité d'intégration | Sécurité / gouvernance native | Pièges principaux | Intégrations natives |
|-----------|-------------------------------|--------------------------|------------------------------|-------------------|----------------------|
| **Microsoft Fabric** | Organisation déjà Microsoft (M365, Azure, Dynamics) ; analytics self-service Power BI ; lakehouse unifié OneLake ; pipelines low-code | **Élevée** dans l'écosystème Microsoft (SSO Entra ID, connecteurs natifs) ; faible en hors-Microsoft | Bonne : RBAC/ABAC via Microsoft Purview, chiffrement Azure, conformité héritée d'Azure | Coûts de capacités partagées entre workloads ; vendor lock-in Microsoft ; limites techniques de capacité | Azure (ADLS Gen2, SQL, Synapse), Power BI natif, Snowflake/Databricks/SAP par connecteurs ou Denodo |
| **Snowflake** | Data warehouse cloud multi-organisations ; partage de données sans copie entre entités ; isolation de workloads par virtual warehouse | **Élevée** : connecteurs JDBC/ODBC standards, écosystème tiers riche (Fivetran, Airbyte, dbt) | Bonne : contrôle d'accès granulaire, data sharing sans copie, time travel ; gouvernance à définir côté client | Coûts imprévisibles sans gouvernance des warehouses (auto-suspend obligatoire) ; gouvernance du partage à cadrer | Fabric, Databricks (Delta sharing, Snowpark), SAP (Data Services, JDBC/ODBC), Denodo (fédération) |
| **Databricks** | Big data / Spark massif ; machine learning et IA à grande échelle ; lakehouse Delta Lake + Unity Catalog | **Moyenne** : excellente en Python/Spark, plus technique hors de cet écosystème | Bonne via Unity Catalog (gouvernance multi-cloud), mais configuration soignée requise pour éviter les accès non maîtrisés | Coûts de clusters all-purpose mal configurés ; Photon engine augmentant le coût par DBU ; Unity Catalog à bien paramétrer | Azure (ADLS Gen2, Synapse, Fabric via Delta sharing), Snowflake (Delta sharing, connecteurs tiers), SAP (Data Services, JDBC/ODBC), Denodo |
| **SAP (HANA / Datasphere / BW)** | Analytique temps réel sur données ERP ; reporting métier SAP ; embedded analytics (Fiori, Analytics Cloud) | **Faible en hors-SAP** : nécessite connecteurs spécifiques ou outils tiers (Data Services, Denodo) ; élevée dans l'écosystème SAP | Bonne dans l'écosystème SAP (autorisations HANA héritées de l'ERP) ; hétérogène au-delà | Vendor lock-in fort ; coût mémoire in-memory élevé ; complexité d'intégration non-SAP | Snowflake, Fabric, Databricks (connecteurs/Data Services), Denodo (fédération au-dessus de HANA/Datasphere) |
| **Denodo** (virtualisation) | Data fabric : accéder aux données sans les déplacer ; fédérer des sources hétérogènes (SAP, Oracle, SQL Server, APIs, fichiers) ; réduire copies et latence d'intégration | **Moyenne** : connecteurs nombreux mais la couche ajoutée complexifie chaque intégration | Bonne : gouvernance centralisée au-dessus des sources ; granularité fine (row/column level) à configurer soigneusement | Latence ajoutée par la virtualisation ; cache obsolète si invalidation mal réglée ; gouvernance fine complexe | Fédère Snowflake, Fabric, Databricks (Delta Lake), SAP HANA/Datasphere — c'est son rôle : s'installer au-dessus de tous |
| **IBM Guardium** (+ BigID, Collibra, Immuta, Varonis) | Couche de gouvernance/sécurité au-dessus de bases existantes : classification PII/PCI/PHI, contrôle d'accès granulaire, détection d'anomalies (UEBA), conformité RGPD/HIPAA/PCI DSS | **Moyenne** : s'installe au-dessus des plateformes existantes ; agents à déployer et maintenir | C'est sa fonction : classification automatique, UEBA, conformité réglementaire | Surcharge des bases surveillées par les agents ; faux positifs UEBA sans réglage fin des seuils ; coûts cachés de déploiement/maintenance | Snowflake (agents/connexions API), Fabric (via Purview ou connecteurs), Databricks (Unity Catalog), SAP HANA (JDBC/ODBC) |

## Matrice d'intégrations inter-plateformes

Mécanismes concrets pour relier deux plateformes (symétrique : la ligne A→B
implique B→A par le même mécanisme ou son équivalent) :

| De → Vers | Mécanisme principal | Alternative |
|-----------|--------------------|-------------|
| Fabric ↔ Azure | Natif (ADLS Gen2, Azure SQL, Synapse) | — |
| Fabric ↔ Snowflake / Databricks | Connecteurs ODBC/JDBC ; Delta Lake sharing (Databricks) | Fédérer via Denodo |
| Fabric ↔ SAP | Connecteurs JDBC/ODBC | SAP Data Services ; Denodo |
| Snowflake ↔ Databricks | Delta Lake sharing ; external tables ; Snowpark | Connecteurs tiers (Fivetran, Airbyte) |
| Snowflake / Databricks ↔ SAP | SAP Data Services ; JDBC/ODBC | Denodo (fédération au-dessus de HANA/Datasphere) |
| Toute plateforme ↔ Denodo | Denodo fédère en lecture (virtualisation), sans copie | — |
| Guardium → toute base | Agents déployés sur les bases/warehouses ou connexions API | Unity Catalog / Purview selon l'écosystème |

**Règle de décision d'intégration** : dans un écosystème unique (tout Microsoft,
tout SAP), préférer l'intégration native — la simplicité y est maximale. En
multi-plateforme, deux stratégies : (1) connecteurs pairs à pair si peu de
liaisons, (2) Denodo comme couche de fédération si le nombre de sources ou
d'hétérogénéité grandit (évite les N×N de connecteurs, au prix d'une latence
ajoutée).

## Sélection en trois critères

L'issue de départ vise trois critères : **simplicité d'intégration**,
**sécurité**, **cas d'usage les mieux adaptés**. Lecture rapide :

1. **Cas d'usage d'abord** — le tableau ci-dessus élimine d'emblée les options
   hors sujet (ex. Guardium n'est pas un warehouse ; Denodo ne stocke pas).
2. **Simplicité d'intégration** — pondérer par l'écosystème existant du client :
   une organisation Microsoft obtient la simplicité maximale avec Fabric ; une
   organisation SAP avec HANA/Datasphere ; hors de ces écosystèmes, Snowflake est
   le plus « neutre » (JDBC/ODBC standards, connecteurs tiers riches).
3. **Sécurité** — comparer la sécurité *native* (contrôle d'accès, chiffrement,
   conformité) plutôt que déclarative : Fabric/Purview, Snowflake (ACCès
   granulaire + partage sans copie), Databricks (Unity Catalog), Guardium comme
   couche dédiée si la conformité (RGPD, loi 25, PCI DSS) est le driver
   principal. Voir `references/protection-donnees.md` pour les obligations
   réglementaires applicables.

Pour une décision formelle et traçable (poids, notes justifiées, TCO), suivre la
méthode complète : `references/aide-a-la-decision.md` + gabarit
`gabarits/matrice-decision-donnees.md`. Le critère « Sécurité » y est désormais
une ligne de matrice à part entière (en plus de « Gouvernance et conformité »).

Pour un scoring assisté par Laya (questions par critère × plateforme, une seule
passe, agrégation pondérée déterministe, échec fermé) :
`scripts/scoring_plateformes.py` avec le contrat
`scripts/plateformes/scoring-plateformes.questions.json` — voir « Scripts » du
`SKILL.md`. Laya classe, l'humain décide.

## Renvois

- Fiches détaillées : `plateformes/<nom>.md` (une par plateforme).
- Méthode de décision pondérée complète : `references/aide-a-la-decision.md`.
- Matrice prête à remplir : `gabarits/matrice-decision-donnees.md`.
- Calculateur TCO : `scripts/cout_plateformes.py`.
- Obligations réglementaires : `references/protection-donnees.md`.
- Scoring assisté : `scripts/scoring_plateformes.py` + contrat `scripts/plateformes/scoring-plateformes.questions.json` (skill `laya` en dépendance d'exécution, échec fermé).