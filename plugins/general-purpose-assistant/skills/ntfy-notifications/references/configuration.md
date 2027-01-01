# Configuration des identifiants

Agent avec identité Vault : les variables sont les clés de son secret d'agent (skill `agent-secrets`), créé par l'humain.

Sinon, elles sont définies dans l'environnement secret de l'agent par le **propriétaire du workspace** (les agents ne peuvent pas le modifier).

| Variable | Rôle |
| --- | --- |
| `NTFY_URL` | Adresse du serveur ntfy |
| `NTFY_CHANNEL` | Topic de la notification |
| `NTFY_USER` | Utilisateur (authentification HTTP Basic) |
| `NTFY_PASSWORD` | Mot de passe |

Exemple de configuration (mot de passe lu sur l'entrée standard, jamais en argument) :

```bash
multica agent env set <agent-id> --custom-env-stdin
```

```json
{"NTFY_USER": "multica", "NTFY_PASSWORD": "<mot-de-passe>"}
```
