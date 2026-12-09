# Diagnostic des erreurs Vault

Cas diagnostic : s'ouvre quand un appel échoue ou pour vérifier le layout. Aucune valeur de secret
n'est jamais lue ni affichée ici.

## 403 `permission denied`

La policy du rôle AppRole n'accorde pas le chemin ou la capability. Le signaler au propriétaire du
workspace avec le chemin et la capability manquante :

- lecture : `read` sur `<montage>/data/*` ;
- écriture de version : `update` sur `env_variables/data/<service>` ;
- création des clés d'une nouvelle stack : `read` + `create` + `update` sur
  `services/data/<stack>` et `env_variables/data/<stack>`.

Un 403 ne dit rien de l'existence du chemin. Ne jamais tenter un autre chemin, une autre identité
ni une autre méthode pour contourner.

## 404

Chemin absent pour ce token. Les commandes de lecture tentent une fois le montage générique
`secret/data/<montage>/<stack>` (layout historique), puis s'arrêtent ; les écritures ne lisent que
le montage dédié (404 = objet absent). Ne jamais deviner ni remplacer la donnée manquante.

## Échec d'authentification

- Identifiants absents : **STOP**, demander au propriétaire du workspace de les définir dans
  l'environnement de l'agent. Aucun repli d'une identité sur l'autre.
- Token vide ou refusé : `secret_id` probablement expiré ou consommé ; demander un nouveau
  `secret_id` au propriétaire du workspace. Ne jamais répéter `role_id` ni `secret_id`.
- Vault injoignable (`000`) : vérifier `VAULT_ADDR` et l'accès réseau, sans exposer
  d'identifiant.

## Montages

`bash "$SKILL_DIR/scripts/vault-read.sh" mounts` liste les montages KV et leur version si
`sys/mounts` est autorisé. Un 403 y est normal sur une policy restrictive : revenir aux chemins
documentés dans [`layout-et-identifiants.md`](layout-et-identifiants.md).

## Écriture refusée par le script

- `acceptation humaine explicite absente` : l'accord du gate n'est pas donné ; ne pas relancer
  sans l'accord. Le script exige `--accept-sha256` : si l'empreinte diffère de celle montrée à
  l'humain, réafficher la liste avec `--print-digest` et redemander un « oui », jamais forcer.
- `échec après 3 tentatives CAS` : écriture concurrente persistante ; relire l'état et signaler,
  ne jamais forcer l'écriture.
