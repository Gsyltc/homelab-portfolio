---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Expert n8n, Expert Home Assistant, Spécialiste Déploiement Kestra
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Phase Déploiement distincte de la Validation

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : la phase Validation porte à la fois la validation humaine et les actions réelles sur l'environnement : dépôt des fichiers, écriture Vault, lancement Kestra. Les branches n8n et Home Assistant appliquent leurs appels MCP en Production, avant toute validation granulaire de l'ensemble.
- **Technique** : `file-deposit` écrit les fichiers puis les clés Vault. `version-update-application` écrit la clé `VERSION` et autorise le déploiement. `kestra-deployment` lance le flux. Ces actions sont réparties sur plusieurs stages d'une même phase, sous `human_gate: explicit`.
- **Technique** : la convention `stage-definition` plafonne le gate par phase et interdit de le relever au-dessus. Un stage qui exécute une action déjà autorisée vaut `none` et consomme l'artefact d'autorisation (ADR-0087).
- **Technique** : les clés Vault de type `generable` sont écrites avec le préfixe `to_change-`. L'humain les ajuste dans Vault avant tout lancement Kestra ; le contrôle des valeurs précède l'accord de lancement.
- **Métier** : aucune action réelle n'est exécutée avant la validation granulaire, choix par choix, des actions prévues. Les garde-fous existants restent : écriture Vault en création seule, aucune valeur dans les traces, aucune action autonome.
- **Tension** : actions réelles enchaînées sans interruption ⇄ ajustement humain des valeurs Vault avant le lancement.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Séparation nette entre la validation de conformité et les actions réelles | must (3) |
| CRI-002 | Aucune action réelle sans autorisation granulaire préalable et traçable | must (3) |
| CRI-003 | Frontière contrôlable entre validation et action (gate de sortie, lint) | should (2) |
| CRI-004 | Coût de migration faible (fiches, renvois, gates) | should (2) |
| CRI-005 | Garde-fous inchangés : création seule dans Vault, aucune valeur dans les traces, aucune action autonome | must (3) |

## Décision

Créer une phase `deploiement` après `validation`. Chaque phase a un seul rôle : la Production crée, la Validation valide, le Déploiement agit.

1. **Production** : crée les artefacts, y compris les propositions n8n et Home Assistant, obtenues en lecture MCP seule.
2. **Validation** : valide la conformité et produit une autorisation par action prévue : dépôt, écriture Vault, lancement Kestra, appels MCP. Aucune action réelle. Les contrôles en lecture seule (valeurs Vault, accès Kestra, répertoire de travail) restent ici, avant l'accord.
3. **Déploiement** : exécute les actions réelles, chacune consommant son autorisation (`required: true`). La liste exécutée est la liste autorisée ; toute liste modifiée après l'accord annule l'accord, tout écart arrête l'exécution. Les contrôles sont rejoués au début de chaque action concernée.
4. **Ordre** : dépôt des fichiers, puis écriture Vault, puis lancement Kestra. Les appels MCP n8n et Home Assistant sont indépendants de cette chaîne et entre eux.
5. **Gate** : `human_gate: none` sur les stages de Déploiement. Exception : `kestra-deployment` garde un gate `explicit`, car l'accord de lancement dépend des valeurs que l'humain ajuste après l'écriture Vault. Le plafond de la phase est `explicit`.
6. **Clôture** : `closure` devient le dernier stage du Déploiement, après toutes les voies. Son contenu et son gate relèvent d'une décision distincte.
7. **Parcours `service-version-update`** : l'acceptation légère reste en Validation ; l'écriture de `VERSION` et le lancement passent en Déploiement.

Justification : la séparation rend chaque action réelle traçable à une autorisation, et rend la frontière entre validation et action contrôlable par un gate de sortie et par le lint.

Hors périmètre, traité par des décisions distinctes : découpe détaillée des stages, extraction du stage d'écriture Vault, branches n8n et Home Assistant, accord unique de lancement.

## Conséquences

### Positives

- **POS-001** : la Validation ne fait plus que valider ; chaque action réelle renvoie à une autorisation précise.
- **POS-002** : les appels MCP n8n et Home Assistant n'ont lieu qu'après la validation granulaire.
- **POS-003** : les actions réelles sont regroupées dans une phase, avec un gate de sortie et un contrôle de lint propres.
- **POS-004** : les stages d'action valent `none`, conformément à l'ADR-0087, sans sollicitation répétée.

