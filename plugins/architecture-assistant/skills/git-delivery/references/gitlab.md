# GitLab (`glab`)

Vocabulaire : GitLab parle de **Merge Request (MR)**, pas de Pull Request.

## Authentification

- **Git (clone, push)** : SSH avec la clé de l'environnement, ou HTTPS avec jeton. Pour SSH, vérifier la clé d'hôte (§ SSH ci-dessous).
- **API / `glab mr create`** : jeton fourni par l'environnement, hors dépôt, avec **portée `api`** : variable `GITLAB_TOKEN`, ou `glab auth login --hostname <hôte> --stdin` alimenté depuis l'environnement. Ne jamais afficher, journaliser ni commiter le jeton.
- Contrôle avant ouverture : `glab auth status`. Un `401` signifie « jeton absent ou invalide » : le push SSH peut marcher, pas la création de MR par `glab`.
- Instance auto-hébergée : ajouter `--hostname <hôte>` ou `GITLAB_HOST=<hôte>`.
- Si `glab` est absent ou non authentifié (`401`), la livraison `pr` **est bloquée** : signaler la cause factuelle sur l'issue, sans secret et sans repli sur un lien « nouvelle MR » ; l'humain décide de la suite. Aucune fusion par l'agent.

## Mode 1 : branche d'issue + MR

```bash
# 1. Se placer sur la branche d'issue source (fournie)
git checkout "<branche-source>"

# 2. Vérifier l'intégrité des fichiers du périmètre (existence, contenu non vide)
git status

# 3. Stager explicitement le PÉRIMÈTRE de l'issue + sous-tâches
git add <fichiers-propres-a-l-issue>
#    Fichier PARTAGÉ avec une autre issue : stage par HUNK
git add -p <fichier-partage>        # y uniquement pour les hunks de l'issue

# 4. Relire l'index AVANT de commiter
git diff --cached --stat            # détail : git diff --cached

# 5. Commiter
git commit -m "<type>(<scope>): <résumé de la mise à disposition>"

# 6. Pousser la branche source avec suivi distant
git push -u origin "<branche-source>"

# 7. Ouvrir la MR vers la branche cible fournie (après contrôle glab auth status conforme)
glab mr create \
  --source-branch "<branche-source>" \
  --target-branch "<branche-cible>" \
  --title "<titre concis>" \
  --description "<résumé des livrables mis à disposition>" \
  --yes
```

## Mode 2 : dépôt externe

Suivre [`depot-externe.md`](depot-externe.md). Ensuite, selon la livraison :

- **`commit-seul`** : aucun push ni `glab mr create` ; remonter le hash du commit et les `sha256` des fichiers.
- **`push-seul`** : ne pas créer de MR ; remonter forge, dépôt, branche poussée, hash du commit et fichiers.
- **`pr`** : depuis le clone isolé après le push, `glab mr create` comme ci-dessus ; remonter le lien de la MR.

## SSH

Empreintes publiées par GitLab.com (la clé relevée par `ssh-keyscan` doit en donner une identique) :

| Algorithme | SHA256 |
| --- | --- |
| ED25519 | `SHA256:eUXGGm1YGsMAS7vkcx6JOJdOGHPem5gQp4taiCfCLB8` |
| ECDSA | `SHA256:HbW3g8zUjNSksFbqTiUWPWg2Bq1x8xdGUrliXFzSnUw` |
| RSA | `SHA256:ROQFvPThGrW4RuWLoL9tq9I9zJ42fK4XywyRtbOz/EQ` |

Source : <https://docs.gitlab.com/user/gitlab_com/#ssh-host-keys-fingerprints>. Pour une instance auto-hébergée, l'empreinte vient de l'administrateur de l'instance : si elle n'est pas fournie, signale-le et arrête-toi.

Passer l'empreinte ED25519 à `push_files.py --expected-fingerprint` (voir `depot-externe.md`).
