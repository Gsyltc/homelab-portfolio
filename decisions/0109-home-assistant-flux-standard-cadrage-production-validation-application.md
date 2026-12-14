---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Expert Home Assistant
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: "0014-scopes-homelab-et-axes-depth-verification, 0079-domaine-detecte-en-initialisation-route-en-ideation, 0086-deux-interventions-humaines-en-production, 0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central, 0091-phase-deploiement-distincte-de-la-validation, 0102-scopes-des-stages-avant-la-detection-du-scope, 0108-n8n-flux-standard-cadrage-production-validation-application"
superseded_by: ""
---

# Home Assistant : flux standard, du triage au déploiement, avec écriture et lecture distinctes

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : la branche Home Assistant tient en un seul stage de Production. L'Expert Home Assistant propose, le Tech Lead vérifie, l'humain valide, puis l'Expert modifie Home Assistant via le MCP officiel. L'action réelle précède la validation granulaire de l'ensemble.
- **Technique** : ce stage vaut `human_gate: explicit`, au-dessus du plafond `granular` de la Production ([ADR-0087](0087-human-gate-sollicitation-emise.md)). Un écart `gate-plafond` est toléré dans `stage-lint.json`.
- **Technique** : `human-granular-validation` couvre aussi le scope `home-assistant`. L'humain est sollicité deux fois pour une même demande.
- **Technique** : sous `home-assistant`, `human-granular-validation` requiert `central-quality-control` et `security-delegation`, inactifs sur ce scope ([ADR-0088](0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central.md)). Il consomme `controle_qualite_central_go` en `required: true`, jamais produit.
- **Technique** : `home-assistant-branch` consomme `intention_perimetre_approuves` en `required: true`. Ce stage n'existe pas sous le scope : `intent-scope-approval` exclut `home-assistant`. L'artefact n'est jamais produit. Le stage requiert aussi `domain-triage`, conditionnel.
- **Technique** : après `domain-triage`, une demande Home Assistant est déléguée à l'Expert avant `intent-capture`, `scope-detection` et `intent-scope-approval` ([ADR-0079](0079-domaine-detecte-en-initialisation-route-en-ideation.md)). Le scope `home-assistant` ne distingue ni l'ajout, ni la modification, ni la commande, ni l'analyse. Aucun Cadrage n'aide à cibler la demande ni à en montrer les impacts. Aucune lecture MCP n'a lieu avant la Production : l'élément visé n'est ni détecté ni documenté avant la proposition.
- **Technique** : le flux n8n a déjà reçu cette séparation ([ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md)). Les phases ont un rôle unique ([ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md)). La branche Home Assistant est restée hors périmètre.
- **Métier** : aucune modification réelle avant la validation granulaire. Le Tech Lead n'exécute aucune tâche Home Assistant. Les modifications agissent sur une installation domotique, donc sur des appareils physiques. Une automatisation modifiée porte l'étiquette `IA Optimized`.
- **Organisation / humain** : le Responsable de la plateforme veut la même recette que pour n8n : flux standard, intention capturée et approuvée, demande ciblée au Cadrage avec suggestions et impacts, application sur autorisation avec annulation au premier échec.
- **Tension** : intention approuvée et demande ciblée avant toute action ⇄ effets physiques que l'annulation ne défait pas toujours.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun appel MCP en écriture hors Déploiement, ni sans autorisation préalable | must (3) |
| CRI-002 | Aucune sollicitation humaine redondante : QUOI à l'Idéation, cible et suggestions au Cadrage, appels à la Validation | must (3) |
| CRI-003 | Liste appliquée = liste autorisée, contrôlable | must (3) |
| CRI-004 | Gate de chaque stage au plus égal au plafond de sa phase | should (2) |
| CRI-005 | Graphe de dépendance exact sous chaque scope Home Assistant | should (2) |
| CRI-006 | Coût de migration faible | nice-to-have (1) |
| CRI-007 | Nature détectée par les stages standard, sans que le Tech Lead lise ou analyse de contenu Home Assistant | must (3) |
| CRI-008 | Intention approuvée et demande ciblée sur la documentation de l'élément existant, avec impacts et suggestions, avant toute production | must (3) |

