---
name: workflow-modification
description: "Conduire la modification d'un workflow (core, homelab, matching-cv-ao) : consulter seulement les décisions (ADR) pertinentes via l'index, cartographier le workflow, rédiger une fiche de changement, obtenir l'accord humain, créer une ADR si la modification est structurante, puis implémenter, avec une tâche et une PR par ADR quand il y en a plusieurs. Utiliser à chaque création, modification ou retrait d'une fiche de stage, d'un conducteur, d'un protocole, d'un scope, d'un sensor ou d'un agent de workflow, et pour amender ou remplacer une décision passée. Déclencheurs : modifier un workflow, changer un stage, fiche de changement, analyse d'impact, index des ADR, amender une décision, plusieurs ADR, une PR par ADR."
metadata:
  author: Gsyltc
---

# Modifier un workflow

Une demande vise **un seul workflow** (`core`, `homelab`, `matching-cv-ao`). Aucun lien entre workflows. En cas de doute sur le workflow visé, demander à l'humain.

## Workflow

- Step 1: Workflow visé identifié (un seul), ADR pertinentes présélectionnées via l'index : `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py ...`
- Step 2: Carte du workflow générée : `python3 scripts/workflow_map.py <workflow>` → carte affichée
- Step 3: Fiche de changement rédigée (un verdict par ADR retenue, carte de changement) et validée par l'humain, verdict structurant ou non arrêté
- Step 4: Structurant : ADR `Proposed`, contrôle de forme de la skill d'ADR en code 0 (bloquant), sortie jointe à la demande de validation, puis `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py add <N>` ; sinon entrée CHANGELOG
- Step 4b: Plusieurs ADR : une tâche et une PR par ADR, sous-tâches ordonnées en vagues (§ Découpage par ADR) ; les Steps 5 à 7 se déroulent dans chaque tâche
- Step 5: ADR validée par l'humain, implémentation selon les IMP-NNN ; tests des scripts modifiés mis à jour et exécutés, sans échec
- Step 6: Contrôle final : `python3 scripts/workflow_check.py <workflow>` → code 0, puis deux revues indépendantes sans écart bloquant ; `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py check` → code 0 si une ADR est touchée
- Step 7: Résumé des changements présenté pour l'accord de livraison

## Critères de complétion

- [ ] Les tests de chaque script modifié sont à jour et réussissent, avant le contrôle final.
- [ ] `python3 scripts/workflow_check.py <workflow>` se termine avec le code 0 (aucun ⛔ ni `indisponible`).
- [ ] Si une ADR est créée ou amendée, `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py check` se termine avec le code 0.
- [ ] La fiche de changement contient un verdict par ADR retenue et la carte de changement, et la validation humaine explicite de la fiche est consignée.
- [ ] Pour une modification structurante, le fichier `decisions/NNNN-*.md` porte une section `## Status` et la validation humaine de l'ADR est consignée.
- [ ] Les verdicts des deux revues indépendantes (cohérence, sécurité) sont joints au résumé, sans écart bloquant ; chaque écart mineur restant est tranché par l'humain (deux tours de revue au plus).
- [ ] Le résumé des changements est présenté, sans commit, push ni PR avant l'accord de livraison.
- [ ] Avec plusieurs ADR, l'issue de la demande liste les sous-tâches, chacune avec son ADR, ses fichiers et sa vague, et chaque PR ne porte qu'une nouvelle ADR.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Flux

- **Carte du workflow** : `python3 scripts/workflow_map.py <workflow>`. Elle (phases, stages, `consumes` / `requires_stage`, agents, gates, sensors, scopes) est générée, jamais stockée, et ne porte pas l'intention : celle-ci vient des ADR retenues.
- **Fiche de changement** ([`references/fiche-de-changement.md`](references/fiche-de-changement.md)) : un **verdict de relation** pour chaque ADR retenue (§ Relations entre ADR) et la **carte de changement**, un seul graphe Mermaid en couleurs (rouge supprimé, vert nouveau, violet modifié, blanc inchangé) des seuls éléments touchés, avec phases, stages et gates ([`references/carte-de-changement.md`](references/carte-de-changement.md)).
- **Verdict de la fiche** : non structurant, on implémente depuis les `ACT-NNN`, avec une entrée `CHANGELOG` et sans ADR ; structurant, on rédige l'ADR `Proposed` à partir de la fiche, puis l'index (§ Index).
- **Validations humaines** : fiche, puis ADR. Sans validation explicite, ne pas passer à l'étape suivante ; chaque choix est validé séparément.

