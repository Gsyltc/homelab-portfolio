---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Expert n8n
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: "0014-scopes-homelab-et-axes-depth-verification, 0079-domaine-detecte-en-initialisation-route-en-ideation, 0086-deux-interventions-humaines-en-production, 0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central, 0091-phase-deploiement-distincte-de-la-validation, 0102-scopes-des-stages-avant-la-detection-du-scope"
superseded_by: ""
---

# n8n : flux standard, du triage au déploiement, avec écriture et lecture distinctes

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : la branche n8n tient en un seul stage de Production. L'Expert n8n propose, le Tech Lead donne son feu vert, l'humain valide, puis l'Expert applique via le MCP n8n. L'action réelle précède la validation granulaire de l'ensemble.
- **Technique** : ce stage vaut `human_gate: explicit`, au-dessus du plafond `granular` de la Production ([ADR-0087](0087-human-gate-sollicitation-emise.md)). Un écart `gate-plafond` est toléré dans `stage-lint.json`.
- **Technique** : `human-granular-validation` couvre aussi le scope `n8n`. L'humain est sollicité deux fois pour une même demande.
- **Technique** : sous `n8n`, `human-granular-validation` requiert `central-quality-control` et `security-delegation`, inactifs sur ce scope ([ADR-0088](0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central.md)). Il consomme `controle_qualite_central_go` en `required: true`, jamais produit.
- **Technique** : deux stages routent le domaine : `n8n-absolute-rule` (n8n explicite) et `domain-triage` (ambigu, conditionnel). Ils produisent deux artefacts (`routage_n8n_decide`, `routage_domaine_decide`). `n8n-branch` les consomme en facultatif et requiert `domain-triage`, conditionnel.
- **Technique** : `n8n-absolute-rule` délègue toute demande n8n avant `intent-capture` et `intent-scope-approval`. Le scope `n8n` n'a qu'un mot-clé (`n8n`) et ne distingue ni l'ajout, ni la modification, ni l'analyse. Aucun Cadrage n'aide à cibler une demande n8n ni à en montrer les impacts. Aucune lecture MCP n'a lieu avant la Production : le flux existant n'est ni détecté ni documenté avant le Cadrage.
- **Technique** : les phases ont un rôle unique ([ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md)). La branche n8n est laissée à une décision distincte.
- **Métier** : aucun appel MCP en écriture avant la validation granulaire. Le Tech Lead n'exécute ni n'analyse aucune tâche n8n. La publication d'un flux exige une confirmation humaine explicite.
- **Organisation / humain** : le Responsable de la plateforme ne veut plus de règle absolue nommée. Il veut un flux standard, avec un triage standard, où l'intention est capturée et approuvée, puis la demande ciblée au Cadrage avec suggestions et impacts.
- **Tension** : intention approuvée et demande ciblée avant toute action ⇄ garde-fous propres à n8n (aucune tâche ni analyse n8n par le Tech Lead).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun appel MCP en écriture hors Déploiement, ni sans autorisation préalable | must (3) |
| CRI-002 | Aucune sollicitation humaine redondante : QUOI à l'Idéation, cible et suggestions au Cadrage, appels à la Validation | must (3) |
| CRI-003 | Liste appliquée = liste autorisée, contrôlable | must (3) |
| CRI-004 | Gate de chaque stage au plus égal au plafond de sa phase | should (2) |
| CRI-005 | Graphe de dépendance exact sous chaque scope n8n | should (2) |
| CRI-006 | Coût de migration faible | nice-to-have (1) |
| CRI-007 | Domaine et nature détectés par les stages standard, sans que le Tech Lead lise ou analyse de contenu n8n | must (3) |
| CRI-008 | Intention approuvée et demande ciblée sur la documentation du flux existant, avec impacts et suggestions, avant toute production | must (3) |

## Décision

Une demande n8n suit le flux standard : triage, intention, scope, documentation du flux, approbation, Cadrage, Production, Validation, Déploiement. Le scope `n8n` est scindé en `n8n-ecriture` et `n8n-lecture`. `n8n-absolute-rule` est supprimée ; `n8n-branch` est remplacé par trois stages.