## Décision

Une demande Home Assistant suit le flux standard, comme n8n : triage, intention, scope, documentation de l'élément, approbation, Cadrage, Production, Validation, Déploiement. Le scope `home-assistant` est scindé en `home-assistant-ecriture` et `home-assistant-lecture`. `home-assistant-branch` est remplacé par quatre stages.

1. **Idéation : mêmes stages que pour une stack**
   - `domain-triage` : inchangé, sauf la sortie du domaine `home-assistant`. Il décide toujours le domaine, mais ne délègue plus à l'Expert : la demande poursuit l'Idéation. L'étiquette de domaine Home Assistant est posée comme aujourd'hui. Pour une demande ambiguë, la recherche d'existence d'une automatisation (MCP Home Assistant, existence seule) reste inchangée.
   - `intent-capture` : l'intention est reformulée d'après le libellé seul.
   - `scope-detection` : sous le domaine `home-assistant`, le scope est détecté par un objet (`automatisation`, `scène`, `script`, `entité`, `appareil`) associé à un verbe.
     - `home-assistant-ecriture` : ajout, création, modification, suppression, activation, désactivation, commande d'un appareil. Exemple : « Modifier l'automatisation du salon … ».
     - `home-assistant-lecture` : analyse, diagnostic, état, historique, optimisation sans changement demandé. Exemple : « Analyse l'automatisation du salon … ».
     - Doute (objet absent, verbes contradictoires ou absents) : `home-assistant-lecture` proposé, avec `scope_a_arbitrer`. La ligne de scope est alors une décision du gate léger.
   - `home-assistant-documentation` (nouveau, scopes `home-assistant-ecriture` et `home-assistant-lecture`, Expert Home Assistant) : lecture MCP seule, systématique sur toute demande routée vers Home Assistant.
     - Condition : `routage_domaine_decide` = `home-assistant`. Aucune lecture pour un autre domaine ; la recherche d'existence du triage ambigu reste la seule autre lecture MCP Home Assistant.
     - Domaine `home-assistant` tranché au gate léger : le stage s'exécute après ce gate, sans ligne d'élément.
     - Détecte si l'élément visé existe, d'après le nom ou la référence du libellé.
     - Élément existant : le documente, limité à cet élément et à ses dépendances directes (objet, entités et états, attributs, configuration, déclencheurs, conditions, actions, dépendances, historique récent, points de défaillance). Aucun secret : ni jeton, ni URL interne.
     - Produit `documentation_home_assistant`. Cette lecture est unique : le Cadrage et la Production s'appuient sur elle, sans relire l'élément.
     - Élément introuvable, plusieurs correspondances ou incohérence avec le scope (création d'un élément existant, modification ou analyse d'un élément introuvable) : ligne d'élément du gate léger.
     - `human_gate: none`, `summary_confirmation: required`.
   - `intent-scope-approval` : comme pour une stack, posté seulement s'il reste une décision de QUOI. Sinon, les éléments déduits sont validés au premier message du Cadrage. Pas de ligne de cible. Sous `home-assistant-lecture`, aucun Cadrage : les éléments déduits sont consignés sur l'issue, sans effet d'écriture.
   - Garde-fous : le Tech Lead n'exécute aucune tâche Home Assistant, ne lit ni n'analyse aucun contenu Home Assistant. Aucune règle apprise ne les lève. L'Expert Home Assistant intervient dès `home-assistant-documentation`, en lecture seule.
2. **Cadrage : `home-assistant-proposal`** (scope `home-assistant-ecriture`, Expert Home Assistant)
   - Aucune lecture MCP. `human_gate: granular` : un message, une décision Keep / Modify / Redo par élément. Le Tech Lead relaie sans analyser. Il reprend en tête les éléments déduits de l'Idéation et confirme le scope, comme `required-parameters-collection`.
   - S'appuie sur `documentation_home_assistant` seule. Cible la demande : élément concerné, existant ou à créer, et périmètre.
   - Élément existant : définit les éléments à modifier ou à corriger face à la documentation, précise le cadrage, et montre les ruptures et enjeux (automatisations, scènes et scripts dépendants, entités partagées, appareils physiques actionnés, déclenchements en cours).
   - Création ou modification : pour et contre, pistes d'amélioration.
   - Produit `cadrage_home_assistant` : cible, éléments à modifier ou corriger, suggestions retenues. Aucun secret.
