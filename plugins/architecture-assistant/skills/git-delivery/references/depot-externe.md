# Mode 2 : dépôt externe, clone isolé

À utiliser quand le dépôt cible est un checkout **partagé** (autre branche, modifications non commitées d'autrui), n'est pas celui de la tâche, ou n'a pas de branche d'issue. Le principe : **ne jamais travailler dans le checkout existant**. Tout se passe dans un clone jetable, créé dans le répertoire de travail de l'agent et supprimé en fin de script.

## Entrées

URL du dépôt, branche de base (existante), nom de la nouvelle branche, correspondance `fichier source → chemin relatif cible`, identité du commit (nom, courriel), message de commit ([`gabarits.md`](gabarits.md)), livraison (`pr`, `push-seul` ou `commit-seul`), accord humain explicite (jamais de fusion).

Nom de branche : suivre la convention du dépôt, observée avant (`git ls-remote --heads <url>`) et citée dans la remontée. Ne pas inventer de préfixe.

## Exécution

```bash
python3 scripts/push_files.py \
  --url "<url>" --base "<base>" --branch "<nouvelle-branche>" \
  --name "<nom>" --email "<courriel>" --message "<message>" \
  --file "<source>:<chemin/relatif/cible>" [--file ...] \
  [--expected-fingerprint "SHA256:..."] [--hooks] [--dry-run]
```

`--dry-run` fait tout sauf le push : à lancer d'abord quand un doute existe.

Le script, dans l'ordre :

1. contrôle la clé d'hôte SSH si `--expected-fingerprint` est donné (voir plus bas) ;
2. vérifie que la **base existe** (code 3 sinon : arrêt et demande, jamais de remplacement par la branche par défaut) et que la **nouvelle branche n'existe pas** (code 4) ;
3. clone `--single-branch --depth 1`, crée la branche ;
4. copie chaque fichier, refuse d'écraser un fichier existant (code 5), refuse les chemins absolus, `..` et `.git/` (code 2), compare les `sha256` source et copie ;
5. stage chemin par chemin et vérifie que l'index ne contient **que** ces fichiers (code 7) ;
6. commite avec l'identité fournie (`git -c`, sans toucher à la configuration git), pousse sans force ;
7. supprime le clone et imprime un JSON : `commit`, `branch`, `pushed`, `files` avec leur `sha256`.

Le JSON alimente la remontée. Pour `commit-seul`, reproduire les vérifications 1 à 5 dans le clone jetable (et `pre-commit run` si les hooks sont exigés), commiter avec l'identité fournie (`git -c`) puis supprimer le clone **sans push** ; remonter le hash du commit avec les `sha256` des fichiers. Après le push, la livraison `pr` ou `push-seul` suit la référence de la forge ; sur `401` ou authentification absente pour `pr`, signaler le blocage sans repli sur un lien « nouvelle PR / MR ».

## Hooks du dépôt (`--hooks`)

À passer quand le demandeur exige les hooks Git. En cas d'erreur, le script ne rend que les noms de hooks, les fichiers et les lignes, jamais la sortie brute. Le script lance `pre-commit run` sur tous les fichiers indexés, avant le commit, sans les secrets de l'environnement ni `SKIP`.

| Résultat | Code | Conduite |
| --- | --- | --- |
| Hooks conformes | 0 (`"hooks": "conformes"`) | Livraison normale |
| Dépôt sans `.pre-commit-config.yaml` | 0 (`"hooks": "absents"`) | Livraison, avec un avertissement dans la remontée |
| Hook en erreur, ou fichier modifié par un hook | 8 | Aucun commit ni push : remonter les hooks et les fichiers en cause, sans corriger soi-même |
| Hooks impossibles à exécuter (outil absent, hooks non téléchargeables) | 9 | Aucun commit ni push : remonter la cause |

Jamais `--no-verify`, ni relance sans `--hooks`. Aucune valeur secrète dans la remontée.

## Clé d'hôte SSH

Si la clé de l'hôte est absente du `known_hosts` de l'utilisateur, **ne pas** désactiver la vérification (`StrictHostKeyChecking=no`) et **ne pas** écrire dans `~/.ssh/known_hosts`. Passer l'empreinte ED25519 publiée par la forge (`github.md`, `gitlab.md`) à `--expected-fingerprint` : le script relève la clé de l'hôte (`ssh-keyscan`) dans un fichier temporaire, compare l'empreinte et s'arrête (code 6) si elle diffère. Si la clé est déjà connue de l'utilisateur, l'option est inutile.

Instance auto-hébergée sans empreinte publiée : demander l'empreinte à l'administrateur, ne pas la deviner.

## Contrôles avant de remonter

- Aucun secret dans les fichiers livrés (relecture rapide).
- Rien n'a été poussé sur la branche par défaut ; le checkout partagé d'origine n'a pas été touché.
- Sans le script (indisponible, forge particulière), reproduire les mêmes étapes à la main dans un clone jetable, dans l'ordre ci-dessus.