1. **Idéation : mêmes stages que pour une stack**
   - `domain-triage` : `execution: ALWAYS`, premier stage, sous tous les scopes. Le Tech Lead lit le libellé et le fait `domaine_detecte` de l'Initialisation, puis décide le domaine : `stack`, `n8n` ou `home-assistant`. Une demande ambiguë suit la recherche d'existence actuelle. Il produit `routage_domaine_decide` ; `routage_n8n_decide` est supprimé. Le verrou de stack de `n8n-absolute-rule` passe ici : « en attente » arrête le flux stack, jamais une demande n8n.
   - `intent-capture` : l'intention est reformulée d'après le libellé seul.
   - `scope-detection` : sous le domaine `n8n`, le scope est détecté par les mots-clés `flux` ou `workflow` associés au verbe.
     - `n8n-ecriture` : ajout, création, modification, suppression, publication. Exemple : « Modifier le flux n8n … ».
     - `n8n-lecture` : analyse, diagnostic, optimisation sans changement demandé. Exemple : « Analyse le workflow n8n … ».
     - Doute (mot `flux` / `workflow` absent, verbes contradictoires ou absents) : `n8n-lecture` proposé, avec `scope_a_arbitrer`. La ligne de scope est alors une décision du gate léger.
   - `n8n-documentation` (nouveau, scopes `n8n-ecriture` et `n8n-lecture`, Expert n8n) : lecture MCP seule, systématique sur toute demande routée vers n8n.
     - Condition : `routage_domaine_decide` = `n8n`. Aucune lecture MCP pour un autre domaine : la recherche d'existence du triage ambigu reste la seule lecture MCP des autres cas.
     - Domaine `n8n` tranché au gate léger (cas non tranché du triage) : le stage s'exécute après ce gate, sans ligne de flux.
     - Détecte si le flux existe, d'après le nom ou la référence du libellé.
     - Flux existant : le documente (objet, nœuds et paramètres, connexions, déclencheurs, chaîne de données, dépendances, identifiants référencés par nom, points de défaillance). Aucun secret.
     - Produit `documentation_flux_n8n` : existence et documentation. Cette lecture est unique : le Cadrage et la Production s'appuient sur elle, sans relire le flux.
     - Flux introuvable ou plusieurs correspondances : ligne de flux du gate léger. Il en va de même d'une incohérence avec le scope (création demandée d'un flux existant, modification ou analyse d'un flux introuvable).
     - `human_gate: none`, `summary_confirmation: required`.
   - `intent-scope-approval` : comme pour une stack, posté seulement s'il reste une décision de QUOI. Sinon, les éléments déduits sont validés au premier message du Cadrage. Pas de ligne de cible. Sous `n8n-lecture`, aucun Cadrage : les éléments déduits sont consignés sur l'issue, sans effet d'écriture. Une ligne de flux (voir `n8n-documentation`) est une décision de QUOI.
   - Garde-fous, ex-règle absolue : le Tech Lead n'exécute aucune tâche n8n et ne lit ni n'analyse aucun contenu n8n. Aucune règle apprise ne les lève. L'Expert n8n intervient dès `n8n-documentation`, en lecture seule.
2. **Cadrage : `n8n-proposal`** (scope `n8n-ecriture`, Expert n8n)
   - Aucune lecture MCP : le Cadrage ne relit pas le flux. `human_gate: granular` : un message, une décision Keep / Modify / Redo par élément. Le Tech Lead relaie sans analyser. Il reprend en tête les éléments déduits de l'Idéation et confirme le scope, comme `required-parameters-collection`.
   - S'appuie sur `documentation_flux_n8n` seule. Cible la demande : flux concerné, existant ou à créer, et périmètre.
   - Flux existant : définit les éléments à modifier ou à corriger face à la documentation, précise le cadrage, et montre les ruptures et enjeux (flux dépendants, déclencheurs, identifiants, exécutions en cours).
   - Création ou modification : pour et contre, pistes d'amélioration.
   - Produit `cadrage_n8n` : cible, éléments à modifier ou corriger, suggestions retenues. Aucun secret.
