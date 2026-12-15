# GitLab (`glab`)

Vocabulaire : GitLab parle de **Merge Request (MR)**, pas de Pull Request.

## Authentification

- **Git (clone, push)** : SSH avec la clé de l'environnement, ou HTTPS avec jeton. Pour SSH, vérifier la clé d'hôte (§ SSH ci-dessous).
- **API / `glab mr create`** : jeton fourni par l'environnement, hors dépôt : variable `GITLAB_TOKEN`, ou `glab auth login --hostname <hôte> --stdin` alimenté depuis l'environnement. Ne jamais afficher, journaliser ni commiter le jeton.
- Contrôle : `glab auth status`. Un `401` signifie « jeton absent ou invalide » : le push SSH peut marcher, pas la création de MR par `glab`.
- Instance auto-hébergée : ajouter `--hostname <hôte>` ou `GITLAB_HOST=<hôte>`.

Si `glab` est absent ou non authentifié, la livraison `pr` se replie sur le **lien « nouvelle MR »** (voir ci-dessous) et le signale sur l'issue.

## Mode 1 : branche d'issue + MR

Les étapes 1 à 6 sont celles du mode 1 de [`github.md`](github.md) (checkout de la branche source, vérification, stage explicite ou par hunk, relecture de l'index, commit, `git push -u origin <branche-source>`). Puis :

```bash
glab mr create \
  --source-branch "<branche-source>" \
  --target-branch "<branche-cible>" \
  --title "<titre concis>" \
  --description "<résumé des livrables mis à disposition>" \
  --yes
```

## Mode 2 : dépôt externe

Suivre [`depot-externe.md`](depot-externe.md). Ensuite, selon la livraison :

- **`push-seul`** : ne pas créer de MR. Remonter le lien « nouvelle MR » pour que l'humain décide :

  ```
  https://<hôte>/<groupe>/<projet>/-/merge_requests/new?merge_request%5Bsource_branch%5D=<branche>
  ```

  Ajouter `&merge_request%5Btarget_branch%5D=<base>` pour pré-remplir la cible.
- **`pr`** : depuis le clone isolé après le push, `glab mr create` comme ci-dessus.

## SSH

Empreintes publiées par GitLab.com (la clé relevée par `ssh-keyscan` doit en donner une identique) :

| Algorithme | SHA256 |
| --- | --- |
| ED25519 | `SHA256:eUXGGm1YGsMAS7vkcx6JOJdOGHPem5gQp4taiCfCLB8` |
| ECDSA | `SHA256:HbW3g8zUjNSksFbqTiUWPWg2Bq1x8xdGUrliXFzSnUw` |
| RSA | `SHA256:ROQFvPThGrW4RuWLoL9tq9I9zJ42fK4XywyRtbOz/EQ` |

Source : <https://docs.gitlab.com/user/gitlab_com/#ssh-host-keys-fingerprints>. Pour une instance auto-hébergée, l'empreinte vient de l'administrateur de l'instance : si elle n'est pas fournie, signale-le et arrête-toi.

Passer l'empreinte ED25519 à `push_files.py --expected-fingerprint` (voir `depot-externe.md`).
