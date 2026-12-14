# Domaine DNS du homelab

Fichier de référence de la skill `configuration-applications`. **Source unique** du domaine DNS du homelab, fourni par `HOMELAB_DOMAIN`, utilisé pour proposer le FQDN par défaut d'une stack (`${fqdn}`).

## Source

| Clé | Source |
|---|---|
| `homelab_domain` | variable d'environnement `HOMELAB_DOMAIN`, fournie par le runtime. Jamais écrite dans le dépôt. |

Ne pas confondre avec la variable Terraform `domain` (segment fonctionnel de la stack — voir [`domaines-stack.md`](domaines-stack.md)).

## Règles

- FQDN par défaut : `<stack_name>.<homelab_domain>` (ex. `grafana.example.test`).
- Le FQDN est écrit **en clair** dans le Terraform, jamais via `${SNI}`.
- Dans cette skill, toute autre mention du domaine renvoie à ce fichier plutôt que de redéfinir la valeur.
