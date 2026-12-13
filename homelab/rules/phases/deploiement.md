# Règles — couche `phase` : Déploiement

Règles propres à la phase **Déploiement** (Phase 5 : dépôt des fichiers, écriture Vault, lancement Kestra, appels MCP, clôture). Chargées **à la demande** quand la phase Déploiement est déclenchée.

Précédence : sous `global` et `stack`, au-dessus de `scope`.

## Valeurs provisoires Vault et déploiement

- **RULE-PH-003** — Une valeur Vault provisoire (`to_change`) ou réservée (`-`, vide) bloque le déploiement ; le contrôle n'affiche que les **noms** des clés en cause, jamais les valeurs, et le lancement exige une approbation humaine distincte. Contrat porté par `kestra-deployment` (Step 2) et `homelab-vault-access` ; décisions [ADR-0057](../../../decisions/0057-ecriture-cles-vault-nouvelle-stack.md), [ADR-0058](../../../decisions/0058-blocage-deploiement-valeurs-provisoires.md), [ADR-0059](../../../decisions/0059-controle-valeurs-vault-sans-emission.md).
  - _portée_ : phase Déploiement · _origine_ : HOM-338 (arbitrage humain D-01/D-02, acceptation des ADR-0057/0058/0059, 2026-12-06) · _ajoutée le_ : 2026-12-09 · _déplacée le_ : 2026-12-13 ([ADR-0091](../../../decisions/0091-phase-deploiement-distincte-de-la-validation.md))
