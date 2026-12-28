---
auteurs: Sylvain Goubaud
parties_prenantes: "Responsable de la plateforme Homelab, Experte d'archivage"
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-24"
supersedes: "0112"
superseded_by: ""
---

# Mise à disposition par Pull Request / Merge Request, fusion sur seconde approbation humaine et alignement local

## Status

Accepted

## Date de création

2026-12-24

## Contexte

- **Problème** : sur GitLab, le push d'une branche dédiée n'ouvre aucune Merge Request ; l'humain doit créer et fusionner la MR manuellement.
- **Technique** : GitHub ouvre une Pull Request par `gh pr create` ; GitLab requiert `glab mr create` avec un jeton d'API (`GITLAB_TOKEN`, portée `api`). Un `401` (jeton absent ou invalide) permet le push SSH mais bloque la création de MR.
- **Technique** : le dépôt de travail est un checkout partagé qui peut contenir des modifications non commitées de l'humain ; `reset --hard`, `clean`, `stash` aveugle ou `pull --force` les détruirait.
- **Métier** : arbitrage humain du 24/12/2026 : « lorsque l'on délègue à Nina, il faut qu'elle créé la MR. Le merge est à soumis à une 2eme approbation humaine. (Gitlab doit se comporter comme Github). »
- **Tension** : mise à disposition complète par Git ⇄ conservation de la fusion et des modifications locales sous contrôle humain.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | PR / MR créée sur GitHub et GitLab de façon symétrique quand l'option par défaut est retenue, avec lien remonté | must |
| CRI-002 | À la gate, proposition par défaut `Commit + Push + PR/MR`, Redo `Commit seul`, et l'humain peut décider autre chose ; un seul accord couvre exactement l'option retenue | must |
| CRI-003 | Fusion uniquement sur seconde approbation humaine explicite, toujours distincte et postérieure, quelle que soit l'option de la gate ; aucune automatisation ne fusionne | must |
| CRI-004 | Aucun secret dans les fichiers, sorties ou commentaires ; `401` signalé comme blocage, sans repli silencieux | must |
| CRI-005 | Alignement local post-merge non destructif, avec arrêt et signalement sur divergence | must |
| CRI-006 | Périmètre au niveau changement, jamais de push sur `main` / `ci` / `master`, jamais de force push | must |
| CRI-007 | Échec d'ouverture de PR / MR signalé sans bloquer les actions indépendantes déjà autorisées | should |

## Décision

Remplace partiellement [ADR-0112](0112-push-distant-apres-depot-des-fichiers-homelab.md) : à la gate de validation, l'option par défaut est `Commit + Push + PR/MR`, le Redo est `Commit seul`, et l'humain peut décider autre chose ; la fusion reste soumise dans tous les cas à une seconde approbation humaine explicite, puis le dépôt local s'aligne sans écrasement.

1. **Gate de livraison (décision 2 de `human-granular-validation`)** : une seule question `autorisation_depot`, boucle Keep / Modify / Redo, avec :
   - **Proposition par défaut** : ✅ `Commit + Push + PR/MR` — commit sur une branche dédiée nouvelle, push sans force, ouverture de la PR (`gh pr create`) ou de la MR (`glab mr create`) vers la branche cible résolue en amont, remontée du lien et d'un récapitulatif (forge, dépôt, branches, hash du commit, fichiers, statut) ;
   - **Redo** : `Commit seul` — commit sur la branche dédiée sans push ni PR / MR, hash du commit remonté, récapitulatif « commit seul, non poussé » ;
   - **Modify** : l'humain peut décider autre chose (ex. commit + push sans PR / MR) ; l'action réelle se limite exactement à ce qui a été autorisé.
