---
name: skill-authoring
description: "Créer, modifier et valider une Agent Skill conforme à la norme agentskills.io dans ce dépôt. Utiliser à CHAQUE création ou modification d'une skill (plugins/<plugin>/skills/<skill>/SKILL.md) : définit le frontmatter autorisé, les contraintes de nom et de description, l'organisation scripts/references/assets, et impose la validation via le validateur officiel skills-ref avant livraison. Se déclenche sur : skill, SKILL.md, Agent Skill, créer une skill, modifier une skill, frontmatter, agentskills, validateur skills-ref, conformité skill."
license: MIT
metadata:
  author: Gsyltc
  specification: https://agentskills.io/specification
---

# Créer et modifier une Agent Skill conforme

Toute skill de ce dépôt **doit** respecter la norme [Agent Skills](https://agentskills.io/specification).
Une skill est toujours portée par un **Agent Plugin** (`plugins/<plugin>/skills/<skill>/`).

## Workflow

- Step 1: Lire AGENTS.md et la skill voisine à modifier ou à imiter
- Step 2: Créer ou modifier plugins/<plugin>/skills/<skill>/SKILL.md (frontmatter autorisé uniquement)
- Step 3: Rédiger la description (ce que fait la skill, quand l'utiliser, déclencheurs)
- Step 4: Rédiger la section « ## Workflow » : une ligne `Step N` par action à mener
- Step 5: Déporter le volumineux dans references/, scripts/ ou assets/
- Step 6: Valider avec scripts/validate_skills.sh puis scripts/validate_skill_workflow.py --strict sur la skill
- Step 7: Mettre à jour README.md et CHANGELOG.md du plugin (et CHANGELOG.md racine si notable)
- Step 8: Présenter le résumé des changements et attendre l'accord de livraison

## Critères de complétion

- [ ] `scripts/validate_skills.sh plugins/<plugin>/skills/<skill>` retourne 0 échec
- [ ] `python3 scripts/validate_skill_workflow.py --strict plugins/<plugin>/skills/<skill>` retourne 0 à corriger
- [ ] `README.md` et `CHANGELOG.md` du plugin mentionnent la modification (`git diff --stat` les liste)
- [ ] L'accord de livraison humain est consigné sur l'issue avant tout commit, push ou PR

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Workflow obligatoire dans chaque skill

Toute skill **doit** contenir une section `## Workflow` : une checklist que
l'agent copie et coche au fil des actions à mener. C'est un critère de
conformité du dépôt, au même titre que le frontmatter.

Règles :

- Titre exact `## Workflow`, placé avant le détail des étapes.
- Directement sous le titre : une ligne `- Step N: …` par action. Ni phrase
  d'introduction (« Copie cette checklist… »), ni bloc de code, ni titre de
  checklist.
- Une étape = une action vérifiable, à l'impératif. Numérotation continue ;
  une sous-étape prend un suffixe (`Step 6b`).
- Inclure les étapes de validation et de remise (accord humain, livraison)
  quand la skill en comporte.
- Une étape qui lit de la documentation d'architecture se fait en **lazy loading** : lire d'abord le front-matter (`theme`, `domaine`, `sujets`…), ne charger que les fichiers et sections pertinents, jamais l'ensemble.
- **Deux niveaux** : `## Workflow` est la checklist de **progression** (courte, 5-7 items, 10 au maximum ; l'agent la recopie et l'annonce dans sa réponse au fil de l'avancement). `## Critères de complétion`, placée juste après, est la checklist de **sortie** : 3 à 6 cases concrètes qui autorisent à s'arrêter.
- Un critère se coche à partir d'une **sortie observable** (résultat de test, code de retour, contenu ou forme d'un fichier, validation humaine consignée), jamais d'un jugement (« code propre », « exigences comprises »).
- **La validation passe par un outil, pas par une relecture** : script, linter, sensor, dry-run. La checklist dit quoi valider, l'outil dit si c'est validé. Sans outil existant, formuler le critère sur un artefact observable ; ne pas inventer de script.
- Terminer `## Critères de complétion` par la boucle de validation : « Si un critère échoue, corriger puis relancer la validation avant de continuer. »
- Les checklists de conformité exhaustives vont dans `references/`, avec la consigne de quand les lire. N'ajouter un item qu'après un échec réellement observé.
- Le contrôle accepte `Step N` ou `Step Nb`, rien d'autre : une ligne `- Lire` ou `- [ ] Step 1: …` ne compte pas : la progression n'a **pas** de case à cocher, les cases `- [ ]` sont réservées à `## Critères de complétion`.
- Une skill sans action séquentielle (simple référence) garde la section, avec
  une checklist courte : consulter, appliquer, vérifier.

Exemple (skill `openspec-proposal-creation`) :

````markdown
## Workflow

- Step 1: Review existing specifications
- Step 2: Generate unique change ID
- Step 3: Scaffold directory structure
- Step 4: Draft proposal.md (Why/What/Impact)
- Step 5: Create tasks.md implementation checklist
- Step 6: Write spec deltas with EARS format
- Step 7: Validate proposal structure
- Step 8: Hand over for validation
````

## Règle d'or

À chaque création **ou** modification d'une skill, valide-la avec le validateur
officiel **avant** de livrer :

```bash
scripts/validate_skills.sh plugins/<plugin>/skills/<skill>
# ou, en direct :
uvx --from skills-ref agentskills validate plugins/<plugin>/skills/<skill>
```

Le contrôle de la section `## Workflow` (voir plus bas) a son propre script :

```bash
python3 scripts/validate_skill_workflow.py --strict plugins/<plugin>/skills/<skill>
python3 scripts/validate_skill_workflow.py   # sans argument : liste les skills à rattraper
```

Un commit qui casse la conformité est bloqué par le hook `pre-commit`
(`git config core.hooksPath .githooks`) et par la CI GitHub Actions.

## Traçabilité obligatoire : README et CHANGELOG

À chaque **ajout, mise à jour ou retrait** d'une skill, mets à jour **dans le
même changement** les fichiers de traçabilité — c'est **obligatoire**, pas
optionnel :

- **`README.md` du plugin** (`plugins/<plugin>/README.md`) : arborescence et
  tableau des skills (ajout, description modifiée ou ligne retirée). Si la
  skill est citée dans le `README.md` racine, aligne-le aussi.
- **`CHANGELOG.md` du plugin** (`plugins/<plugin>/CHANGELOG.md`) : une entrée
  sous `## [Non publié]` (`Added` / `Changed` / `Removed`) avec la référence du
  ticket. Si le changement est notable à l'échelle du dépôt, ajoute aussi une
  entrée au `CHANGELOG.md` racine.

Une livraison de skill sans mise à jour de ces fichiers est incomplète.

## Emplacement et structure

```
plugins/<plugin>/skills/<skill>/
├── SKILL.md          # requis : frontmatter YAML + instructions Markdown
├── scripts/          # optionnel : code exécutable
├── references/       # optionnel : documentation chargée à la demande
└── assets/           # optionnel : gabarits, images, données
```

- Le **répertoire de la skill** porte le nom canonique : c'est lui qui est
  référencé par les agents (`core/agents/`) et les gabarits. Le champ `name`
  du frontmatter **doit être identique** au nom du répertoire.
- Garde `SKILL.md` sous **500 lignes** ; déporte le détail dans `references/`.

## Frontmatter autorisé (et lui seul)

| Champ           | Requis | Contrainte |
|-----------------|--------|------------|
| `name`          | oui    | 1–64 caractères ; minuscules `a-z`, chiffres `0-9`, tirets ; ne commence/termine pas par `-`, pas de `--` ; **égal au nom du répertoire**. |
| `description`   | oui    | 1–1024 caractères, non vide. Dit **ce que** fait la skill **et quand** l'utiliser ; inclut des mots-clés déclencheurs. |
| `license`       | non    | Nom de licence ou référence à un fichier de licence. |
| `compatibility` | non    | 1–500 caractères ; prérequis d'environnement (produit, paquets, réseau). |
| `metadata`      | non    | Table **clé→valeur de type chaîne**. Range ici tout champ hors norme. |
| `allowed-tools` | non    | Chaîne d'outils pré-approuvés séparés par des espaces (expérimental). |

**Tout autre champ est interdit.** Un champ maison (`user-invocable`,
`keywords`, `agent_created`, …) se place **sous `metadata:`** avec une valeur
en **chaîne** (les booléens deviennent `"true"`/`"false"`, une liste devient
une chaîne séparée par des virgules) :

```yaml
metadata:
  user-invocable: "false"
  keywords: "mot un, mot deux, mot trois"
```

## Rédiger la `description`

C'est le champ qui décide si l'agent active la skill. Voir le guide
[Optimizing descriptions](https://agentskills.io/skill-creation/optimizing-descriptions).

- Impératif : « Résume le document », pas « Résumé du document ».
- Deux faces : **ce que** fait la skill **et quand** l'utiliser.
- Ajoute des **déclencheurs** concrets (termes que l'humain emploiera).
- Reste sous 1024 caractères.

```yaml
# Bon
description: "Extrait le texte et les tableaux de fichiers PDF, remplit des formulaires et fusionne des PDF. Utiliser pour tout travail sur des documents PDF ou quand l'humain mentionne PDF, formulaire, extraction."
# Mauvais
description: "Aide avec les PDF."
```

## Corps du `SKILL.md`

Markdown actionnable, une seule préoccupation par skill. Section
**obligatoire** : `## Workflow` (checklist, voir plus haut). Sections
recommandées : instructions pas à pas, exemples d'entrées/sorties, cas limites.
L'agent charge tout le corps à l'activation — déporte le volumineux dans
`references/` et référence-le en **chemin relatif d'un seul niveau**
(`references/REFERENCE.md`, `scripts/extract.py`).

## Checklist avant de livrer

1. `name` = nom du répertoire, format valide.
2. `description` non vide, < 1024 caractères, avec déclencheurs.
3. Aucun champ hors norme (extras sous `metadata:`, valeurs en chaînes).
4. `SKILL.md` < 500 lignes.
5. `scripts/validate_skills.sh plugins/<plugin>/skills/<skill>` et `python3 scripts/validate_skill_workflow.py --strict plugins/<plugin>/skills/<skill>` passent.
6. `README.md` **et** `CHANGELOG.md` du plugin mis à jour (ajout, modification ou retrait de la skill) ; `CHANGELOG.md` racine si le changement est notable.
7. `SKILL.md` contient une section `## Workflow` avec sa checklist `- Step N: …`, à jour avec le corps de la skill.

## Références

- Spécification : https://agentskills.io/specification
- Bonnes pratiques : https://agentskills.io/skill-creation/best-practices
- Optimiser les descriptions : https://agentskills.io/skill-creation/optimizing-descriptions
- Évaluer une skill : https://agentskills.io/skill-creation/evaluating-skills
- Scripts : https://agentskills.io/skill-creation/using-scripts
