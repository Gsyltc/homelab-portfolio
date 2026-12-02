---
slug: auth-preselection-shadow
phase: initialisation
execution: CONDITIONAL
condition: "Canal ombre advisory : s'exécute en parallèle de auth-preselection quand la documentation officielle est disponible. Jamais sur le chemin actif, aucun gate, aucun livrable."
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [auth_type_preselectionne_shadow]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}]
requires_stage: [deployment-target-preselection]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Même extrait de la section authentification de la documentation officielle que le canal A"
outputs: "Artefact advisory livrable:false — type ombre, motif, preuve et comparaison au canal A ; commentaire d'issue uniquement"
---

# Pré-sélection ombre Laya du type d'authentification

## Objectif

Mesurer, en parallèle du canal A, ce que donnerait une pré-sélection Laya sur la même documentation — sans jamais influencer la décision active.

## Steps

### Step 1 — Même entrée que le canal A

Reprendre l'extrait de la section authentification déjà lu par `auth-preselection` (artefact `lien_documentation_officielle`). Aucune nouvelle recherche documentaire, aucun appel réseau externe pour les poids du modèle.

### Step 2 — Exécution du canal ombre

Depuis `$CORE_HOME`, exécuter le script advisory avec son contrat (script : [`homelab/scripts/decisions/auth-preselection/`](../../../../homelab/scripts/decisions/auth-preselection/), contrat : [`homelab/experiments/laya-shadow/decisions/auth-preselection/`](../../../experiments/laya-shadow/decisions/auth-preselection/README.md)) :

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/auth-preselection/preselection_auth.py" \
  --doc <extrait-authentification.txt> \
  --contract "$CORE_HOME/homelab/experiments/laya-shadow/decisions/auth-preselection/auth-preselection.questions.json" \
  --out <fichier-temporaire-advisory.json>
```

`laya-serve` écoute en loopback (`LAYA_BASE_URL`, défaut `http://127.0.0.1:8000`). Si le serveur exige une clé, elle vient de `LAYA_API_KEY_FILE` ou `LAYA_API_KEY` : jamais de valeur dans la commande, le commentaire ou l'artefact. Service indisponible, réponse invalide ou abstention sur la question décisive : l'artefact porte `humain` / `review` (ou `erreur`) et le stage se termine sans rien changer.

### Step 3 — Comparaison et consignation advisory

Comparer la décision ombre à `auth_type_preselectionne` du canal A avec `compare.py`, puis poster **un commentaire séparé** sur l'issue, préfixé `[CANAL OMBRE — ADVISORY]`, contenant : les deux types d'auth, le motif ombre, le verdict Keep / Modify / Redo et la section de doc utilisée. Le commentaire rappelle que la règle expérimentale diffère de RULE-GL-011 (SAML/LDAP et défaut `forwardauth`) et qu'aucun choix n'est proposé à l'humain.

Interdit : écrire dans `auth_type_preselectionne`, dans la section `auth` de `preselection.json`, dans `.a-valider/` ; déclencher un sensor, un gate ou un message A2A ; modifier une fiche active. L'artefact ombre porte `livrable: false` et n'est consommé par aucun stage actif.

## Sensors

Outputs: `auth_type_preselectionne_shadow` consigné uniquement en commentaire d'issue séparé et préfixé ; aucun fichier de livrable, aucun sensor, aucun gate. Imports: none. Upstream targets: `detection_stack_existante_vs_nouvelle`, `lien_documentation_officielle` — lus sans écriture.

## Learn

Candidats-règles (divergences ombre ↔ canal A) tracés comme les autres et remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)). Aucune règle apprise ne modifie ce stage en cours de route. RULE-GL-011 et l'ADR-0024 restent la règle active : toute promotion de la règle v5 — notamment SAML/LDAP et le défaut `forwardauth` — exige un ADR dédié, la ré-implémentation aval et un gate humain.
