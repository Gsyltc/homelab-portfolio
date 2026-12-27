---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-26"
supersedes: "0115, 0121"
superseded_by: ""
---

# Méthodologie de projet découverte, proposée puis tracée

## Status

Accepted

## Date de création

2026-12-26

## Contexte

- **Problème** : la méthodologie d'un projet est une classification en prose. OpenSpec est actif par défaut, sans question. Il est désactivé par `OpenSpec: Non` ou `Méthodologie: <autre>` dans la description du projet, par une étiquette de l'issue ou par une demande explicite ([ADR-0115](0115-openspec-actif-par-defaut-et-intention-validee-au-gate-granulaire.md), points 1 à 3).
- **Problème** : la prose ne définit ni l'ordre entre ces sources, ni la syntaxe des marqueurs, ni le cas de deux méthodologies déclarées. Le verdict varie selon l'agent qui l'applique.
- **Problème** : le verdict n'est tracé que sur l'issue ([ADR-0121](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md)). Le projet ne garde aucune décision durable : chaque nouvelle issue refait la classification.
- **Technique** : `project-bootstrap` est un stage sans question. `intent-scope-approval` porte déjà une ligne distincte d'écriture dans la description du projet (`CDAE-AI`, [ADR-0125](0125-eligibilite-cdae-ia-calculee-par-laya-en-initialization.md)).
- **Métier** : l'humain fixe des règles strictes. Une méthodologie inconnue est proposée (OpenSpec par défaut), puis tracée par une ADR du projet, une section `## Méthodologie` du README et, sur Multica, une ligne de la description. Une méthodologie connue est appliquée sans question.
- **Tension** : décision durable et validée par l'humain ⇄ Initialization sans question.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Verdict de découverte reproductible, identique quel que soit l'agent | must |
| CRI-002 | Méthodologie inconnue : aucun choix sans validation humaine | must |
| CRI-003 | Décision durable dans le projet (ADR, README, description) | must |
| CRI-004 | Initialization sans question à l'humain | should |
| CRI-005 | Aucune écriture qui écrase une valeur existante | must |
| CRI-006 | Aucun changement des stages consommateurs au-delà du vocabulaire | could |

## Décision

La méthodologie est **découverte** par un script déterministe à l'Initialization. Si elle est inconnue, elle est **proposée** au gate léger d'Ideation. Une fois choisie, elle est **tracée** dans le projet.

1. **Découverte** : `core/scripts/methodology_verdict.py` (sous-commande `evaluer`), sur le contrat déclaratif `core/scripts/methodologie/decouverte.json`. Sans réseau ni Laya. Sources, dans l'ordre :
   - plateforme qui fournit la primitive « Description de projet » (Multica) : la ligne `Méthodologie - <nom>` de la description du projet, puis l'ADR du projet ;
   - sinon : la ligne `- Méthodologie du projet : <nom>` sous `## Méthodologie` du `README.md` du projet, puis l'ADR du projet ;
   - ADR du projet : un fichier `decisions/*.md` au statut `Accepted` dont le titre est `Méthodologie de projet - <nom>`.
2. **États** :
   - `connue` : la première source qui répond fait foi. La méthodologie est appliquée, sans question. `Aucune` est une valeur connue.
   - `inconnue` : aucune source ne répond. OpenSpec est proposé.
   - `a_confirmer` : deux sources donnent des noms différents, ou deux ADR de méthodologie `Accepted` coexistent. Aucun choix silencieux.
