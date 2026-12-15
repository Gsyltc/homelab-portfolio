# Créer la clé de version d'une stack

Cas **écriture encadrée** sans question : la version est validée au Cadrage, non secrète.
Identité d'écriture dédiée ; voir [`layout-et-identifiants.md`](layout-et-identifiants.md) si nécessaire.
Autre cas de clé de version (mise à jour d'un service existant) : [`ecrire-cle-version.md`](ecrire-cle-version.md).

## Quand

Après le dépôt des fichiers, pour la clé de version (`VERSION` ou `VERSION_<NOM_DU_SERVICE>`)
de `vault.variables`, sur la version validée au Cadrage. Aucune autre clé, aucun autre montage.
**Création seule** : une clé existante n'est jamais modifiée ni supprimée.

## Commande

La version est lue dans `parametres.json` (champ `valeur` de la clé de version), jamais en argument.

```bash
# 1. Au Cadrage : empreinte de (stack, clés, versions), à montrer avec la ligne de version.
bash "$SKILL_DIR/scripts/vault-create-version-key.sh" \
  --stack "$STACK" --parametres ".a-valider/<id-tâche>/$STACK/parametres.json" --print-digest

# 2. Au Déploiement : empreinte validée au Cadrage.
bash "$SKILL_DIR/scripts/vault-create-version-key.sh" \
  --stack "$STACK" --parametres ".a-valider/<id-tâche>/$STACK/parametres.json" \
  --accept-sha256 <empreinte validée>
```

- Une version modifiée après la validation produit une autre empreinte : le script refuse d'écrire.
- Valeur provisoire (`-`, vide, `to_change`) ou hors format (lettres, chiffres, `. _ + -`, 64 caractères au plus) : refusée.
- **Check-and-set** : lecture stricte de l'objet (404 = objet absent, `cas: 0`), ajout de la seule clé absente, rejet CAS : relire et recalculer, jamais forcer.

## Sortie et codes

Une ligne par clé : `<clé>: <statut>`, jamais une valeur.

| Statut | Sens |
| --- | --- |
| `écrite` | clé créée |
| `existante, non modifiée` | clé présente avec la même version |
| `existante, version différente` | clé présente, jamais écrasée ; écart à signaler |
| `à créer par l'humain` | Vault inaccessible, rien écrit (code 3) |
| `échec` | écriture non faite (code 1) |

## Identité et policy

- Identité d'écriture **dédiée** (`VAULT_WRITE_APPROLE_*`), sans repli sur l'identité de lecture.
- Policy : `read` + `create` + `update` sur `env_variables/data/<stack>`.
- **403 en écriture** : signaler au propriétaire du workspace, ne jamais contourner. Autres erreurs : [`diagnostic.md`](diagnostic.md).
