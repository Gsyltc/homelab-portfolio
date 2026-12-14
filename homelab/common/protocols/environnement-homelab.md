# Environnement Homelab : valeurs de référence

**Source unique** des valeurs d'environnement du workflow `homelab` : domaine (par référence à `HOMELAB_DOMAIN`), stockage, réseaux Traefik. Les stages, les sensors et leurs scripts renvoient ici et ne redéfinissent aucune de ces valeurs.

## Domaine DNS

| Clé | Source |
| --- | --- |
| `homelab_domain` | variable d'environnement `HOMELAB_DOMAIN`, fournie par le runtime. Jamais écrite dans le dépôt. |

- Variable absente ou vide : domaine inconnu, jamais déduit. Les sensors renvoient `⛔`.
- FQDN par défaut : `<stack_name>.<homelab_domain>`.
- Écrit **en clair** dans le Terraform, jamais `${SNI}`.
- À ne pas confondre avec la variable Terraform `domain` (segment fonctionnel de la stack).

## Stockage NFS

| Clé | Valeur |
| --- | --- |
| `nfs_server` | `truenas` |
| `nfs_path` | `/mnt/datas/${ENVIRONMENT}/<type>/<stack_name>` |

- `<type>` : `services` (configuration du service) ou `databases` (données).
- Ne jamais demander le serveur ni le chemin à l'humain.

## Réseaux Traefik

| Réseau | Usage | Défaut |
| --- | --- | --- |
| `traefik_frontend` | Applications communes | oui |
| `traefik_auth` | Applications de sécurité et d'authentification | non |
| `traefik_admin` | Applications d'administration (réseau, système, technologies) | non |
| `traefik_telemetry` | Communications de télémétrie | non |
| `internal_monitoring` | Monitoring, alerting, tracing. Sans connexion internet : communication entre stacks seulement | non |

- Les quatre réseaux `traefik_*` ont une connexion internet.
- Choix : le réseau correspondant à la nature de l'application, sinon le réseau par défaut.
