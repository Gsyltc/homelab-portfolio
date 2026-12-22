---
name: git-delivery
description: >
    Capacité technique de mise à disposition par Git, sur GitHub ou GitLab : commiter des fichiers puis ouvrir une Pull Request / Merge Request vers une branche cible donnée, ou pousser des fichiers validés sur une nouvelle branche d'un dépôt externe sans toucher à son checkout partagé. Détecte la forge depuis la configuration du dépôt (`.git/config`) et applique `gh` (GitHub) ou `glab` (GitLab). Utiliser lorsqu'un commit + PR/MR ou un push de fichiers vers un dépôt Git est explicitement demandé et que la branche cible est déjà fournie. Déclencheurs : « commit + PR », « ouvrir une PR », « merge request », « pousser la branche d'issue », « pousser les fichiers dans le repo gitlab », « mise à disposition par Git ».
compatibility: Nécessite git. `gh` pour GitHub, `glab` pour GitLab. Authentification (SSH, GH_TOKEN, GITLAB_TOKEN) fournie par l'environnement, jamais par la skill.
---

# Mise à disposition par Git (commit + PR/MR, push de fichiers)

Cette skill fournit **uniquement la capacité technique** : commiter, pousser, ouvrir une PR (GitHub) ou une MR (GitLab). Elle **ne porte aucune logique de workflow** : la décision de livrer, la demande d'accord humain et la résolution de la branche cible sont décidées en amont par le coordinateur du workflow ou par l'humain. Tu reçois une **tâche déjà cadrée** ; tu exécutes, tu remontes le résultat.

Les chemins `scripts/` et `references/` de cette skill sont relatifs au répertoire de la skill.

## Workflow

- Step 1: Prérequis tous reçus (sinon blocage signalé sur l'issue)
- Step 2: Forge détectée avec `scripts/detect_forge.py <dépôt>` → `github`/`gitlab` (code 0), une seule référence chargée
- Step 3: Mode retenu (1 branche d'issue, 2 dépôt externe)
- Step 4: `git diff --cached` ne contient que le périmètre
- Step 5: Branche poussée, sans force, hors `main`/`master` ; mode 2 : `scripts/push_files.py` → code 0 et `"pushed": true`
- Step 6: PR/MR ouverte si la livraison attendue est `pr`
- Step 7: Résultat remonté sur l'issue (champs de « Remontée »)

## Critères de complétion

- [ ] `python3 scripts/detect_forge.py <répertoire-du-dépôt>` affiche `github` ou `gitlab` (code de sortie 0) et une seule référence de forge a été chargée
- [ ] `git diff --cached --name-only` ne liste que les fichiers du périmètre fourni (aucun hunk d'une autre issue)
- [ ] Mode 2 : `scripts/push_files.py` se termine avec le code 0 et son JSON contient `"pushed": true`, avec un `sha256` par fichier
- [ ] La branche poussée n'est ni `main` ni `master`, et aucun push forcé n'a été exécuté (`git log origin/<branche> -1` renvoie le hash du commit remonté)
- [ ] L'issue contient un commentaire avec les champs de « Remontée » : forge, dépôt, branches, hash, fichiers, lien PR/MR ou statut

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Prérequis fournis par le demandeur

Ne devine jamais ces éléments. S'il en manque un, signale-le sur l'issue et arrête-toi.

- **Accord humain explicite** pour commiter et pousser. Sans lui : ni commit, ni push, ni PR/MR.
- **Branche cible (base)** : déjà résolue. Tu ne la résous pas. Si la branche fournie n'existe pas sur le remote, **arrête-toi et demande** : ne la remplace pas par la branche par défaut.
- **Périmètre des fichiers** : tous les fichiers de la tâche et de ses sous-tâches, avec leur chemin cible.
- **Nom de la branche à créer** (ou branche d'issue source, en mode 1).
- **Identité du commit** (nom et courriel) : fournie par le demandeur ou par les instructions de l'agent. Ne jamais emprunter celle d'un autre agent ni modifier la configuration git partagée.
- **Livraison attendue** : `pr` (ouvrir la PR/MR) ou `push-seul` (pousser la branche, sans PR/MR).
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
- **Ne pas pousser sur `main`/`master`**, ne jamais forcer un push, ne pas fusionner : la fusion reste humaine.
- Stage **explicite** du périmètre (pas de `git add .`). Fichier partagé entre issues : stage **par hunk** (`git add -p` ou `git apply --cached` sur un patch ciblé), puis relis `git diff --cached` : aucun hunk d'une autre issue. En cas de doute sur un hunk, signale l'ambiguïté au lieu de commiter.
- **Aucun secret** dans un commit (clé, `.env`, jeton) ni dans une sortie ou un commentaire.
- **Ne pas modifier le checkout ou la configuration d'autrui** : ni `git checkout`/`reset`/`stash` dans un checkout partagé, ni `~/.ssh/known_hosts`, ni désactivation de la vérification de la clé d'hôte.
- **Ne pas attendre la CI** : une fois la PR/MR ouverte (ou la branche poussée), remonte le résultat. Le gate de fusion n'est pas un critère d'acceptation de ta tâche.
- Outil manquant (`gh`, `glab`), authentification refusée, accord non transmis, conflit : signale le blocage sur l'issue sans contourner.

## Messages

Message de commit, titre et description de PR/MR : [`references/gabarits.md`](references/gabarits.md).

## Remontée

Remonte sur l'issue : forge, dépôt, branche source, branche de base, hash du commit, liste des fichiers livrés (avec `sha256` en mode 2), lien de la PR/MR (ou lien « nouvelle MR » si elle n'est pas créée), statut.