3. **Anciens marqueurs retirés** : `OpenSpec: Non|Oui`, `Méthodologie: <nom>`, l'étiquette de méthodologie et la demande explicite ne sont plus des sources.
4. **Proposition** : `intent-scope-approval` présente une ligne distincte « Méthodologie de projet », jamais fusionnée, seulement si l'état est `inconnue` ou `a_confirmer`. Proposition : `OpenSpec` (ou les valeurs divergentes). Keep : OpenSpec. Modify : le nom d'une autre méthodologie, ou `Aucune`.
5. **Trace**, après Keep ou Modify, par le lead du stage, sans jamais écraser :
   - ADR du projet `Méthodologie de projet - <nom>`, statut `Accepted` (la décision vient d'être validée par l'humain) ;
   - section du `README.md` du projet :
     ```markdown
     ## Méthodologie

     - Méthodologie du projet : <nom>
     - Répertoire méthodologie : arborescence `<répertoire>/`
     ```
     Avec `Aucune` : `- Répertoire méthodologie : aucun`.
   - si la plateforme fournit la description de projet (Multica) : la ligne `Méthodologie - <nom>` ajoutée à la description.
6. **Avant le gate** : l'état `inconnue` vaut proposition OpenSpec pour `openspec-context` (lecture seule). Rien d'OpenSpec n'est écrit avant le Keep.
7. **Vocabulaire** : « OpenSpec actif » signifie désormais « méthodologie du projet = OpenSpec ». « OpenSpec désactivé » couvre `Aucune` et toute autre méthodologie.
8. **Neutralité** : hors de `plateforme.md`, les fichiers du workflow nomment la primitive « Description de projet », jamais la plateforme ([ADR-0134](0134-neutralite-de-plateforme-du-workflow-core.md)).

Invariants inchangés : gouvernance identique quelle que soit la méthodologie ; proposition OpenSpec minimale sous `express` et `poc` ; spécification validée avant l'ADR ; piste d'audit sur l'issue.

## Conséquences

### Positives

- **POS-001** : verdict reproductible et testé ; les trous de la prose (ordre, syntaxe, contradiction) disparaissent.
- **POS-002** : la méthodologie est décidée une fois par projet, par l'humain, et relue ensuite sans question.
- **POS-003** : la décision est lisible hors du workflow (ADR et README du projet).
- **POS-004** : Initialization reste sans question ; la proposition réutilise le modèle de ligne distincte du gate léger.

### Négatives

- **NEG-001** : un projet existant qui déclare `OpenSpec: Non` ou `Méthodologie: BMAD` sans ADR ni section README devient `inconnue`.
  - Mitigation : la proposition est présentée au premier gate ; un Modify suffit à tracer la vraie méthodologie.
- **NEG-002** : une ADR de projet est écrite en Ideation, hors du circuit de revue des ADR d'architecture.
  - Mitigation : son contenu est fixé par un gabarit (titre, une décision, aucune alternative à évaluer) et la décision vient d'être validée au gate.
- **NEG-003** : trois traces de la même décision peuvent diverger avec le temps.
  - Mitigation : la divergence donne `a_confirmer` et repasse au gate, sans choix silencieux.
- **NEG-004** : avec la description de projet (Multica), la découverte ne lit pas le README.
  - Mitigation : la section README est écrite avec la même décision ; l'ADR du projet reste la source de repli.
- **NEG-005** : le guide d'utilisation PDF de `core` devient obsolète.
  - Mitigation : régénération planifiée avec les autres changements de structure.

## Alternatives étudiées

### ALT-001 - Statu quo : OpenSpec actif par défaut, marqueurs en prose

Référence de la comparaison.

**Raison du rejet** : verdict non reproductible, aucune décision durable, aucune validation humaine du choix.

### ALT-002 - Règle déclarative sur les anciens marqueurs, sans proposition

Les marqueurs actuels passent dans un contrat ; OpenSpec reste actif par défaut sans question.

**Raison du rejet** : reproductible, mais ne trace rien dans le projet et ne fait pas valider le choix par l'humain.

### ALT-003 - Question posée dès l'Initialization

La méthodologie est demandée à l'humain dans `project-bootstrap`.

**Raison du rejet** : Initialization cesse d'être sans question ([ADR-0125](0125-eligibilite-cdae-ia-calculee-par-laya-en-initialization.md), décision 8) ; le gate léger d'Ideation suffit, avant tout engagement.

### ALT-004 - Anciens marqueurs gardés comme indice de la proposition

Ils pré-remplissent la ligne du gate sans valoir méthodologie connue.