3. **Production : `home-assistant-produce`** (scopes `home-assistant-ecriture` et `home-assistant-lecture`, Expert Home Assistant)
   - Aucune lecture MCP : s'appuie sur `documentation_home_assistant`. `human_gate: none`, `summary_confirmation: required` : le Tech Lead confirme le résumé, ce qui remplace sa vérification.
   - `home-assistant-ecriture` : s'appuie sur `documentation_home_assistant` et `cadrage_home_assistant`. Produit `proposition_home_assistant` en trois parties :
     - les modifications apportées, en puces ;
     - un diagramme Archify (type `workflow`) du nouvel élément (déclencheurs, conditions, actions), conforme à la charte graphique Home Assistant, joint en fichier ;
     - la liste ordonnée des appels MCP d'écriture prévus (opération, élément cible, contenu du changement), chacun avec son appel d'annulation. La pose de l'étiquette `IA Optimized` sur une automatisation existante modifiée y figure. Un appel sans annulation fiable est signalé.
   - `home-assistant-lecture` : produit `proposition_home_assistant` sous forme de rapport d'analyse, liste d'appels vide, d'après `documentation_home_assistant` seule. Le rapport signale tout changement utile.
4. **Changement de scope après une analyse** : l'humain demande la modification sur l'issue, y compris rouverte après la clôture. Le scope passe à `home-assistant-ecriture`, sans nouveau gate léger : la demande humaine vaut confirmation. Le Tech Lead relance au Cadrage, sur la base du rapport. Seul l'humain fait passer de lecture à écriture : l'Expert Home Assistant n'écrit jamais.
5. **Validation : `human-granular-validation`** (scope `home-assistant-ecriture`)
   - Voie `home-assistant-ecriture` : modifications, diagramme et appels sont présentés ; une décision Keep / Modify / Redo par appel prévu, annulation comprise. Le Tech Lead relaie la proposition sans l'analyser.
   - L'activation d'une automatisation créée ou modifiée est une décision à part. Proposition par défaut : non. Absence de réponse = non. Sur « non », l'appel d'activation est retiré de la liste autorisée.
   - Produit `autorisation_appels_home_assistant` : appels retenus, avec leurs annulations, et empreinte `sha256` de la liste. Une liste modifiée après l'accord annule l'autorisation.
   - Modify ou Redo : retour à `home-assistant-produce`.
6. **Déploiement : `home-assistant-application`** (scope `home-assistant-ecriture`, Expert Home Assistant)
   - `human_gate: none`. Consomme `autorisation_appels_home_assistant` et `proposition_home_assistant` en `required: true`.
   - Exécute dans l'ordre exactement la liste autorisée. Avant chaque appel, relit l'état de l'élément cible ; tout écart avec la proposition compte comme un échec.
   - **Premier échec : annulation de tous les appels déjà passés**, par leurs appels d'annulation autorisés, dans l'ordre inverse. Issue bloquée ; appels exécutés, annulés et non exécutés consignés. Si une annulation échoue : arrêt, issue bloquée, état réel des éléments consigné pour l'humain. Une nouvelle tentative exige une nouvelle autorisation.
   - Relit l'état des entités pour confirmer l'effet réel, puis applique le geste de fin de mission : `appliqué` ou `bloqué`.