2. **Accord de livraison** : l'accord couvre uniquement l'option retenue à la gate. Il n'autorise jamais la fusion ; la branche cible, le dépôt ou le périmètre modifié après l'accord l'annule.
3. **Seconde approbation humaine (toujours requise)** : quelle que soit l'option de la gate, la fusion est soumise à une approbation humaine explicite distincte et postérieure ; sans PR / MR, elle porte sur la branche ou le commit remontés. Aucune automatisation ne fusionne et n'initie de fusion sans cette approbation ; la PR / MR est le livrable de l'option par défaut.
4. **Prérequis GitLab** : `GITLAB_TOKEN` avec portée `api` fourni par l'environnement (ou authentification `glab` équivalente), contrôlé par `glab auth status` ; instance auto-hébergée via `--hostname` ou `GITLAB_HOST`. Sur GitHub : `gh auth status` ou `GH_TOKEN`, outil et chemin fournis par l'environnement. Un `401`, un jeton absent ou un outil manquant arrête la création de PR / MR et est signalé factuellement, sans repli sur un lien « nouvelle PR / MR » et sans afficher ni journaliser de secret.
5. **Alignement local post-merge** : après confirmation humaine du merge, `git fetch origin master`, vérifier que le commit fusionné est présent dans `origin/master`, relever `git status --porcelain`, puis `git checkout master` et `git pull --ff-only origin master`. Les modifications non commitées de l'humain sont préservées ; sur commit absent d'`origin/master`, conflit de bascule, divergence ou échec du `pull --ff-only`, arrêter et signaler, sans `reset --hard`, `clean`, `stash` automatique ni force push.
6. **Garde-fous conservés** : seuls les fichiers validés sont publiés (indexation par hunk sur un fichier partagé), jamais `.a-valider/` ni secret ; jamais de push sur `main` / `ci` / `master`.
7. **Échec** : une PR / MR impossible à ouvrir (401, jeton absent ou invalide, outil manquant) est signalée sur l'issue avec sa cause factuelle, sans secret ni repli sur un lien « nouvelle PR / MR » ; les actions indépendantes déjà autorisées ne sont pas bloquées et le récapitulatif final indique « PR / MR non créée ».

## Conséquences

### Positives

- **POS-001** : GitHub et GitLab se comportent de la même façon ; sur l'option par défaut, la MR créée et son lien deviennent le livrable vérifiable.
- **POS-002** : la gate laisse l'humain choisir le niveau de livraison (par défaut `Commit + Push + PR/MR`, Redo `Commit seul`, ou Modify), tandis que la fusion reste toujours une seconde validation distincte, tracée sur l'issue.
- **POS-003** : l'alignement local après merge préserve le travail non commité de l'humain et s'arrête proprement sur divergence.

### Négatives

- **NEG-001** : dépendance à un jeton d'API GitLab (`api`) fourni par l'environnement.
  - Mitigation : prérequis documenté, contrôle `glab auth status` avant action, signalement factuel en cas d'absence ou de `401`.
- **NEG-002** : deux approbations humaines successives au lieu d'une.
  - Mitigation : demandes courtes et séparées, adossées au lien PR / MR puis à la confirmation du merge.
- **NEG-003** : sur un checkout partagé contenant des modifications non commitées, l'alignement peut s'arrêter sans clôture de l'alignement.
  - Mitigation : arrêt explicite avec motif factuel, aucune écrasement ni contournement ; l'humain décide de la suite.
- **NEG-004** : un échec d'ouverture de PR / MR laisse le dépôt distant sans demande de fusion.
  - Mitigation : signalement immédiat et mention « PR / MR non créée » dans le récapitulatif.

## Alternatives étudiées

### ALT-001 - Option par défaut `Push seul` et lien « nouvelle MR » (statu quo ADR-0112)

La gate propose par défaut le push seul, suivi d'un lien pour que l'humain ouvre la MR lui-même.

**Raison du rejet** : reproduce l'écart constaté sur GitLab (HOM-562) et délègue à l'humain une action attendue de la mise à disposition ; `Commit seul` reste disponible en Redo.

### ALT-002 - Fusion automatique ou fusion incluse dans l'accord de livraison

La fusion suit l'ouverture sans nouvelle validation.

**Raison du rejet** : supprime la seconde approbation humaine explicite, exigée pour toute option de la gate, et confie une action à impact à une automatisation.

### ALT-003 - Alignement local par `git reset --hard origin/master`

Le checkout local est forcé à l'état de `origin/master`.

**Raison du rejet** : détruit les modifications non commitées de l'humain dans un checkout partagé.

### ALT-004 - Livraison `pr` obligatoire sans option `Commit seul`

La gate n'offre pas de repli vers un commit sans push ni PR / MR.

**Raison du rejet** : retire à l'humain le choix du niveau de livraison à la gate, contrairement à la boucle Keep / Modify / Redo existante.