**Raison du rejet** : deux jeux de marqueurs à maintenir ; l'humain a demandé leur retrait.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | 0 | +3 | +3 | +3 |
| CRI-003 | 3 | 0 | 0 | +3 | +3 | +3 |
| CRI-004 | 2 | 0 | 0 | −2 | 0 | 0 |
| CRI-005 | 3 | 0 | 0 | 0 | 0 | 0 |
| CRI-006 | 1 | 0 | +1 | 0 | −1 | 0 |
| **Total** | | **0** | **+4** | **+7** | **+8** | **+9** |

## Notes d'implémentation

- **IMP-001** : contrat `core/scripts/methodologie/decouverte.json` (ordre des sources par plateforme, motifs, valeur `Aucune`, proposition par défaut `OpenSpec`) et script `core/scripts/methodology_verdict.py evaluer --projet P --issue I [--description F]` (`--description` fourni seulement si la plateforme fournit la description de projet). Sortie `<projet>/.a-valider/<issue>/verdict_methodologie.json` : état, méthodologie, source retenue, déclarations constatées par source (fichier et ligne, sans extrait). Lectures confinées au projet, sans lien symbolique, taille bornée ; codes retour 0 et 2.
- **IMP-002** : tests `core/scripts/tests/test_methodology_verdict.py` : chaque source, ordre par plateforme, `Aucune`, ADR non `Accepted` ignorée, divergence, deux ADR, anciens marqueurs ignorés, variantes de casse et d'espaces, lecture confinée, contrat invalide.
- **IMP-003** : `core/common/conductor.md` § « Activation d'une méthodologie » réécrit (décisions 2 à 7) avec renvoi au contrat ; phrase d'ouverture et ligne d'amorçage alignées.
- **IMP-004** : `project-bootstrap` Step 3b : découverte par le script, état tracé sur l'issue, aucune question ni écriture.
- **IMP-005** : `intent-scope-approval` : ligne distincte « Méthodologie de projet » (Step 1 et 2), trace après Keep / Modify (décision 5) ; `produces` complété de `methodologie_projet` ; `openspec-proposal` consomme `methodologie_projet` au lieu de `verdict_methodologie`.
- **IMP-006** : conditions et textes « actif par défaut » de `openspec-context`, `openspec-proposal`, `deployment-under-validation` et `core/agents/openspec-agent.md` alignés sur la décision 7.
- **IMP-007** : `plateforme.md` : la primitive « Description de projet » cite le marqueur `Méthodologie - <nom>` à côté de `Git: Oui`.
- **IMP-008** : amendements datés : ADR-0115 (points 1 à 3 remplacés) et ADR-0121 (trace du verdict remplacée).
- **IMP-009** : contrôles avant livraison : `workflow_check.py core`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, carte `workflow_map.py core` après le changement.

## Historique des amendements

- 2026-12-26 : précisions de mise en œuvre, décision inchangée. Le nom de méthodologie reconnu est un seul jeton de 32 caractères au plus (lettres, chiffres, `.+_-`), traité comme une donnée ; une ligne de plus de 256 caractères est ignorée. Risque accepté : une trace versionnée (README, ADR, description) vaut méthodologie connue sans gate ; sa source (fichier et ligne) est tracée sur l'issue et rappelée au gate léger.

## Références

- **REF-001** : [ADR-0115 - OpenSpec actif par défaut, intention validée au gate granulaire d'Inception](0115-openspec-actif-par-defaut-et-intention-validee-au-gate-granulaire.md) — remplace
- **REF-002** : [ADR-0121 - Cycle OpenSpec rattaché aux phases, spec validée avant l'ADR, archivage dans la livraison](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md) — remplace
- **REF-003** : [ADR-0125 - Éligibilité CDAE-IA calculée par Laya en Initialization](0125-eligibilite-cdae-ia-calculee-par-laya-en-initialization.md) — dépend de
- **REF-004** : [ADR-0134 - Neutralité de plateforme du workflow `core`](0134-neutralite-de-plateforme-du-workflow-core.md) — dépend de