7. **Dépendances** ([ADR-0098](0098-voies-exclusives-requires-stage-any-of.md)), voies nommées comme les scopes
   - `home-assistant-documentation` : `requires_stage: [domain-triage, intent-capture, scope-detection]`, sur `routage_domaine_decide`, `intention_capturee` et `scope_propose`.
   - `home-assistant-proposal` : `requires_stage: [intent-scope-approval, home-assistant-documentation]`, `documentation_home_assistant` en `required: true`, plus les entrées de `required-parameters-collection` (scope proposé, éléments déduits). `intention_perimetre_approuves` est désormais produit sous ce scope.
   - `home-assistant-produce` : `requires_stage: [home-assistant-documentation]`, `documentation_home_assistant` en `required: true`. Voies `home-assistant-ecriture` (`home-assistant-proposal`, `cadrage_home_assistant`) et `home-assistant-lecture` (`scope-detection`, `scope_propose`).
   - `human-granular-validation` : voies `standard` (`central-quality-control`, `security-delegation`), `n8n-ecriture` et `home-assistant-ecriture` (`home-assistant-produce`). `controle_qualite_central_go` et `controle_securite_posture` restent en `required_on: [standard]`, `proposition_home_assistant` passe en `required_on: [home-assistant-ecriture]`.
   - `closure` : voie `home-assistant-ecriture` sur `human-granular-validation` et `home-assistant-application` (`modification_home_assistant_appliquee`, qui remplace `modification_home_assistant_proposee_ou_appliquee`) ; voie `home-assistant-lecture` sur `home-assistant-produce` (`proposition_home_assistant`).
   - Gates : `proposition_home_assistant` (`phase3-phase4`), `autorisation_appels_home_assistant` (`phase4-phase5`, `home-assistant-ecriture`), `modification_home_assistant_appliquee` (`phase5-cloture`, `home-assistant-ecriture`) et `documentation_home_assistant` (`phase1-sortie`, scopes Home Assistant) en `conditional_on_scope`.
8. **Inchangés** : séquence proposition, vérification, validation, modification (désormais sur quatre phases), MCP officiel, étiquette `IA Optimized`, geste de fin de mission, `central-quality-control` hors scopes Home Assistant, recherche d'existence du triage ambigu.
9. **Hors périmètre** : la branche n8n, traitée par l'[ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md).

Justification : les demandes Home Assistant, n8n et stack partagent les stages d'Idéation. L'élément est documenté dès l'Idéation, et le Cadrage de l'écriture s'en sert pour cibler la demande et en montrer les impacts. Chaque phase ne fait que son rôle, et l'application ne peut ni élargir ni modifier la liste validée.

## Conséquences

### Positives

- **POS-001** : aucun appel MCP en écriture avant la validation granulaire.
- **POS-002** : chaque sollicitation porte un objet distinct : QUOI, cible et suggestions, appels.
- **POS-003** : les stages respectent le plafond de leur phase. L'écart `gate-plafond` toléré disparaît.
- **POS-004** : le graphe est exact sous les scopes Home Assistant : plus de prérequis inactif, plus de `consumes` jamais produit.
- **POS-005** : l'application est traçable à une autorisation, avec empreinte de la liste.
- **POS-006** : un échec laisse l'installation dans son état d'origine, ou en signale l'écart.
- **POS-007** : une analyse Home Assistant n'engage ni Cadrage, ni validation, ni application.
- **POS-008** : l'élément existant est détecté et documenté avant le Cadrage. L'humain voit, avant toute production, les changements, les ruptures, les pour et contre et les pistes d'amélioration.
- **POS-009** : n8n et Home Assistant suivent la même forme, avec les mêmes stages d'Idéation que les stacks.

### Négatives

