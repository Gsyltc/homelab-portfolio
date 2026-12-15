# Mode 2 : dépôt externe, clone isolé

À utiliser quand le dépôt cible est un checkout **partagé** (autre branche, modifications non commitées d'autrui), n'est pas celui de la tâche, ou n'a pas de branche d'issue. Le principe : **ne jamais travailler dans le checkout existant**. Tout se passe dans un clone jetable.

## Entrées

URL du dépôt, branche de base (existante), nom de la nouvelle branche, correspondance `fichier source → chemin cible`, identité du commit (nom, courriel), livraison (`pr` ou `push-seul`), accord humain explicite.

Nom de branche : suivre la convention du dépôt. Observer-la avant (`git ls-remote --heads <url>`) et la citer dans la remontée. Ne pas inventer un préfixe.

## Procédure

```bash
WORK="$(mktemp -d ./git-delivery.XXXXXX)"      # dans le répertoire de travail de l'agent, jamais dans /tmp partagé
trap 'rm -rf "$WORK"' EXIT

# 1. Clé d'hôte SSH : voir plus bas. GIT_SSH_COMMAND en provient.

# 2. La branche de base existe-t-elle ? Sinon STOP et demander.
git ls-remote --exit-code --heads "<url>" "<base>"

# 3. Clone isolé, une seule branche, sans historique inutile
git clone --single-branch --branch "<base>" --depth 1 "<url>" "$WORK/repo"
cd "$WORK/repo"
git checkout -b "<nouvelle-branche>"

# 4. La nouvelle branche existe-t-elle déjà sur le remote ? Si oui STOP et demander (pas d'écrasement).
git ls-remote --exit-code --heads origin "<nouvelle-branche>" && exit 1

# 5. Copier les fichiers : refuser d'écraser un fichier existant
for pair in "<src>:<dest-relatif>" ...; do
  src="${pair%%:*}"; dest="${pair#*:}"
  [ -e "$dest" ] && { echo "existe déjà : $dest" >&2; exit 1; }
  mkdir -p "$(dirname "$dest")" && cp "$src" "$dest"
  [ "$(sha256sum < "$src")" = "$(sha256sum < "$dest")" ] || exit 1   # intégrité
done

# 6. Stage explicite et relecture de l'index : uniquement les fichiers du périmètre
git add -- <dest-relatif> ...
git diff --cached --stat

# 7. Commit avec l'identité fournie, sans modifier la configuration git d'autrui
git -c user.name="<nom>" -c user.email="<courriel>" commit -m "<type>(<scope>): <résumé>"

# 8. Push de la nouvelle branche, sans force
git push -u origin "<nouvelle-branche>"
```

Si le clone est en SSH, exporter avant l'étape 2 la variable construite au § « Clé d'hôte SSH ».

Après le push : livraison `pr` ou `push-seul` selon la référence de la forge. Le clone est supprimé à la sortie (`trap`). Remonter le hash (`git rev-parse HEAD`), les fichiers et leurs `sha256`.

## Clé d'hôte SSH

Si la clé de l'hôte est absente du `known_hosts` de l'utilisateur, **ne pas** désactiver la vérification (`StrictHostKeyChecking=no`) et **ne pas** écrire dans `~/.ssh/known_hosts`. Contrôler la clé contre l'empreinte publiée par la forge (références `github.md` et `gitlab.md`), dans un fichier temporaire :

```bash
KH="$WORK/known_hosts"
ssh-keyscan -t ed25519 "<hôte>" > "$KH" 2>/dev/null
ssh-keygen -lf "$KH"      # l'empreinte SHA256 doit être IDENTIQUE à celle publiée ; sinon STOP
export GIT_SSH_COMMAND="ssh -o UserKnownHostsFile=$KH -o StrictHostKeyChecking=yes"
```

Empreinte différente ou absente de la référence : arrêt et signalement. Si la clé d'hôte est déjà connue de l'utilisateur, cette étape est inutile.

## Contrôles avant de remonter

- `git diff --cached --stat` ne liste que les fichiers du périmètre.
- Aucun fichier existant écrasé, aucun secret dans les fichiers (relecture rapide).
- Rien n'a été poussé sur la branche par défaut ; le checkout partagé d'origine n'a pas été touché.
