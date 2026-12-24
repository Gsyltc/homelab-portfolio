# GitHub (`gh`)

Authentification fournie par l'environnement (`gh auth status`, ou `GH_TOKEN`). Ne jamais afficher ni commiter le jeton. Sur `401`, outil absent ou authentification refusée, la livraison `pr` est bloquée : signaler la cause factuelle sur l'issue, sans secret ni repli sur un lien « nouvelle PR » ; l'humain décide de la suite. Aucune fusion par l'agent.

## Mode 1 : branche d'issue + PR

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

# 7. Ouvrir la PR vers la branche cible fournie
gh pr create \
  --base "<branche-cible>" \
  --head "<branche-source>" \
  --title "<titre concis>" \
  --body "<résumé des livrables mis à disposition>"
```

## Mode 2 : dépôt externe

Suivre [`depot-externe.md`](depot-externe.md). Pour la livraison `pr`, depuis le clone isolé après le push :

```bash
gh pr create --repo "<propriétaire>/<dépôt>" --base "<branche-base>" --head "<branche>" \
  --title "<titre>" --body "<résumé>"
```

Livraison `commit-seul` : aucun push ni `gh pr create` ; remonter le hash du commit et les `sha256`. Livraison `push-seul` : ne pas appeler `gh pr create`.

## SSH

Si le remote est en SSH et que la clé d'hôte `github.com` est absente du `known_hosts` de l'utilisateur, passer cette empreinte Ed25519 publiée par GitHub à `push_files.py --expected-fingerprint` (voir `depot-externe.md`) :

```
SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU
```

Source : <https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints>.
