# Agents communs

Définitions des agents mobilisés par plusieurs workflows (`core`, `homelab`, `matching-cv-ao`). Chaque définition est agnostique : elle ne cite aucun workflow, stage, protocole ni scope. Le coordinateur de chaque workflow décide, résout les paramètres puis confie la tâche.

Un agent est commun quand au moins deux workflows le mobilisent. Une seule définition par agent : jamais de copie dans un workflow.

| Rôle générique | Fichier | Objet |
| --- | --- | --- |
| Agent de notifications | [notification-agent.md](notification-agent.md) | Notifications de fin de tâches et de sollicitation humaine. |
| Experte d'archivage | [archiving-agent.md](archiving-agent.md) | Import / export de documents, archives lors des exports multiples, mise à disposition par Git (commit + PR/MR, commit seul ou push seul), sans jamais fusionner, sur tâche cadrée par le coordinateur. |

Les fiches respectent les conventions de `scripts/validate_agents.py` (front-matter, `disallowedTools: Task`, `tier`).