## Découpage par ADR

Dès que la modification produit **au moins deux nouvelles ADR**, ouvrir sous la demande une sous-tâche par ADR, chacune livrée par sa propre PR. La règle est acquise : ne pas la redemander à l'humain. Avec une seule ADR ou aucune, la demande reste une tâche et une PR.

La fiche de changement reste unique, et les ADR sont validées ensemble sur la demande, avant le découpage. Les sous-tâches ne les font pas revalider.

**Contenu d'un lot** (écrit dans la description de la sous-tâche : ADR, fichiers, vague) :

- l'ADR, les amendements datés qu'elle entraîne, ses `IMP-NNN`, les tests des scripts modifiés ;
- les changements sans ADR (correctif, verdict `Amende` isolé) : dans le lot qui touche les mêmes fichiers, sinon dans le premier lot. Ils n'ont ni tâche ni PR propre.

**Ordre** : lister les fichiers de chaque lot avant de créer les sous-tâches.

| Situation des lots | Vague |
|---|---|
| Fichiers disjoints, aucune dépendance | Même vague, traités en parallèle |
| Fichier commun, ou un lot s'appuie sur l'autre (lien vers son ADR, contrôle ou test qui échoue sans lui) | Vague suivante, démarrée après le merge du lot précédent |

- Un fichier écrit par tous les lots (`CHANGELOG.md`, `README`) ne crée pas à lui seul des vagues : un seul lot de la vague l'écrit, et la description de chaque sous-tâche dit qui écrit l'entrée.
- En parallèle, chaque tâche a son `git worktree` et son index local des ADR (§ Index). Un fichier d'un autre lot à modifier : s'arrêter et le signaler sur la demande.
- Chaque branche part d'`origin/main` à jour.
- Changements déjà écrits dans un même arbre : les sauvegarder en un patch joint à la demande, puis chaque lot ne reprend que sa part.

Chaque lot passe son propre contrôle final, son résumé, son accord de livraison, puis son accord de merge. La sous-tâche se termine après le merge.

## Contrôle final

Après l'implémentation, sur le workflow modifié :

Les tests des scripts s'exécutent pendant la modification ; le contrôle final lance les seuls contrôles.

