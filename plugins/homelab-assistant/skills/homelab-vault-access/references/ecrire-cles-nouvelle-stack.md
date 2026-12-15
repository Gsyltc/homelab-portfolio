# Créer les clés Vault d'une nouvelle stack

Cas **écriture encadrée** : ne s'ouvre qu'avec l'accord humain exigé ci-dessous. Identité
d'écriture dédiée ; voir [`layout-et-identifiants.md`](layout-et-identifiants.md) si nécessaire.

## Quand

Uniquement sur le « oui » explicite à la décision « écriture des clés Vault » du gate final
([`vault-keys-write`](../../../../../homelab/common/stages/deploiement/vault-keys-write.md)),
pour la **liste `vault` montrée** avec la décision. Une liste modifiée après le « oui »
**annule** l'accord. **Création seule** : une clé existante n'est jamais modifiée ni supprimée.

## Entrées

- `--parametres <parametres.json>` : noms, catégories et montages (`vault.secrets` → `services`,
  `vault.variables` → `env_variables`) ; **aucune valeur** dans ce fichier.
  Les clés de version (`VERSION`, `VERSION_<NOM_DU_SERVICE>`) sont ignorées, avec leur valeur :
  elles relèvent de [`creer-cle-version.md`](creer-cle-version.md).
- Valeurs validées sur **stdin** : objet JSON `{"NOM_CLE": "valeur"}`, jamais en argument ni sur
  disque. Une clé `generable` n'en a pas besoin.
- `--hex-key <CLE>` (répétable) pour une clé `generable` dont l'application exige de l'hexadécimal.

```bash
# 1. Empreinte de la section vault — n'écrit rien, ne contacte pas Vault.
bash "$SKILL_DIR/scripts/vault-create-stack-keys.sh" \
  --stack "$STACK" --parametres ".a-valider/<id-tâche>/$STACK/parametres.json" --print-digest

# 2. Après le « oui » : même fichier, empreinte affichée.
printf '%s' '{"TZ":"Europe/Paris"}' | bash "$SKILL_DIR/scripts/vault-create-stack-keys.sh" \
  --stack "$STACK" --parametres ".a-valider/<id-tâche>/$STACK/parametres.json" \
  --hex-key APP_KEY --accept-sha256 <empreinte affichée>
```

## Liaison à l'accord humain

- L'empreinte est le sha256 de la section `vault` **canonisées** (`jq -S -c`) : noms et catégories
  des deux listes, rien d'autre. La montrer avec la décision d'écriture des clés.
- `--accept-sha256 <empreinte>` atteste le « oui » : le script recalcule l'empreinte du fichier
  au moment de l'exécution et **refuse d'écrire** si elle diffère. Une liste modifiée après le
  « oui » annule l'accord ; il faut réafficher et redemander.
- Un drapeau d'acceptation nu n'existe plus : sans `--accept-sha256`, rien n'est écrit.

## Règle d'écriture par catégorie

| `categorie` | Écriture | Sans valeur validée |
| --- | --- | --- |
| `generable` (sensible ou doute) | valeur générée (`openssl`), préfixée `to_change-` | valeur générée quand même |
| `variable` (non secret, connu) | valeur validée, telle quelle | `à créer par l'humain` |
| `humain` (défaut si absente) | valeur déduite **validée par l'humain** à l'Idéation/Cadrage, sans marqueur | `à créer par l'humain` |

- **Sentinelles** : `to_change` est réservé aux `generable` ; `-`, vide ou espaces seuls, et toute
  valeur contenant `to_change` sont refusées pour `variable` et `humain` (clé non écrite).
- **Check-and-set** : lecture de `metadata.version`, ajout des seules clés absentes, écriture de
  l'objet entier avec `options.cas` (`cas: 0` si l'objet n'existe pas). Rejet CAS : relire et
  recalculer, jamais forcer.
- **Sortie** : une ligne par clé, statut `écrite` | `existante, non modifiée` |
  `à créer par l'humain` | `échec`. Tracer ces lignes sur l'issue, jamais une valeur.

## Identité et policy

- Identité d'écriture **dédiée** (`VAULT_WRITE_APPROLE_*`), absente de l'environnement des autres
  agents, **sans repli** sur l'identité de lecture.
- Policy nominative : `read` + `create` + `update` sur `services/data/<stack>` et
  `env_variables/data/<stack>`, sans joker, ni `delete`, ni `destroy`, ni `list`.
- **403 en écriture** : signaler au propriétaire du workspace, ne jamais contourner. Autres
  erreurs : [`diagnostic.md`](diagnostic.md).