- **NEG-001** : quatre fiches au lieu d'une, et quatre missions pour l'Expert Home Assistant. *Mitigation* : chaque stage consomme l'artefact du précédent, sans nouvelle analyse.
- **NEG-002** : l'annulation ne défait pas les effets physiques (appareil déjà actionné, serrure, alarme, volet) ni un déclenchement déjà exécuté. *Mitigation* : l'annulation est listée et autorisée avec chaque appel ; l'appel sans annulation fiable est signalé à la validation.
- **NEG-003** : l'état de l'installation peut dériver entre l'accord et l'application (événement, action manuelle). *Mitigation* : état relu avant chaque appel, empreinte de la liste.
- **NEG-004** : aucune revue indépendante des modifications Home Assistant n'est ajoutée ([ADR-0088](0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central.md), NEG-005). Le contrôle reste le Cadrage, la confirmation du résumé par le Tech Lead et la validation humaine.
- **NEG-005** : un scope mal détecté sur le libellé. Une écriture prise pour une lecture n'est pas réalisée et coûte un échange de plus. *Mitigation* : le défaut `home-assistant-lecture` n'engage aucune écriture ; le doute devient une décision du gate léger.
- **NEG-006** : sous `home-assistant-lecture`, le scope déduit n'est validé par aucun gate avant l'analyse. *Mitigation* : l'analyse n'a aucun effet d'écriture ; l'humain demande la modification après le rapport.
- **NEG-007** : une commande ponctuelle d'appareil (« allume la lampe ») traverse tout le flux : documentation, Cadrage, validation, application. *Mitigation* : aucune ; le coût est assumé pour tenir la règle « aucune modification sans validation granulaire ».
- **NEG-008** : la lecture MCP est systématique sur toute demande routée vers Home Assistant, y compris celle que le gate léger corrigera ou abandonnera. *Mitigation* : lecture seule, sans effet sur l'installation ; elle évite toute relecture ensuite.
- **NEG-009** : la suppression de `home-assistant-branch` et du scope `home-assistant` casse des renvois. *Mitigation* : `stage_lint.py` en mode strict et recherche d'occurrences (IMP-009).

## Alternatives étudiées

### ALT-001 - Conserver un stage unique en Production

Statu quo : proposition, validation et application dans `home-assistant-branch`.

**Raison du rejet** : l'application précède la validation granulaire, le gate dépasse le plafond, l'humain est sollicité deux fois et le graphe reste inexact.

### ALT-002 - Un stage unique déplacé en Validation

Proposition et application dans un stage de Validation, après le gate explicite.

**Raison du rejet** : une action réelle a lieu en Validation, contre le rôle de la phase. Le stage ne consomme aucune autorisation : la frontière n'est pas contrôlable par le lint.

### ALT-003 - Trois stages, branche autonome conservée

Proposition, validation et application séparées, mais le scope `home-assistant` reste unique et la demande est déléguée à l'Expert juste après le triage, sans Idéation ni Cadrage.