### Négatives

- **NEG-001** : une phase de plus. Des fiches changent de dossier, des renvois et des gates de sortie sont à reprendre. *Mitigation* : `stage_lint.py` en mode strict et recherche d'occurrences en fin de mise en œuvre (IMP-006).
- **NEG-002** : le Déploiement n'est pas ininterrompu. L'ajustement humain des valeurs Vault avant le lancement impose un gate `explicit` sur `kestra-deployment`. Le plafond de la phase est donc `explicit`, pas `none`.
- **NEG-003** : l'écart de temps entre l'accord et l'exécution laisse l'état dériver (valeurs Vault, fichiers). *Mitigation* : contrôles rejoués au Déploiement et empreinte `sha256` des livrables.
- **NEG-004** : les ADR-0086 (point 6, branches hors périmètre) et ADR-0087 (plafond par phase) sont à amender. Les décisions ouvertes sur les branches, l'écriture Vault, le parcours version, `kestra-deployment`, `closure` et `gates.md` sont à reformuler.

## Alternatives étudiées

### ALT-001 - Conserver une seule phase Validation

Aucun changement : validation et actions réelles dans la même phase, branches n8n et Home Assistant en Production.

**Raison du rejet** : les appels MCP précèdent la validation granulaire, et la phase mélange deux rôles sous un même gate `explicit`.

### ALT-002 - Stages d'action en fin de Validation, sous `human_gate: none`

Garder la phase, placer les stages d'action en dernier avec un gate `none` et une autorisation en `consumes`.

**Raison du rejet** : aucune frontière de phase entre validation et action. Le gate de sortie et le lint ne peuvent pas la contrôler, et le plafond de la phase reste `explicit`.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | −3 |
| CRI-002 | 3 | 0 | −3 | 0 |
| CRI-003 | 2 | 0 | −2 | −2 |
| CRI-004 | 2 | 0 | +2 | +2 |
| CRI-005 | 3 | 0 | 0 | 0 |
| **Total** | | **0** | **−6** | **−3** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : préalable : les ADR-0086 à 0090 sont appliquées. Amender l'ADR-0086 (point 6) et l'ADR-0087 (plafond par phase) par ajout à leur historique des amendements.
- **IMP-002** : `stage-definition` : ajouter `deploiement` à l'ordre des phases et au tableau des gates ; règle : un stage de Déploiement consomme une autorisation `required: true`. `stage_lint.py` : ordre des phases et règle, avec tests.
- **IMP-003** : créer `homelab/common/stages/deploiement/` et y déplacer les stages d'action (`file-deposit`, `kestra-deployment`, `closure`, parties d'écriture de `version-update-application`), selon les décisions de découpe.
- **IMP-004** : `human-granular-validation` produit une autorisation par action prévue, et couvre de nouveau les scopes `n8n` et `home-assistant`.
- **IMP-005** : `conductor` (tableau des phases, diagramme), `gates.md` (frontières), `rules/phases/validation.md` (RULE-PH-003 vers une règle de phase Déploiement), guides listant les phases. Consigner la livraison au `CHANGELOG.md`.
- **IMP-006** : contrôler `stage_lint.py` en mode strict et les tests, puis rechercher les renvois vers les anciens dossiers.

## Historique des amendements

- 2026-12-13 : branche n8n sortie du hors périmètre par l'[ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md) : appels MCP d'écriture en Déploiement (`n8n-application`), après la validation granulaire. La branche Home Assistant reste hors périmètre.
- 2026-12-13 : branche Home Assistant sortie du hors périmètre par l'[ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md) : appels MCP d'écriture en Déploiement (`home-assistant-application`), après la validation granulaire.
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `superseded_by` vidé, le remplacement étant partiel et l'ADR restant `Accepted` (valeur retirée : ADR-0108, ADR-0109).

## Références

- **REF-001** : [ADR-0018 - Adaptation du modèle conductor / stages / protocols](0018-adaptation-modele-conductor-stages-protocols-homelab.md)
- **REF-002** : [ADR-0057 - Écriture des clés Vault d'une nouvelle stack](0057-ecriture-cles-vault-nouvelle-stack.md)
- **REF-003** : [ADR-0058 - Blocage du déploiement sur valeurs provisoires](0058-blocage-deploiement-valeurs-provisoires.md)