Comparaison (référence : la décision retenue, notes −1 / 0 / +1 multipliées par le poids) :

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 | ALT-004 |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | −3 | −3 | 0 | −3 |
| CRI-003 | 3 | 0 | 0 | −3 | 0 | 0 |
| CRI-004 | 3 | 0 | −3 | 0 | 0 | 0 |
| CRI-005 | 3 | 0 | 0 | 0 | −3 | 0 |
| CRI-006 | 3 | 0 | 0 | 0 | 0 | 0 |
| CRI-007 | 2 | 0 | 0 | 0 | 0 | 0 |
| **Total** | | **0** | **−12** | **−6** | **−9** | **−3** |

## Notes d'implémentation

- **IMP-001** : créer cette ADR en `Proposed` et amender [ADR-0112](0112-push-distant-apres-depot-des-fichiers-homelab.md) dans `## Historique des amendements` à l'acceptation (décisions 5 et 9 remplacées) ; mettre à jour l'index local.
- **IMP-002** : `common/agents/archiving-agent.md` et skill `git-delivery` (`SKILL.md`, `references/{github,gitlab,depot-externe}.md`) : livraison `pr` (par défaut), `push-seul` ou `commit-seul` (Redo), création de la PR / MR selon la référence de la forge détectée et remontée du lien, `401` = blocage sans repli, alignement local post-merge non destructif, jamais de fusion. Agent et skill restent agnostiques de tout workflow et de toute plateforme d'exécution : les informations propres à la plateforme Multica (identité des commits, jetons, outils et chemins) vivent dans les protocoles `plateforme.md`.
- **IMP-003** : `homelab/common/stages/deploiement/remote-push.md` : exécution de l'option retenue à la gate (par défaut commit + push + PR / MR ; Redo `Commit seul` sans push ni PR / MR ; Modify exactement ce qui est autorisé), délégation à l'Experte d'archivage avec branche cible résolue, remontée du lien et du récapitulatif, seconde approbation humaine pour la fusion, séquence post-merge et arrêt sur divergence.
- **IMP-004** : `homelab/common/stages/validation/human-granular-validation.md` et `conductor.md` : décision 2 avec proposition par défaut ✅ `Commit + Push + PR/MR`, Redo `Commit seul` et Modify possible ; accord de livraison distinct de la seconde validation humaine toujours requise pour la fusion.
- **IMP-005** : `homelab/common/protocols/governance-security.md`, `homelab/common/protocols/plateforme.md`, `core/common/protocols/plateforme.md`, `homelab/agents/README.md`, `homelab/rules/phases/deploiement.md` : rôle et garde-fous ; prérequis techniques propres à Multica (identité `nina-archivage`, jeton `GITLAB_TOKEN` portée `api`, `glab auth status`, `MULTICA_GH_PATH` ou proxy, `gh auth status`) confinés aux protocoles `plateforme.md`, sans secret dans les fichiers ni les sorties.
- **IMP-006** : séquence post-merge non destructible documentée : `git fetch origin master`, vérification du commit fusionné dans `origin/master`, `git status --porcelain`, `git checkout master`, `git pull --ff-only origin master`, arrêt et signalement sur divergence ; interdits `reset --hard`, `clean`, `stash` automatique, force push.
- **IMP-007** : entrées `CHANGELOG.md` et `plugins/architecture-assistant/CHANGELOG.md`.
- **IMP-008** : contrôles avant livraison : `stage_lint`, `validate_agents.py`, `validate_skill_workflow.py`, tests, `workflow_check homelab`, `adr_index.py check`, carte `workflow_map.py homelab` avant / après, puis deux revues indépendantes ; accord de livraison distinct avant commit, push et MR.

## Historique des amendements

- `2026-12-27` — Remplacée en partie par [ADR-0155](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) : les réponses à la gate de livraison ; après `Rejeter`, `Commit seul` est proposé et attend `Accepter`.

## Références

- **REF-001** : [ADR-0112 - Push vers le dépôt distant après le dépôt des fichiers (Homelab)](0112-push-distant-apres-depot-des-fichiers-homelab.md) — remplace en partie
- **REF-002** : [ADR-0114](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md) — dépend de
- **REF-003** : [ADR-0094](0094-gate-leger-version-et-accord-de-lancement-distinct.md) — dépend de
- **REF-004** : [Documentation GitLab — `glab mr create`](https://gitlab.com/gitlab-org/cli/blob/main/docs/source/mr/create.md)
- **REF-005** : [Documentation GitHub — `gh pr create`](https://cli.github.com/manual/gh_pr_create)
