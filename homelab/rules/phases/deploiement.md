# Règles — couche `phase` : Déploiement

Règles propres à la phase **Déploiement** (Phase 5 : dépôt des fichiers, écriture Vault, mise à disposition par Git — PR/MR par défaut —, lancement Kestra, contrôle post-déploiement en lecture seule, appels MCP dont [`n8n-application`](../../common/stages/deploiement/n8n-application.md) et [`home-assistant-application`](../../common/stages/deploiement/home-assistant-application.md), clôture). Chargées **à la demande** quand la phase Déploiement est déclenchée.

Précédence : sous `global` et `stack`, au-dessus de `scope`.

## Valeurs provisoires Vault et déploiement

- **RULE-PH-003** — Une valeur Vault provisoire (`to_change`) ou réservée (`-`, vide) bloque le déploiement ; le contrôle n'affiche que les **noms** des clés en cause, jamais les valeurs, et le lancement exige un accord humain unique, postérieur au contrôle et distinct de l'intention de déployer. Chaque action humaine requise est aussi confirmée avant cet accord, sinon le déploiement reste bloqué. Contrat porté par `kestra-deployment` (Steps 2 à 6) et `homelab-vault-access`.
  - _portée_ : phase Déploiement · _origine_ : HOM-338 (arbitrage humain D-01/D-02, 2026-12-06) · _ajoutée le_ : 2026-12-09 · _déplacée le_ : 2026-12-13 · _modifiée le_ : 2026-12-28
