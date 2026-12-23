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

## Workflow

- Step 1: Titre et message courts, sans secret
- Step 2: Variables `NTFY_URL`, `NTFY_CHANNEL`, `NTFY_USER`, `NTFY_PASSWORD` définies
- Step 3: Envoi : `python3 scripts/send.py "<titre>" "<message>" [priorité] [lien] [tags]`
- Step 4: Valider la sortie : `OK <code>` et code de sortie 0, ou `ERREUR <cause>` traitée

## Critères de complétion

- [ ] `scripts/send.py` affiche `OK <code>` sur la sortie standard.
- [ ] Le code de sortie de `scripts/send.py` est 0.
- [ ] En cas de `ERREUR <cause>` (code non nul), la cause est corrigée (variable nommée dans l'erreur définie) puis le script relancé jusqu'à `OK <code>`.
- [ ] Ni le titre, ni le message, ni la sortie ne contiennent de secret.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Règles

- Message utile à un humain. Jamais de secret, ni dans le message ni dans la sortie.
- Le script lit `NTFY_URL`, `NTFY_CHANNEL`, `NTFY_USER`, `NTFY_PASSWORD` dans l'environnement ; les variables absentes sont nommées dans l'erreur, jamais leur valeur.
- Configuration des identifiants (propriétaire du workspace) : [`references/configuration.md`](references/configuration.md).
