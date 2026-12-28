---
name: git-delivery
description: >
    Capacité technique de mise à disposition par Git, sur GitHub ou GitLab : commiter des fichiers puis ouvrir une Pull Request / Merge Request vers une branche cible donnée (`pr`), pousser la branche seule (`push-seul`) ou rester au commit local (`commit-seul`), sans toucher au checkout partagé en mode 2. Détecte la forge depuis la configuration du dépôt (`.git/config`) et charge uniquement sa référence. Ne fusionne jamais. Utiliser lorsqu'une mise à disposition par Git est explicitement demandée et que la branche cible est déjà fournie. Déclencheurs : « commit + PR », « ouvrir une PR », « merge request », « pousser la branche d'issue », « pousser les fichiers dans le repo gitlab », « mise à disposition par Git ».
compatibility: Nécessite git et l'outil de la forge détectée. Authentification fournie par l'environnement, jamais par la skill.
---

# Mise à disposition par Git (commit + PR/MR, commit seul, push de fichiers)

Cette skill fournit **uniquement la capacité technique** : commiter, pousser, ouvrir une PR ou une MR selon la forge détectée, dont la procédure est décrite dans une référence dédiée. Elle **ne porte aucune logique de workflow** : la décision de livrer, la demande d'accord humain, le niveau de livraison et la résolution de la branche cible sont décidés en amont par le coordinateur du workflow ou par l'humain. Tu reçois une **tâche déjà cadrée** ; tu exécutes, tu remontes le résultat. La fusion n'est jamais exécutée ni initiée : elle demande une seconde approbation humaine explicite, distincte de l'accord de livraison.

Les chemins `scripts/` et `references/` de cette skill sont relatifs au répertoire de la skill.

## Workflow