3. **Production : `n8n-produce`** (scopes `n8n-ecriture` et `n8n-lecture`, Expert n8n)
   - Aucune lecture MCP : s'appuie sur `documentation_flux_n8n`. `human_gate: none`, `summary_confirmation: required` : le Tech Lead confirme le résumé, ce qui remplace son feu vert.
   - `n8n-ecriture` : s'appuie sur `documentation_flux_n8n` et `cadrage_n8n`. Produit `proposition_n8n` en trois parties :
     - les modifications apportées, en puces ;
     - un diagramme Archify (type `workflow`) du nouveau flux, conforme à la charte graphique n8n, joint en fichier ;
     - la liste ordonnée des appels MCP d'écriture prévus (opération, flux cible, contenu du changement), chacun avec son appel d'annulation. Un appel sans annulation fiable est signalé.
   - `n8n-lecture` : produit `proposition_n8n` sous forme de rapport d'analyse, liste d'appels vide, d'après `documentation_flux_n8n` seule. Le rapport signale tout changement utile.
4. **Changement de scope après une analyse** : l'humain demande la modification sur l'issue, y compris rouverte après la clôture. Le scope passe à `n8n-ecriture`, sans nouveau gate léger : la demande humaine vaut confirmation. Le Tech Lead relance au Cadrage, sur la base du rapport. Seul l'humain fait passer de lecture à écriture : l'Expert n8n n'écrit jamais.
5. **Validation : `human-granular-validation`** (scope `n8n-ecriture`)
   - Voie `n8n-ecriture` : modifications, diagramme et appels sont présentés ; une décision Keep / Modify / Redo par appel prévu, annulation comprise. Le Tech Lead relaie la proposition sans l'analyser.
   - La publication d'un flux est une décision à part. Proposition par défaut : non. Absence de réponse = non.
   - Produit `autorisation_appels_n8n` : appels retenus, avec leurs annulations, et empreinte `sha256` de la liste. Une liste modifiée après l'accord annule l'autorisation.
   - Modify ou Redo : retour à `n8n-produce`.
6. **Déploiement : `n8n-application`** (scope `n8n-ecriture`, Expert n8n)
   - `human_gate: none`. Consomme `autorisation_appels_n8n` et `proposition_n8n` en `required: true`.
   - Exécute dans l'ordre exactement la liste autorisée. Avant chaque appel, relit l'état du flux cible ; tout écart avec la proposition compte comme un échec.
   - **Premier échec : annulation de tous les appels déjà passés**, par leurs appels d'annulation autorisés, dans l'ordre inverse. Issue bloquée ; appels exécutés, annulés et non exécutés consignés. Si une annulation échoue : arrêt, issue bloquée, état réel des flux consigné pour l'humain. Une nouvelle tentative exige une nouvelle autorisation.
   - Vérifie l'état du flux, puis applique le geste de fin de mission : `appliqué` ou `bloqué`.
7. **Dépendances** ([ADR-0098](0098-voies-exclusives-requires-stage-any-of.md)), voies nommées comme les scopes
   - `n8n-documentation` : `requires_stage: [domain-triage, intent-capture, scope-detection]`, sur `routage_domaine_decide`, `intention_capturee` et `scope_propose`.
   - `n8n-proposal` : `requires_stage: [intent-scope-approval, n8n-documentation]`, `documentation_flux_n8n` en `required: true`, plus les entrées de `required-parameters-collection` (scope proposé, éléments déduits).
   - `n8n-produce` : `requires_stage: [n8n-documentation]`, `documentation_flux_n8n` en `required: true`. Voies `n8n-ecriture` (`n8n-proposal`, `cadrage_n8n`) et `n8n-lecture` (`scope-detection`, `scope_propose`).
   - `human-granular-validation` : voies `standard` (`central-quality-control`, `security-delegation`) et `n8n-ecriture` (`n8n-produce`). `controle_qualite_central_go` et `controle_securite_posture` passent en `required_on: [standard]`, `proposition_n8n` en `required_on: [n8n-ecriture]`.
   - `closure` : voie `n8n-ecriture` sur `human-granular-validation` et `n8n-application` (`flux_n8n_applique`, qui remplace `flux_n8n_propose_ou_applique`) ; voie `n8n-lecture` sur `n8n-produce` (`proposition_n8n`).
   - Gates : `proposition_n8n` (`phase3-phase4`), `autorisation_appels_n8n` (`phase4-phase5`, `n8n-ecriture`) et `flux_n8n_applique` (`phase5-cloture`, `n8n-ecriture`) en `conditional_on_scope`.