**Raison du rejet** : aucune intention approuvée, aucune distinction écriture / lecture, aucun ciblage ni suggestion avant la proposition, et le graphe garde un `consumes` jamais produit.

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | −3 | 0 |
| CRI-002 | 3 | 0 | −3 | 0 | −3 |
| CRI-003 | 3 | 0 | −3 | −3 | 0 |
| CRI-004 | 2 | 0 | −2 | 0 | 0 |
| CRI-005 | 2 | 0 | −2 | −2 | 0 |
| CRI-006 | 1 | 0 | +1 | +1 | +1 |
| CRI-007 | 3 | 0 | −3 | −3 | −3 |
| CRI-008 | 3 | 0 | −3 | −3 | −3 |
| **Total** | | **0** | **−18** | **−13** | **−8** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : amender par ajout à l'historique les ADR-0014 (scope `home-assistant` scindé), ADR-0079 (délégation Home Assistant avant Idéation remplacée), ADR-0086 (point 6), ADR-0088 (NEG-005), ADR-0091 (hors périmètre), ADR-0102 (scopes des stages, gate `phase1-sortie`) et ADR-0108 (point 9). `stage-definition` : retirer Home Assistant de l'exception du rôle de la Production.
- **IMP-002** : `domain-triage` : domaine `home-assistant` sans délégation à l'Expert, garde-fous étendus à Home Assistant, étiquette de domaine conservée.
- **IMP-003** : scopes : créer `scopes/home-assistant-ecriture.md` et `scopes/home-assistant-lecture.md` (objets et verbes), supprimer `scopes/home-assistant.md`. `scope-detection` (détection sous le domaine `home-assistant`), `intent-capture` (renvois), `intent-scope-approval` (scopes, voie `home-assistant`, ligne d'élément), `scopes-and-axes` (tableau, matrice, priorité), `gates.md` (`phase1-sortie`) et `stage-lint.json` (`route_scopes`).
- **IMP-004** : créer `ideation/home-assistant-documentation.md`, `cadrage/home-assistant-proposal.md`, `production/home-assistant-produce.md` et `deploiement/home-assistant-application.md` ; supprimer `home-assistant-branch.md`. Définir la charte graphique Home Assistant du diagramme dans un fichier de référence (modèle : `protocols/n8n-diagramme-charte.md`), relevée sur des exemples d'éditeur d'automatisations fournis par le Responsable. Ajouter la skill `archify` aux `skills` de `agents/home-assistant-expert-agent` (référence : `project-defaults/references/archify.md` du plugin `architecture-assistant`, installation depuis la source officielle seulement).
- **IMP-005** : `human-granular-validation` : voie `home-assistant-ecriture`, `produces`, `consumes`, section de la voie (Steps 1 à 5). `workspace-resolved` sans objet sous ce scope ; message de notification adapté.
- **IMP-006** : `closure` (voies, `consumes`, Step 1.2, suppression de `proposition_home_assistant` et `autorisation_appels_home_assistant`), `conductor` (tableau des phases, règles absolues, diagramme de séquence, reprise au Cadrage sur demande humaine), `gates.md` (`phase3-phase4`, `phase4-phase5`, `phase5-cloture`).
- **IMP-007** : `governance-security` (rôle de l'Expert Home Assistant, garde-fous), `agents/home-assistant-expert-agent` (méthode : documentation, Cadrage, Production, application sur autorisation, annulation).
- **IMP-008** : `stage-lint.json` : retirer les tolérances `gate-plafond` et `scope-prerequis` de `home-assistant-branch`. Compléter les tests de `stage_lint.py`.
- **IMP-009** : consigner au `CHANGELOG.md`. `stage_lint.py --strict` et tests sans écart, puis recherche des occurrences de `home-assistant-branch`, `modification_home_assistant_proposee_ou_appliquee` et du scope `home-assistant` seul.

## Historique des amendements

- 2026-12-13 : aucune voie courte pour la commande ponctuelle d'un appareil. Elle suit le flux complet (NEG-007 confirmé).
- 2026-12-13 : IMP-004 précisée. Aucune charte propre à Home Assistant. La charte du diagramme n8n devient générique et sert aux flux n8n et Home Assistant (un fichier de référence unique).
- 2026-12-14 : domaine tranché au gate léger. Le stage de documentation ne s'exécute plus « après ce gate, sans ligne » : il s'exécute après la réponse à la ligne de domaine, et la ligne d'élément est présentée à la seconde présentation du même gate ([ADR-0110](0110-domaine-a-arbitrer-deux-presentations-dans-un-seul-gate-leger.md)).
- 2026-12-14 : décision 7 (`home-assistant-proposal`) : `intention_perimetre_approuves` n'est pas « produit sous ce scope » sans gate léger posté (`intent-scope-approval` consigne alors `elements_deduits_ideation`). Le stage la consomme en `required: false`, comme `n8n-proposal` : `documentation_home_assistant` et `scope_propose` requis ; `intention_perimetre_approuves`, `scope_confirme` et `elements_deduits_ideation` facultatifs.

## Références

- **REF-001** : [ADR-0014 - Scopes Homelab et axes Depth / Stratégie de vérification](0014-scopes-homelab-et-axes-depth-verification.md)
- **REF-002** : [ADR-0079 - Domaine détecté en Initialisation, routé en Idéation](0079-domaine-detecte-en-initialisation-route-en-ideation.md)
- **REF-003** : [ADR-0086 - Deux interventions humaines en Production, aucune autre](0086-deux-interventions-humaines-en-production.md)
- **REF-004** : [ADR-0087 - `human_gate` décrit la sollicitation émise par le stage](0087-human-gate-sollicitation-emise.md)
- **REF-005** : [ADR-0088 - Synthèse et branchement absorbés par le contrôle qualité central](0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central.md)
- **REF-006** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-007** : [ADR-0098 - Voies exclusives : `requires_stage_any_of`](0098-voies-exclusives-requires-stage-any-of.md)
- **REF-008** : [ADR-0102 - Scopes des stages exécutés avant la détection du scope](0102-scopes-des-stages-avant-la-detection-du-scope.md)
- **REF-009** : [ADR-0108 - n8n : flux standard, du triage au déploiement](0108-n8n-flux-standard-cadrage-production-validation-application.md)