- Step 1: Prérequis tous reçus (sinon blocage signalé sur l'issue)
- Step 2: Forge détectée avec `scripts/detect_forge.py <dépôt>` → `github`/`gitlab` (code 0), une seule référence chargée
- Step 3: Mode retenu (1 branche d'issue, 2 dépôt externe) et livraison (`pr`, `push-seul`, `commit-seul`)
- Step 4: `git diff --cached` ne contient que le périmètre
- Step 5: Commit sur la branche dédiée ; push sans force hors `main`/`ci`/`master` sauf `commit-seul` ; mode 2 (`pr` / `push-seul`) : `scripts/push_files.py` → code 0 et `"pushed": true` ; mode 2 `commit-seul` : commit dans le clone jetable sans push ([`references/depot-externe.md`](references/depot-externe.md))
- Step 6: PR/MR ouverte si la livraison attendue est `pr` selon la référence de la forge détectée, sans repli sur un lien « nouvelle PR / MR » ; sur `401` ou auth absente, blocage signalé
- Step 7: Résultat remonté sur l'issue (champs de « Remontée ») ; alignement local post-merge seulement sur confirmation humaine

## Critères de complétion

- [ ] `python3 scripts/detect_forge.py <répertoire-du-dépôt>` affiche `github` ou `gitlab` (code de sortie 0) et une seule référence de forge a été chargée
- [ ] `git diff --cached --name-only` ne liste que les fichiers du périmètre fourni (aucun hunk d'une autre issue)
- [ ] Mode 2 (`pr` ou `push-seul`) : `scripts/push_files.py` se termine avec le code 0 et son JSON contient `"pushed": true`, avec un `sha256` par fichier ; `commit-seul` suit [`references/depot-externe.md`](references/depot-externe.md) sans push
- [ ] Si un push a eu lieu : la branche n'est ni `main` ni `ci` ni `master`, aucun push forcé (`git log origin/<branche> -1` renvoie le hash du commit remonté)
- [ ] Si `pr` était attendu : PR/MR ouverte avec son lien remonté, ou `401` / auth absente signalée comme blocage sans repli silencieux
- [ ] L'issue contient un commentaire avec les champs de « Remontée » : forge, dépôt, branches, hash, fichiers, lien PR/MR (ou statut `commit-seul` / « PR/MR non créée »)

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Prérequis fournis par le demandeur

Ne devine jamais ces éléments. S'il en manque un, signale-le sur l'issue et arrête-toi.

- **Accord humain explicite** pour le niveau de livraison retenu (`pr`, `push-seul` ou `commit-seul`). Sans lui : ni commit, ni push, ni PR/MR. Cet accord n'autorise jamais la fusion.
- **Branche cible (base)** : déjà résolue. Tu ne la résous pas. Si la branche fournie n'existe pas sur le remote, **arrête-toi et demande** : ne la remplace pas par la branche par défaut.
- **Périmètre des fichiers** : tous les fichiers de la tâche et de ses sous-tâches, avec leur chemin cible.
- **Nom de la branche à créer** (ou branche d'issue source, en mode 1).
- **Hooks Git** : exigés ou non. S'ils le sont, mode 2 avec `--hooks` (mode 1 : commit sans `--no-verify`, hooks installés ou `pre-commit run`) ; un hook en erreur arrête la livraison ([`references/depot-externe.md`](references/depot-externe.md)).
- **Identité du commit** (nom et courriel) : fournie par le demandeur ou par les instructions de l'agent. Ne jamais emprunter celle d'un autre agent ni modifier la configuration git partagée.
- **Livraison attendue** : `pr` (commit + push + ouvrir la PR/MR), `push-seul` (commit + push sans PR/MR) ou `commit-seul` (commit sur la branche dédiée, sans push ni PR/MR).
- **Prérequis d'authentification pour `pr`** : ceux de la référence de la forge détectée, contrôlés avant l'ouverture. Un `401`, un jeton absent ou un outil manquant arrête l'ouverture et est signalé factuellement, sans afficher de secret et sans repli sur un lien « nouvelle PR / MR ».
- **Séquencement** : uniquement après la réalisation **et** la revue, et la validation humaine des livrables. La mise à disposition est un acte de fin de cycle.

## Détecter la forge

La forge se lit dans la configuration du dépôt (`.git/config`, clé `remote.origin.url`). Le script le fait pour toi :

```bash
python3 scripts/detect_forge.py <répertoire-du-dépôt>     # dépôt déjà cloné
python3 scripts/detect_forge.py --url <url-du-remote>     # avant de cloner
```

| Sortie | Référence à charger |
| --- | --- |
| `github` | [`references/github.md`](references/github.md) |
| `gitlab` | [`references/gitlab.md`](references/gitlab.md) |
| `bitbucket` ou `unknown` (code 2) | Pas de procédure outillée : signale-le sur l'issue au lieu de contourner |

Charge **seulement** la référence de la forge détectée.

Forge auto-hébergée dont l'hôte ne contient pas « gitlab » : forcer par `GIT_DELIVERY_FORGE=<forge>` ou `git config git-delivery.forge <forge>` (valeurs : `github`, `gitlab`, `bitbucket`).

## Choisir le mode

| Mode | Quand | Procédure |
| --- | --- | --- |
| **1. Branche d'issue** | Le checkout est dédié à l'issue, sur sa branche `feature/<id-issue>-<slug-court>`, sans changement étranger | Référence de la forge, section « Mode 1 » |
| **2. Dépôt externe** | Le dépôt est un checkout **partagé** (branche autre, modifications d'autrui), ou n'est pas celui de la tâche, ou il n'y a pas de branche d'issue | `scripts/push_files.py` ([`references/depot-externe.md`](references/depot-externe.md)), puis la référence de la forge pour l'authentification et la PR/MR |

En cas de doute (changements non commités qui ne sont pas les tiens dans le checkout), prends le mode 2.

## Règles communes

- **Ne jamais décider s'il faut faire la PR/MR** : le demandeur l'a décidé.
- **Ne pas pousser sur `main`/`ci`/`master`**, ne jamais forcer un push, **ne jamais fusionner ni initier de fusion** : la fusion demande toujours une seconde approbation humaine explicite, distincte de l'accord de livraison.
- Stage **explicite** du périmètre (pas de `git add .`). Fichier partagé entre issues : stage **par hunk** (`git add -p` ou `git apply --cached` sur un patch ciblé), puis relis `git diff --cached` : aucun hunk d'une autre issue. En cas de doute sur un hunk, signale l'ambiguïté au lieu de commiter.
- **Aucun secret** dans un commit (clé, `.env`, jeton) ni dans une sortie ou un commentaire.
- **Ne pas modifier le checkout ou la configuration d'autrui** : ni `git checkout`/`reset`/`stash` dans un checkout partagé, ni `~/.ssh/known_hosts`, ni désactivation de la vérification de la clé d'hôte. L'alignement local post-merge n'a lieu qu'après confirmation humaine du merge (voir ci-dessous).
- **Ne pas attendre la CI** : une fois la PR/MR ouverte (ou la branche poussée / le commit remonté), remonte le résultat. Le gate de fusion n'est pas un critère d'acceptation de ta tâche.
- Outil de la forge manquant, `401` ou authentification refusée, accord non transmis, conflit : signale le blocage sur l'issue sans contourner ni repli silencieux sur un lien « nouvelle PR / MR ».

## Alignement local post-merge

Uniquement après **confirmation humaine du merge** :

1. `git fetch origin master` puis vérifier que le commit fusionné est présent dans `origin/master`.
2. `git status --porcelain` : repérer les modifications non commitées de l'humain.
3. `git checkout master` puis `git pull --ff-only origin master`, en préservant ces modifications.
4. Sur commit absent d'`origin/master`, bascule ou `pull --ff-only` en échec, divergence ou conflit : **arrêter et signaler** ; jamais `reset --hard`, `clean`, `stash` automatique ni force push.

## Messages

Message de commit, titre et description de PR/MR : [`references/gabarits.md`](references/gabarits.md).

## Remontée

Remonte sur l'issue : forge, dépôt, branche source, branche de base, hash du commit, liste des fichiers livrés (avec `sha256` en mode 2), lien de la PR/MR (ou « commit seul » / « PR/MR non créée » avec cause factuelle, sans secret), statut. La fusion et l'alignement local ne sont jamais initiés sans la validation humaine correspondante.