8. **Inchangés** : publication sur confirmation humaine explicite, geste de fin de mission, `central-quality-control` hors scopes n8n, recherche d'existence du triage ambigu.
9. **Hors périmètre** : la branche Home Assistant, par une décision distincte de même forme. Le triage la route comme aujourd'hui.

Justification : les demandes n8n et stack partagent les stages d'Idéation. Le flux est documenté dès l'Idéation, et le Cadrage de l'écriture s'en sert pour cibler la demande et en montrer les impacts. Chaque phase ne fait que son rôle, et l'application ne peut ni élargir ni modifier la liste validée.

## Conséquences

### Positives

- **POS-001** : aucun appel MCP en écriture avant la validation granulaire.
- **POS-002** : chaque sollicitation porte un objet distinct : QUOI, cible et suggestions, appels.
- **POS-003** : les stages respectent le plafond de leur phase. L'écart `gate-plafond` toléré disparaît.
- **POS-004** : le graphe est exact sous les scopes n8n : plus de prérequis inactif, plus de `consumes` jamais produit.
- **POS-005** : l'application est traçable à une autorisation, avec empreinte de la liste.
- **POS-009** : un échec laisse les flux dans leur état d'origine, ou en signale l'écart.
- **POS-006** : une analyse n8n n'engage ni Cadrage, ni validation, ni application.
- **POS-007** : un seul stage et un seul artefact de routage de domaine. Le scope porte la distinction écriture / lecture, contrôlée par le lint.
- **POS-008** : le flux existant est détecté et documenté avant le Cadrage. L'humain voit, avant toute production, les changements, les ruptures, les pour et contre et les pistes d'amélioration.

### Négatives

- **NEG-001** : quatre fiches au lieu d'une, et quatre missions pour l'Expert n8n. *Mitigation* : chaque stage consomme l'artefact du précédent, sans nouvelle analyse.
- **NEG-002** : la proposition en lecture seule ne vérifie pas les effets réels d'un flux. *Mitigation* : état relu avant chaque appel, annulation de tout au premier écart.
- **NEG-003** : l'état du flux peut dériver entre l'accord et l'application. *Mitigation* : même contrôle d'état, empreinte de la liste.
- **NEG-004** : aucune revue indépendante des flux n8n n'est ajoutée ([ADR-0088](0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central.md), NEG-005). Le contrôle reste le Cadrage et la validation humaine.
- **NEG-005** : un scope mal détecté sur le libellé. Une écriture prise pour une lecture n'est pas réalisée et coûte un échange de plus. *Mitigation* : le défaut `n8n-lecture` n'engage aucune écriture ; le doute devient une décision du gate léger.
- **NEG-006** : sous `n8n-lecture`, le scope déduit n'est validé par aucun gate avant l'analyse. *Mitigation* : l'analyse n'a aucun effet d'écriture ; l'humain demande la modification après le rapport.
- **NEG-007** : la règle absolue n'existe plus sous ce nom ; ses garde-fous reposent sur la fiche `domain-triage`. *Mitigation* : garde-fous écrits dans la fiche, gouvernance et prompt de l'Expert n8n alignés (IMP-007).
- **NEG-008** : un scope de plus, et une sollicitation granulaire de plus avant la Validation. *Mitigation* : le Cadrage reprend les éléments déduits ; la Validation ne porte que la liste d'appels.
- **NEG-009** : la lecture MCP est systématique sur toute demande routée vers n8n, y compris celle que le gate léger corrigera ou abandonnera. *Mitigation* : lecture seule, sans effet sur l'environnement ; elle évite toute relecture ensuite.
- **NEG-010** : l'annulation exige un appel inverse par appel et n'annule pas les effets externes (exécutions déjà déclenchées, déclencheurs). *Mitigation* : l'annulation est listée et autorisée avec chaque appel ; l'appel sans annulation fiable est signalé à la validation.
- **NEG-011** : la suppression de `n8n-absolute-rule`, de `n8n-branch` et du scope `n8n` casse des renvois. *Mitigation* : `stage_lint.py` en mode strict et recherche d'occurrences (IMP-009).

