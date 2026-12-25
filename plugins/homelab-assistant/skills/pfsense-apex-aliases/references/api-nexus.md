# Référence API — Netgate Nexus (DNS Resolver / Unbound)

Contrôleur officiel Netgate Nexus de pfSense+ (`Netgate/pfsense-api`,
`pfapi_openapi.yml`, `api_version: "1.0"`). Ne pas confondre avec le paquet
communautaire `pfSense-pkg-RESTAPI` v2 (clé `X-API-Key` statique).

## Variables d'environnement

| Variable | Rôle | Défaut |
| --- | --- | --- |
| `PFSENSE_NEXUS_URL` | URL de base du contrôleur, ex. `https://<firewall>:8443` | requise |
| `PFSENSE_JWT` | base64(`utilisateur:motdepasse`) **ou** JWT Bearer existant | requise |
| `PFSENSE_DEVICE_ID` | identifiant `device` dans `/api/device/pfsense/<id>/api` | `localhost` |
| `PFSENSE_APEX_DOMAIN` | domaine attendu de l'entrée apex | auto (`host == ""`) |
| `PFSENSE_TLS_CA` | chemin vers le bundle CA du firewall (certificat auto-signé) | vérification TLS stricte |
| `PFSENSE_TLS_INSECURE` | `1` désactive la vérification TLS (à éviter) | non |
| `PFSENSE_LOCK_FILE` | verrou `flock` sérialisant les écritures | `${TMPDIR:-/tmp}/pfsense-apex-aliases.lock` |
| `PFSENSE_BACKUP_DIR` | répertoire privé des sauvegardes | `~/.local/share/pfsense-apex-aliases/backups` |
| `PFSENSE_DNS_SERVER` | serveur DNS du sensor `apex-alias-dns` | hôte de `PFSENSE_NEXUS_URL` |

Aucune URL, aucun identifiant, aucun jeton ni domaine du homelab n'est écrit
dans le dépôt (dépôt public). `PFSENSE_JWT` n'est jamais affiché, décodé dans
les logs ni écrit dans les sauvegardes.

## Endpoints

| Méthode | Chemin | Rôle |
| --- | --- | --- |
| `POST` | `/api/login` | `{"username": b64(user), "password": b64(password)}` → `{"token": "<JWT>"}` (+ cookie de refresh 24 h) |
| `POST` | `/api/login/refresh` | `{"username": b64(user)}` avec le cookie de refresh → nouveau JWT |
| `GET` | `/api/mim/devices` | liste des appareils (`device_id`, `state`) |
| `GET` | `/api/controller` | métadonnées du contrôleur (`api_version`) |
| `GET` | `/api/device/pfsense/<id>/api/services/dnsresolver` | `{"config": {...}}` complet |
| `POST` | `/api/device/pfsense/<id>/api/services/dnsresolver` | `{"config": {...}}` **remplace toute la config** du résolveur |
| `GET` | `/api/device/pfsense/<id>/api/system/config/dirty` | `{"dirty_subsystems": {...}}` |
| `POST` | `/api/device/pfsense/<id>/api/system/config/dirty` | `{"apply": true}` → recharge Unbound |

Droits requis : compte membre du groupe `admins` ou des groupes Nexus
`mim_modify_services` / `mim_services`.

## Forme de `config` et ciblage de l'apex

```json
{
  "enable": true,
  "hosts": [
    {
      "host": "",
      "domain": "<HOMELAB_DOMAIN>",
      "ip": "<IP_DATACENTER>",
      "descr": "Datacenter",
      "aliases": [
        {"host": "service", "domain": "<HOMELAB_DOMAIN>", "description": "Service"}
      ]
    }
  ],
  "domainoverrides": []
}
```

- L'entrée apex est l'unique élément de `config.hosts` avec `host == ""`.
- Les sous-domaines sont des objets de `apex.aliases` (`host`, `domain`,
  `description`) ; ils héritent de l'IP de l'apex. Ce ne sont **pas** des entrées
  autonomes de `config.hosts` ni des CNAME.
- Ne jamais supprimer l'entrée apex : cela supprimerait tous ses aliases.
- Les écritures sont globales sur `config` : toujours repartir d'un `GET` frais,
  sous verrou, et conserver la réponse comme sauvegarde de rollback.
- Certains aliases peuvent porter un `domain` différent de celui de l'apex
  (ex. `<sous>.<sous-domaine>.<HOMELAB_DOMAIN>`) : le script accepte
  `--domain` pour cibler la paire `(host, domain)` exacte.

## Séquence exécutée

1. `POST /api/login` → JWT (ou réutilisation directe si `PFSENSE_JWT` est déjà un JWT).
2. Verrou `flock` : `GET services/dnsresolver` → repérage de l'apex.
3. Calcul en mémoire du `config` cible (ajout ou retrait d'un seul alias).
4. **Sauvegarde préalable** : écriture du `config` initial en JSON `0600` hors
   dépôt + sensor bloquant `apex-config-backup` (schéma + empreinte `config_sha256`).
5. `POST services/dnsresolver {"config": <cible>}` puis
   `POST system/config/dirty {"apply": true}`.
6. Sensors : `apex-alias-state` (bloquant), `apex-alias-dns` (advisory, ou
   bloquant avec `--dns-strict`).
7. Sur échec d'écriture, d'`apply` ou d'un sensor bloquant : restauration du
   `config` sauvegardé (`POST` + `apply`) puis contrôle `apex-alias-state` de
   la restauration.

## Sauvegarde

Fichier JSON `0600`, hors dépôt, sans secret :

```json
{
  "schema": "pfsense-apex-aliases/1",
  "created_at_utc": "2026-12-25T15:00:00Z",
  "nexus_host": "<hôte:port>",
  "device_id": "localhost",
  "apex_domain": "<HOMELAB_DOMAIN>",
  "config_sha256": "<sha256 canonique de config>",
  "config": { "...": "config complet du GET" }
}
```

Restaurer manuellement :
`python3 scripts/pfsense_apex_aliases.py rollback --backup-file <chemin>`.

## Gardes-fous

- Sérialisation obligatoire : deux `GET` → `POST` concurrents s'écraseraient.
- `--dry-run` ne fait aucun `POST` et n'écrit pas de sauvegarde.
- Idempotence : ajout d'un alias existant ou suppression d'un alias absent ne
  déclenche aucune écriture.
- Le certificat HTTPS du firewall étant souvent auto-signé, renseigner
  `PFSENSE_TLS_CA` ; `PFSENSE_TLS_INSECURE=1` reste une option de dépannage.
