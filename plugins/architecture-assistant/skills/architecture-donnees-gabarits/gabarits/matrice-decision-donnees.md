# Gabarit — Matrice de décision pour le choix de plateformes data

## Instructions

Remplir cette matrice pour comparer les options de plateformes data (Snowflake, Microsoft Fabric, Databricks, SAP HANA, Denodo, etc.). Adapter les critères et poids au contexte du projet. Documenter les justifications de chaque note.

## Matrice de décision pondérée

| Critère | Poids | Option 1 : _____________ | Option 2 : _____________ | Option 3 : _____________ |
|---------|-------|--------------------------|--------------------------|--------------------------|
| **Coût total (TCO)** | ____ % | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ |
| **Performance** | ____ % | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ |
| **Facilité d'intégration** | ____ % | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ |
| **Gouvernance et conformité** | ____ % | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ |
| **Sécurité** | ____ % | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ |
| **Écosystème et communauté** | ____ % | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ |
| **Vendor lock-in** | ____ % | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ |
| **Skills internes** | ____ % | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ | ____ /5 — justification : _______________ |
| **Total pondéré** | 100 % | ______ | ______ | ______ |

## Critères suggérés (adapter au contexte)

- **Coût total (TCO)** : licences, infrastructure, maintenance, formation, migration sur 3-5 ans. Utiliser `scripts/cout_plateformes.py` pour estimer.
- **Performance** : latence des requêtes, débit, scalabilité horizontale/verticale.
- **Facilité d'intégration** : intégration avec l'écosystème existant (cloud, ERP, BI, identité).
- **Gouvernance et conformité** : support RGPD, LPRPDE, CCPA, classification des données, contrôle d'accès granulaire.
- **Sécurité** : sécurité native de la plateforme — contrôle d'accès (RBAC/ABAC), chiffrement au repos et en transit, détection d'anomalies, cloisonnement des accès. Comparer les capacités natives, pas déclaratives ; voir `references/choix-plateforme.md` pour la posture par plateforme.
- **Écosystème et communauté** : maturité de la plateforme, documentation, communauté active, support éditeur.
- **Vendor lock-in** : facilité de migration vers une autre plateforme ; dépendance technologique forte.
- **Skills internes** : compétences disponibles en interne ou facilité de recrutement.

## Analyse des coûts / TCO

Pour chaque option, remplir le tableau suivant (utiliser `scripts/cout_plateformes.py` pour les plateformes supportées) :

| Poste de coût | Option 1 | Option 2 | Option 3 |
|---------------|----------|----------|----------|
| Licences (an 1) | ________ | ________ | ________ |
| Infrastructure (an 1) | ________ | ________ | ________ |
| Maintenance (an 1-5) | ________ | ________ | ________ |
| Formation | ________ | ________ | ________ |
| Migration | ________ | ________ | ________ |
| **TCO total (3-5 ans)** | ________ | ________ | ________ |

## Recommandation

**Option recommandée** : _____________

**Justification** : _______________

**Alternatives écartées et raisons** : _______________

**Traçabilité** : cette décision est tracée dans l'ADR `decisions/NNNN-<titre>.md` et dans la documentation du choix de solution du projet.