## Alternatives étudiées

### ALT-001 - Conserver un stage unique en Production

Statu quo : proposition, validation et application dans `n8n-branch`.

**Raison du rejet** : l'application précède la validation granulaire, le gate dépasse le plafond et l'humain est sollicité deux fois.

### ALT-002 - Un stage unique déplacé en Validation

Proposition et application dans un stage de Validation, après le gate explicite.

**Raison du rejet** : une action réelle a lieu en Validation, contre le rôle de la phase. Le stage ne consomme aucune autorisation : la frontière n'est pas contrôlable par le lint.

### ALT-003 - Conserver `n8n-absolute-rule` et le scope `n8n`

La règle absolue détecte la nature des demandes n8n explicites ; `domain-triage` garde les demandes ambiguës. Un seul scope `n8n`, sans Cadrage.

**Raison du rejet** : deux stages et deux artefacts de routage, la nature hors du `scope-detection`, une demande n8n toujours déléguée avant `intent-capture` et `intent-scope-approval`, et aucun ciblage ni suggestion avant la proposition.

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | −3 | 0 |
| CRI-002 | 3 | 0 | −3 | 0 | 0 |
| CRI-003 | 3 | 0 | −3 | −3 | 0 |
| CRI-004 | 2 | 0 | −2 | 0 | 0 |
| CRI-005 | 2 | 0 | 0 | 0 | 0 |
| CRI-006 | 1 | 0 | +1 | +1 | +1 |
| CRI-007 | 3 | 0 | −3 | −3 | −3 |
| CRI-008 | 3 | 0 | −3 | −3 | −3 |
| **Total** | | **0** | **−16** | **−11** | **−5** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : amender par ajout à l'historique les ADR-0014 (scope `n8n` scindé), ADR-0079 (délégation n8n avant tout gate remplacée par le flux standard), ADR-0086 (point 6), ADR-0088 (NEG-005), ADR-0091 (hors périmètre) et ADR-0102 (scopes des stages, gate `phase1-sortie`). `stage-definition` : retirer n8n de l'exception du rôle de la Production et `n8n-absolute-rule` de la liste des stages avant `scope-detection`.
- **IMP-002** : `domain-triage` : `ALWAYS`, `requires_stage` (`stack-detection`, `concurrency-lock-read`), détection du domaine, garde-fous, verrou de stack, Learn. Supprimer `n8n-absolute-rule.md`.
- **IMP-003** : scopes : créer `scopes/n8n-ecriture.md` et `scopes/n8n-lecture.md` (mots-clés `flux`, `workflow` et verbes), supprimer `scopes/n8n.md`. `scope-detection` (détection sous le domaine `n8n`), `intent-capture` (renvois), `intent-scope-approval` (scopes, voies `standard` et `n8n`, ligne de flux), `scopes-and-axes` (tableau, matrice, priorité), `gates.md` (`phase1-sortie`) et `stage-lint.json` (`route_scopes`).
- **IMP-004** : créer `ideation/n8n-documentation.md`, `cadrage/n8n-proposal.md`, `production/n8n-produce.md` et `deploiement/n8n-application.md` ; supprimer `n8n-branch.md`. Définir la charte graphique n8n du diagramme dans un fichier de référence, et ajouter la skill `archify` aux `skills` de `agents/n8n-expert-agent`, pour qu'il produise le diagramme (référence : `project-defaults/references/archify.md` du plugin `architecture-assistant`, installation depuis la source officielle seulement). Charte relevée sur deux exemples d'éditeur n8n en thème sombre : fond anthracite à points ; nœuds carrés arrondis à icône colorée, libellé dessous et sous-libellé `opération: ressource` grisé ; déclencheur à bord gauche très arrondi avec éclair orange ; entrée à encoche, sortie en pastille grise ; liaisons courbes grises, sorties nommées (`true` / `false`, `loop` / `done`) ; sous-nœuds d'un agent IA ronds, reliés en pointillés avec étiquettes (modèle, mémoire, outil). Vérifier qu'Archify rend cette charte, sinon définir un thème dédié.
- **IMP-005** : `human-granular-validation` : voies, `produces`, `consumes`, section de la voie `n8n-ecriture` (Steps 1 à 5). `workspace-resolved` sans objet sous ce scope ; message de notification adapté au flux.
- **IMP-006** : `closure` (voies, `consumes`, Step 1.2), `conductor` (tableau des phases, règles absolues, diagramme, reprise au Cadrage sur demande humaine), `gates.md` (`phase3-phase4`, `phase4-phase5`, `phase5-cloture`).
- **IMP-007** : `governance-security` (règle absolue, rôles), `agents/n8n-expert-agent` (méthode : cadrage, production, application sur autorisation).
- **IMP-008** : `stage-lint.json` : retirer la tolérance `gate-plafond` de `n8n-branch` et ajuster celle de `human-granular-validation`. Compléter les tests de `stage_lint.py`.
- **IMP-009** : consigner au `CHANGELOG.md`. `stage_lint.py --strict` et tests sans écart, puis recherche des occurrences de `n8n-absolute-rule`, `routage_n8n_decide`, `n8n-branch`, `flux_n8n_propose_ou_applique` et du scope `n8n`.

