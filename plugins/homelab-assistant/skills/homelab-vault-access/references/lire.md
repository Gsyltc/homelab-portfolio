# Lire les secrets et variables d'une stack

Cas **lecture seule** : aucun accord humain n'est requis. Identité de lecture ; voir
[`layout-et-identifiants.md`](layout-et-identifiants.md) si les identifiants ou le layout ne sont
pas encore connus.

Aucune valeur de secret n'est émise. Seuls sortent des noms de clés, une présence et un numéro de
version.

| Commande | Sortie | Code de sortie |
| --- | --- | --- |
| `keys --stack <s> [--mount services\|env_variables]` | noms de clés, un par ligne | 0 ; 1 si l'objet est absent |
| `has --stack <s> --key <CLE> [--mount …]` | `présente` / `absente` | 0 présente, 2 absente, 1 erreur |
| `version --stack <s> --key <VERSION\|VERSION_<NOM_DU_SERVICE>>` | numéro de version courant | 0 ; 1 si la clé est absente |
| `mounts` | montages KV et leur version (diagnostic) | 0 ; 1 si refusé |

```bash
bash "$SKILL_DIR/scripts/vault-read.sh" keys    --stack multica --mount services
bash "$SKILL_DIR/scripts/vault-read.sh" has     --stack multica --key DB_PASSWORD
bash "$SKILL_DIR/scripts/vault-read.sh" version --stack prometheus --key VERSION_PROMETHEUS
```

- `keys` liste les **noms** de clés ; c'est une information acceptable. Ne jamais les passer à une
  commande qui afficherait leur valeur.
- `version` est la **seule** commande qui affiche une valeur, car un numéro de version n'est pas un
  secret. Le motif de clé est contrôlé (`VERSION` / `VERSION_<NOM_DU_SERVICE>`) : aucune autre clé
  ne peut être lue par cette commande. C'est la lecture d'Idéation pour l'analyse d'impact
  ([`version-impact-analysis`](../../../../../homelab/common/stages/initialisation/version-impact-analysis.md)) ;
  la convention des clés est dans
  [`service-version-update`](../../../../../homelab/scopes/service-version-update.md).
- `has` répond sur la **présence** seule, sans lire la valeur : c'est la lecture attendue par
  l'invariant du sensor [`vault-secret-exists`](../../../../../homelab/sensors/sensors/vault-secret-exists.md).
- Pour un contrôle qui compare une valeur sans l'émettre, la logique vit dans le contrôle dédié, pas ici.
- 403, 404, montage inattendu ou échec d'authentification : voir
  [`diagnostic.md`](diagnostic.md). Ne jamais deviner une valeur absente.
