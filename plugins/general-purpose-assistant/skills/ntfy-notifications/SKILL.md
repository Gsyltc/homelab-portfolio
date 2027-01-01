---
name: ntfy-notifications
description: "Envoie une notification push via ntfy par un script. Utiliser pour notifier l'humain de tout évènement à partager : notification, ntfy, alerte, push, prévenir l'humain."
metadata:
  user-invocable: "false"
allowed-tools: Bash(python3 *) Bash(bash *vault-run.sh *)
---

# Notifications ntfy

1. Écrire `notification.json` avec l'outil d'écriture de fichiers, jamais par le shell :

```json
{"titre": "…", "message": "…", "priorite": "default", "lien": "", "tags": ""}
```

2. Envoyer. Avec une identité d'agent (les cinq variables de la skill `agent-secrets`) :

```bash
bash <agent-secrets>/scripts/vault-run.sh --workflow <workflow> -- python3 <ntfy-notifications>/scripts/send.py --fichier notification.json
```

Sans identité :

```bash
python3 <ntfy-notifications>/scripts/send.py --fichier notification.json
```

- `<agent-secrets>`, `<ntfy-notifications>` : répertoire du `SKILL.md` de chaque skill.
- `<workflow>` : celui de la définition de l'agent, `common` pour un agent partagé.
- Le titre et le message ne figurent jamais sur la ligne de commande.
- `notification.json` : dans le répertoire de la tâche, hors de tout dépôt, supprimé après l'envoi.
- `priorite` : `min`, `low`, `default`, `high`, `urgent`. `lien` : URL ouverte au clic. `tags` : liste séparée par des virgules.
- Sortie : `OK <code>` ou `ERREUR <cause>`, code non nul en cas d'erreur.

## Workflow

- Step 1: Titre et message courts, sans secret, écrits dans `notification.json`
- Step 2: Identité présente : variables `NTFY_*` fournies par `agent-secrets` ; sinon déjà présentes dans l'environnement ; identité partielle : arrêt (`agent-secrets`, Step 0)
- Step 3: Envoi par la commande du cas applicable
- Step 4: Valider la sortie : `OK <code>` et code de sortie 0, ou `ERREUR <cause>` traitée

## Critères de complétion

- [ ] `scripts/send.py` affiche `OK <code>` sur la sortie standard.
- [ ] Le code de sortie de `scripts/send.py` est 0.
- [ ] En cas de `ERREUR <cause>` (code non nul), la cause est corrigée (variable nommée dans l'erreur définie) puis le script relancé jusqu'à `OK <code>`.
- [ ] Ni le titre, ni le message, ni la sortie ne contiennent de secret.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Règles

- Message utile à un humain. Jamais de secret, ni dans le message ni dans la sortie.
- Le script lit `NTFY_URL`, `NTFY_CHANNEL`, `NTFY_USER`, `NTFY_PASSWORD` dans l'environnement de sa commande (secrets d'agent : skill `agent-secrets`) ; les variables absentes sont nommées dans l'erreur, jamais leur valeur.
- Configuration des identifiants (propriétaire du workspace) : [`references/configuration.md`](references/configuration.md).