## Historique des amendements

- 2026-12-13 : `domain-triage` ne recherche plus de workflow n8n : seule l'automatisation Home Assistant est recherchée pour une demande ambiguë, le flux n8n l'est par `n8n-documentation` (lecture MCP unique). Sensor `domain-existence` réduit à `HA_MATCH` (`home-assistant`, `hors-home-assistant`). `official-documentation` et `deployment-target-preselection` passent en Idéation, après `domain-triage`, `intent-capture` et `scope-detection`, pour les scopes de stack seulement ; gate `phase1-sortie` les exige sous les scopes de stack.
- 2026-12-13 : décision 9 (branche Home Assistant hors périmètre) traitée par l'[ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md) : flux standard, scopes `home-assistant-ecriture` et `home-assistant-lecture`.
- 2026-12-13 : la recherche d'existence d'une automatisation Home Assistant par `domain-triage` (sensor `domain-existence`, `HA_MATCH`) est supprimée par l'[ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md). Le domaine est décidé d'après la plateforme nommée avec l'objet de la demande ; sans plateforme nommée, la demande devient une ligne de domaine du gate léger.
- 2026-12-14 : domaine tranché au gate léger. Le stage de documentation ne s'exécute plus « après ce gate, sans ligne » : il s'exécute après la réponse à la ligne de domaine, et la ligne de flux est présentée à la seconde présentation du même gate ([ADR-0110](0110-domaine-a-arbitrer-deux-presentations-dans-un-seul-gate-leger.md)).
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `superseded_by` vidé, le remplacement étant partiel et l'ADR restant `Accepted` (valeur retirée : ADR-0109).

## Références

- **REF-001** : [ADR-0014 - Scopes Homelab et axes Depth / Stratégie de vérification](0014-scopes-homelab-et-axes-depth-verification.md)
- **REF-002** : [ADR-0079 - Domaine détecté en Initialisation, routé en Idéation](0079-domaine-detecte-en-initialisation-route-en-ideation.md)
- **REF-003** : [ADR-0086 - Deux interventions humaines en Production, aucune autre](0086-deux-interventions-humaines-en-production.md)
- **REF-004** : [ADR-0087 - `human_gate` décrit la sollicitation émise par le stage](0087-human-gate-sollicitation-emise.md)
- **REF-005** : [ADR-0088 - Synthèse et branchement absorbés par le contrôle qualité central](0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central.md)
- **REF-006** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-007** : [ADR-0098 - Voies exclusives : `requires_stage_any_of`](0098-voies-exclusives-requires-stage-any-of.md)
- **REF-008** : [ADR-0102 - Scopes des stages exécutés avant la détection du scope](0102-scopes-des-stages-avant-la-detection-du-scope.md)