1. **Couche 1, script** : `python3 scripts/workflow_check.py <workflow>`. Seule écriture : l'index local des ADR absent. ⛔ et `indisponible` bloquent la livraison, ⚠️ est signalé. Corriger, puis relancer.
2. **Couche 2, deux revues indépendantes** (Reviewer de cohérence et Reviewer de sécurité, jamais l'auteur de la modification), en parallèle, une seule jointure. Chacun reçoit le rapport, la fiche, l'ADR, les ADR actives concernées et la demande humaine brute.
3. Joindre le rapport du script et les deux verdicts au résumé des changements. Un écart bloquant empêche la livraison ; les mineurs suivent les bornes de la référence.

Le script ne remplace jamais la revue de sécurité. Contrôles, mission des reviewers et gabarit de rapport : [`references/controle-final.md`](references/controle-final.md).

## Décisions passées

Ne jamais relire toutes les ADR. Charger par niveaux, en s'arrêtant dès que l'information suffit.

1. **Présélection** (5 lignes au plus : numéro, titre, résumé, raison du match) :
   `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py --portee <p> --composant "<glob>" --mots "a,b" --actives --max 5`
   - `--portee` : `core`, `homelab`, `matching-cv-ao`, `hors-workflow` (liste séparée par des virgules).
   - `--composant` (répétable) : chemins déduits de la demande et de la carte. Sans composant identifiable, le classement repose sur les mots-clés.
   - `--actives` écarte les ADR `Rejected` et remplacées.
   - Le compteur « N autres ADR faiblement liées non affichées » signale ce qui est écarté : élargir avec `--elargir` ou `--max 10`.
   - `--voisins <N>` : ADR citées par N ou qui la citent. Aucun suivi automatique.
2. **Extrait** : `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py show <N> --sections decision,impl` (statut, décision, notes d'implémentation).
3. **ADR complète** (`show <N>`) : seulement si l'extrait ne suffit pas (contexte, alternatives rejetées).

La fiche liste les ADR **retenues et écartées**, avec le motif.

Sans index local (`decisions/index/` absent) : le reconstituer ([`references/index-adr.md`](references/index-adr.md)) ou, pour une seule demande, rechercher par `grep` dans `decisions/`.

## ADR et amendements

- Rédiger l'ADR avec la skill `create-architecture-decision-record` (elle sert aussi à des projets sans index) ; son contrôle de forme est obligatoire et bloquant avant toute présentation de l'ADR. Mapping fiche → ADR : [`references/fiche-de-changement.md`](references/fiche-de-changement.md).
- Une ADR `Accepted` est immuable. Pour faire évoluer l'information : ajout dans `## Historique des amendements`. Pour changer la décision : nouvel ADR avec `supersedes` ; l'ancien passe `Superseded` avec `superseded_by`.

## Relations entre ADR

Chaque ADR retenue reçoit un **verdict**, validé par l'humain avec la fiche. Une fiche sans verdict pour une ADR retenue n'est pas validable. Test : « la décision de l'ancienne ADR est-elle encore exacte telle quelle ? ».

| Verdict | Test | Effet |
|---|---|---|
| Remplace | Non, en tout ou en partie | Nouvelle ADR avec `supersedes`. Total : l'ancienne passe `Superseded` avec `superseded_by`. Partiel : l'ancienne reste `Accepted` et reçoit une entrée datée dans `Historique des amendements` qui nomme la partie remplacée. |
| Amende | Oui, une information change (précision, valeur, correction) | Pas de nouvelle ADR : ajout daté dans `Historique des amendements` de l'ancienne. Chemin non structurant (entrée `CHANGELOG`). |
| Complète | Oui, et le sujet est nouveau | Nouvelle ADR sans `supersedes`, lien typé dans `Références`. |
| Dépend de | Simple lien de contexte | Lien typé dans `Références`. |

- Forme du lien : `- **REF-NNN** : [ADR-NNNN - titre](fichier.md) — remplace | complète | dépend de`. Le type suit le lien ; une ADR de `supersedes` est déjà typée.
- Candidates : `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py add <N>` liste les ADR actives citées par la nouvelle ADR ou partageant un composant. Simple suggestion : les mots-clés ne sont pas encore renseignés à ce stade, l'humain tranche.
- Contrôle : `adr_index.py check` échoue sur une ADR `Superseded` sans remplaçante, ou dont le `superseded_by` désigne une ADR qui ne la cite pas dans `supersedes`. Il échoue aussi sur un lien non typé dans les ADR créées à partir du 2026-12-20.
- Ne jamais écrire de lien ou de numéro d'ADR dans un fichier de workflow (sauf README, pour la traçabilité). Le lien composant → ADR vit uniquement dans `decisions/`.

## Index

L'index `decisions/index/NNNN.json` est **local, ignoré par git, jamais versionné** : une PR n'embarque aucune entrée. À chaque rédaction ou amendement d'ADR :

1. Nouvelle ADR : `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py add <N>`, puis compléter `resume`, `mots_cles` (3 à 6), et vérifier `portee` et `composants`.
2. Amendement du contenu : relire l'entrée, l'ajuster, puis `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py valider <N>`.
3. `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py check` doit passer. Un simple changement de statut ne demande rien.

Le hook `pre-commit` exécute `check` quand un commit touche `decisions/` ou `plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py`. Il bloque si l'index local est incomplet ou périmé, et se saute sur un clone sans index. Aucune CI d'index.

## Rédaction des fichiers de workflow

Appliquer [`references/regles-redaction.md`](references/regles-redaction.md) à tout fichier d'instruction créé ou modifié. Avant de modifier, analyser les conventions existantes : format des front-matters, répertoires, format attendu par type de fichier (contrôles : `scripts/stage_lint.py` pour les fiches de stage, `scripts/validate_agents.py` pour les agents).

## Plateforme

Sur Multica : [`references/plateforme-multica.md`](references/plateforme-multica.md).
