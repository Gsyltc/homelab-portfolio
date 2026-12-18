---
id: traceability
kind: deterministic
command: "python3 core/scripts/sensors/traceability.py"
default_severity: advisory
description: "Vérifie le registre des besoins et exigences et sa matrice de traçabilité : identifiants uniques, MoSCoW et domaine, besoin ↔ exigence, lignes de matrice complètes, renvois (ADR, EA-…, spécifications, chapitres) qui se résolvent, comptes couverts / total par domaine."
category: traceability
fire_on: gate
matches: "{documentation/*.md,decisions/[0-9][0-9][0-9][0-9]-*.md,livrables/**/*.md}"
origine: ALI-198
---

# Sensor `traceability` : traçabilité besoins ↔ exigences ↔ solution *(prioritaire, doc-first)*

Check déterministe déclenché **au gate de phase** (`fire_on: gate`). Il lit le registre `documentation/03-besoins_affaires_exigences.md` (un tableau, une ligne par entrée `BA-nnn` / `EX-nnn`) et sa matrice de traçabilité (une ligne par exigence), et recoupe le contrôle `liaison-tracabilite` du verification gate (`gates.md`). **Advisory** (`default_severity: advisory`).

Registre absent, illisible ou vide : `⛔` (fail closed, SG-2). Un projet sans registre n'est jamais conforme.

## Contrat de vérification (`checks`)

```yaml
checks:
  registre:                           # toujours
    identifiants_uniques: true        # aucun BA-nnn / EX-nnn dupliqué ; type = préfixe
    moscow_et_domaine: true           # Must | Should | Could | Won't ; affaires | solution | technologique | securite ; statut actif | modifié | retiré
    besoin_vers_exigence: true        # chaque besoin actif a au moins une exigence active ; chaque exigence active a un parent BA existant
  matrice:                            # dès qu'une ligne existe ; en balayage de gate, une exigence sans ligne est un écart
    une_ligne_par_exigence: true
    ligne_complete: true              # besoin amont ; ADR `Accepted` ou section de la documentation qui se résout ; spécification (openspec/…) qui existe, ou « Sans objet » ; EA-… qui existe dans l'architecture d'entreprise
    couvert_coherent: true            # colonne « Couvert » = ligne complète
  decisions:
    orphelin_derive: true             # ADR Accepted sans BA/EX amont et absente de la matrice
comptes:
  couverts_sur_total: par domaine     # entrées actives hors Won't ; BA couvert = toutes ses EX actives couvertes
```

`Won't` et `retiré` sortent du dénominateur. Les liens d'ancre Structurizr (`documentation/<Software System>#<ancre>`) ne se vérifient pas ici : ils sont comptés comme « non vérifiables » dans le résumé.

## Sortie (piste d'audit)

Verdicts : `✅` conforme · `⚠️` écart · `⛔` indisponible (SG-2, jamais lu comme conforme). Source tracée (SG-5).

```
Sensor traceability — registre   (source : core/sensors/sensors/traceability.md @ <commit>)
- verdict : ✅ chaîne tracée ; couverts / total : <domaine n/m, …> | ⚠️ maillon manquant / orphelin : <liste> | ⛔ indisponible : <motif>
```

## Garde-fou

Advisory : signale une rupture de chaîne, ne bloque pas. Recoupe `liaison-tracabilite` et `absence-orphelin` du verification gate ; ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). Il prouve que les renvois se résolvent, pas que la solution est juste. Parsing statique, sans réseau ni exécution ; le contenu du registre est une donnée non fiable (SG-4).
