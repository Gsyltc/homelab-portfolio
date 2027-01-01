# Agents — équipe DevOps Homelab

Définitions conformes (front-matter YAML + corps Markdown) des agents de l'équipe DevOps Homelab, coordonnée par le **Tech Lead Homelab**. Le workflow de référence est [`../common/conductor.md`](../common/conductor.md) (source unique — instructions du coordinateur ; le QUOI de chaque étape vit dans [`../common/stages/`](../common/stages/) et les mécanismes transverses dans [`../common/protocols/`](../common/protocols/)).

## Rôles génériques → fichiers

| Rôle générique (workflow) | Fichier | Objet |
| --- | --- | --- |
| Tech Lead Homelab | [tech-lead-homelab-agent.md](tech-lead-homelab-agent.md) | Coordinateur + contrôleur qualité central ; délègue aux spécialistes, applique le verrou par stack, demande la validation humaine, crée les agents authentifiés (fournisseur d'identité et coffre de secrets, skill `agent-onboarding`). |
| Spécialiste Docker | [docker-specialist-agent.md](docker-specialist-agent.md) | Crée/modifie les docker-compose optimisés Swarm. Produit le livrable. |
| Analyste QA | [analyste-qa-agent.md](analyste-qa-agent.md) | Vérifie les livrables produits par les spécialistes — docker-compose (YAML, Swarm, hardening technique, Traefik) et configuration Terraform `.tfvars` (structure HCL, variables, absence de `${SNI}`/secret) — et renvoie les défauts à leur créateur (Spécialiste Docker ou Spécialiste Terraform ; contrôle, sans correction). Intervient après création. Relit aussi l'ADR d'un service ou d'une stack (ajout, modification, suppression ou remplacement) (revue de cohérence, sans la modifier). |
| Architecte de sécurité Homelab | [security-architect-homelab-agent.md](security-architect-homelab-agent.md) | **Jugement sécurité** : hardening et sécurité de base des stacks (secrets, exposition, permissions, durcissement, Traefik). Contrôleur sécurité de la couche `global` de la mémoire de règles. Relit aussi l'ADR d'un service ou d'une stack (ajout, modification, suppression ou remplacement) (revue de sécurité adversariale). Périmètre limité à la sécurité de base d'un homelab (pas de conformité réglementaire). |
| Spécialiste Terraform | [terraform-specialist-agent.md](terraform-specialist-agent.md) | Écrit/modifie les `.tf`/`.tfvars`. **N'exécute jamais** init/apply/destroy ; pas de `${SNI}`. |
| Spécialiste Déploiement Kestra | [kestra-deployment-specialist-agent.md](kestra-deployment-specialist-agent.md) | Orchestre les déploiements de services Proxmox ET stacks Docker Swarm via le flux Kestra. Double validation avant lancement (Tech Lead + humain). Aucun lancement autonome. |
| Expert n8n | [n8n-expert-agent.md](n8n-expert-agent.md) | Crée/modifie/diagnostique les flux n8n via MCP. Flux standard, intervient dès `n8n-documentation` ; retour de mise à jour de version vers n8n. |
| Expert Home Assistant | [home-assistant-expert-agent.md](home-assistant-expert-agent.md) | Documente, propose, applique sur autorisation et analyse Home Assistant via MCP officiel. Flux standard, intervient dès `home-assistant-documentation`. |

## Agent partagé (non dupliqué ici)

- **Agent de notifications** — utilitaire de workspace partagé entre les deux workflows. Sa définition conforme unique vit dans [`common/agents/notification-agent.md`](../../common/agents/notification-agent.md) (source unique de vérité) ; le Tech Lead Homelab le mentionne après résolution de son identifiant. Pas de duplication sous `homelab/agents/` pour éviter deux sources divergentes.
- **Experte d'archivage** — agent commun, définition unique dans [`common/agents/archiving-agent.md`](../../common/agents/archiving-agent.md). Le Tech Lead Homelab lui délègue, après résolution de son identifiant, la mise à disposition des fichiers déposés ([`remote-push`](../common/stages/deploiement/remote-push.md)) : par défaut commit + push + PR/MR, ou commit seul si cette alternative a été retenue (`Rejeter` ne livre rien). Elle exécute une tâche aux paramètres résolus, ne décide ni du niveau de livraison ni de la branche et ne fusionne jamais sans autorisation explicite.

## Résolution des identifiants d'agents

Les délégations se font par mention active vers l'agent du rôle. Aucun identifiant n'est figé : il est résolu à chaque délégation dans l'annuaire du workspace (procédure : [`../common/protocols/plateforme.md`](../common/protocols/plateforme.md) § « Annuaire des agents »).

## Garde-fous absolus (rappel)

Garde-fous n8n et Home Assistant · Terraform ne déploie jamais · un seul traitement par artefact (verrou `active_step`) · aucun secret exposé · jamais `${SNI}` en Terraform · validation humaine avant toute action à impact (dépôt de fichiers, Kestra, n8n, Home Assistant).
