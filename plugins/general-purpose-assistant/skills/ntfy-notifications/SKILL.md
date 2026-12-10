---
name: ntfy-notifications
description: "Envoie une notification push via ntfy en un seul appel de script. Utiliser pour notifier l'humain de tout évènement à partager : notification, ntfy, alerte, push, prévenir l'humain."
metadata:
  user-invocable: "false"
allowed-tools: Bash(python3 *)
---

# Notifications ntfy

Un seul appel, aucune commande à composer :

```bash
python3 scripts/send.py "<titre>" "<message>" [priorité] [lien] [tags]
```

- `priorité` : `min`, `low`, `default` (défaut), `high`, `urgent`.
- `lien` : URL ouverte au clic. `tags` : liste séparée par des virgules.
- Sortie : `OK <code>` (envoi réussi) ou `ERREUR <cause>`. Code de sortie non nul en cas d'erreur.

## Règles

- Message court et utile à un humain. Jamais de secret, ni dans le message ni dans la sortie.
- Le script lit `NTFY_URL`, `NTFY_CHANNEL`, `NTFY_USER`, `NTFY_PASSWORD` dans l'environnement ; les variables absentes sont nommées dans l'erreur, jamais leur valeur.
- Configuration des identifiants (propriétaire du workspace) : [`references/configuration.md`](references/configuration.md).
