# Écrire la clé de version d'un service

Cas **écriture encadrée** : ne s'ouvre qu'avec l'accord humain exigé ci-dessous. Identité de
lecture ; voir [`layout-et-identifiants.md`](layout-et-identifiants.md) si nécessaire.

## Quand

Uniquement sur le « oui » explicite du **gate léger unique** de
[`version-update-approval`](../../../../../homelab/common/stages/validation/version-update-approval.md),
qui autorise l'écriture de la clé (le lancement Kestra a son accord distinct) ; l'écriture est exécutée par
[`version-update-application`](../../../../../homelab/common/stages/deploiement/version-update-application.md). Absence de réponse =
non. Aucune autre clé, aucun autre montage.

Seconde écriture autorisée : la remise de l'ancien numéro sur abandon écrit du déploiement
([`version-update-application`](../../../../../homelab/common/stages/deploiement/version-update-application.md) Step 4).
Elle a sa propre empreinte, de (stack, clé, ancien numéro), montrée avec la décision d'abandon : la
validation de cette décision par l'humain l'autorise. Même commande et mêmes garde-fous, avec
l'ancien numéro sur stdin.

## Commande

La version est lue sur **stdin**, jamais en argument. L'écriture est liée à la décision par son
**empreinte** : montrer l'empreinte à l'humain avec la décision, puis la lui faire confirmer.

```bash
# 1. Empreinte de (stack, clé, version) — n'écrit rien, ne contacte pas Vault.
printf '%s\n' "$VERSION" | bash "$SKILL_DIR/scripts/vault-write-version.sh" \
  --stack <service> --key VERSION --print-digest

# 2. Après le « oui » : même version, empreinte affichée.
printf '%s\n' "$VERSION" | bash "$SKILL_DIR/scripts/vault-write-version.sh" \
  --stack <service> --key VERSION --accept-sha256 <empreinte affichée>
```

- `--accept-sha256` remplace tout drapeau d'acceptation nu : le script recalcule l'empreinte de
  `(stack, clé, version)` et **refuse d'écrire** si elle diffère de celle montrée à l'humain.
  Toute modification après le « oui » annule l'accord ; il faut alors réafficher et redemander.
- Sans `--accept-sha256`, le script refuse d'écrire. `--print-digest` et `--accept-sha256` sont
  exclusifs.
- `--key` est contrôlé : `VERSION` ou `VERSION_<NOM_DU_SERVICE>` uniquement.
- **Read-modify-write + check-and-set** : l'objet complet est relu (lecture **stricte**, sans
  repli sur `secret/`), seule la clé de version est remplacée, toutes les autres clés sont
  réécrites à l'identique. Rejet CAS (écriture concurrente) : le script relit et recalcule,
  **jamais forcer**, et échoue après 3 tentatives.
- Une valeur provisoire (`-`, vide, `to_change`) est refusée : `VERSION` reste hors du périmètre
  des valeurs provisoires ([ADR-0057](../../../../../decisions/0057-ecriture-cles-vault-nouvelle-stack.md)).
- Après écriture, le script relit la clé et compare **sans afficher sa valeur** ; le token est
  révoqué par le `trap`.

## Trace et erreurs

- Tracer sur l'issue `<clé>: écrite` ou `<clé>: échec` — jamais la valeur lue dans Vault ; seuls les
  numéros actuel et visé de l'analyse d'impact peuvent être cités. L'empreinte peut être
  citée : elle ne contient aucun secret.
- Identité de **lecture** : la policy accorde `update` sur `env_variables/data/<service>`.
- **403 en écriture** : capability `update` absente sur le chemin — signaler au propriétaire du
  workspace, ne jamais contourner. Autres erreurs : [`diagnostic.md`](diagnostic.md).
