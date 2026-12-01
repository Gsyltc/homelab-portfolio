---
slug: database-preselection-shadow
phase: initialisation
execution: CONDITIONAL
condition: "Canal ombre advisory : s'exécute en parallèle de database-preselection quand la documentation officielle est disponible. Jamais sur le chemin actif, aucun gate, aucun livrable."
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [database_type_preselectionne_shadow]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}]
requires_stage: [deployment-target-preselection]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Même extrait de la section base de données / stockage de la documentation officielle que le canal A"
outputs: "Artefact advisory livrable:false — type ombre, motif, preuve et comparaison au canal A ; commentaire d'issue uniquement"
---

# Pré-sélection ombre Laya du type de base de données

## Objectif

Mesurer, en parallèle du canal A, ce que donnerait une pré-sélection Laya sur la même documentation — sans jamais influencer la décision active.

## Steps

### Step 1 — Même entrée que le canal A

Reprendre l'extrait de la section base de données / stockage déjà lu par `database-preselection` (artefact `lien_documentation_officielle`). Aucune nouvelle recherche documentaire, aucun appel réseau externe pour les poids du modèle.

### Step 2 — Exécution du canal ombre

Depuis `$CORE_HOME`, exécuter le script advisory avec son contrat (script : [`homelab/scripts/decisions/database-preselection/`](../../../../homelab/scripts/decisions/database-preselection/), contrat : [`homelab/experiments/laya-shadow/decisions/database-preselection/`](../../../experiments/laya-shadow/decisions/database-preselection/README.md)) :

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/database-preselection/preselection_database.py" \
  --doc <extrait-stockage.txt> \
  --contract "$CORE_HOME/homelab/experiments/laya-shadow/decisions/database-preselection/database-preselection.questions.json" \
  --out <fichier-temporaire-advisory.json>
```

`laya-serve` écoute en loopback (`LAYA_BASE_URL`, défaut `http://127.0.0.1:8000`). Si le serveur exige une clé, elle vient de `LAYA_API_KEY_FILE` ou `LAYA_API_KEY` : jamais de valeur dans la commande, le commentaire ou l'artefact. Service indisponible, réponse invalide, contrat dérivé ou abstention sur la question décisive : l'artefact porte `humain` / `review` (ou `erreur`) et le stage se termine sans rien changer. Pas de défaut implicite : un doute ne se traduit jamais par `none`.

### Step 3 — Comparaison et consignation advisory

Comparer la décision ombre à `database_service_preselectionne` du canal A avec `compare.py` du même répertoire, puis poster **un commentaire séparé** sur l'issue, préfixé `[CANAL OMBRE D6 — ADVISORY]`, contenant : les deux types de base, le motif ombre, le verdict Keep / Modify / Redo et la section de doc utilisée. Le commentaire rappelle que la règle mesurée est celle du stage actif (aucune déviation) et qu'aucun choix n'est proposé à l'humain.

Interdit : écrire dans `database_service_preselectionne`, dans la section `database` de `preselection.json`, dans `.a-valider/` ; déclencher un sensor, un gate ou un message A2A ; modifier une fiche active. L'artefact ombre porte `livrable: false` et n'est consommé par aucun stage actif.

## Sensors

Outputs: `database_type_preselectionne_shadow` consigné uniquement en commentaire d'issue séparé et préfixé ; aucun fichier de livrable, aucun sensor, aucun gate. Imports: none. Upstream targets: `detection_stack_existante_vs_nouvelle`, `lien_documentation_officielle` — lus sans écriture.

## Learn

Candidats-règles (divergences ombre ↔ canal A) tracés comme les autres et remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)). Aucune règle apprise ne modifie ce stage en cours de route. La règle de `database-preselection` reste la règle active : toute promotion passe par un ADR dédié et un gate humain.
