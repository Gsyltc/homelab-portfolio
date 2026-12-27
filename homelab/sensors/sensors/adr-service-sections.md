---
id: adr-service-sections
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire adr-service-sections"
default_severity: advisory
description: "Vérifie la forme d'une ADR de service du répertoire d'architecture : front matter, statut, sections, numéro unique par dossier de service, liens de remplacement réciproques."
category: governance
fire_on: gate
matches: "**/architecture/decisions/**/*.md"
origine: HOM-545
---

# Sensor `adr-service-sections` — forme des ADR de service

Check déterministe exécuté au gate ([`gates.md`](../gates.md)) et à l'écriture d'une ADR de service par le stage [`service-adr`](../../common/stages/ideation/service-adr.md). **Advisory.** Contrôle la forme, jamais la pertinence de la décision.

## Périmètre

- ADR de `${WORK_DIRECTORY}/architecture/decisions/<domaine>/<service>/NNNN-slug.md`.
- Balayage de gate : seules les ADR qui portent un front matter (modèle standard) sont contrôlées ; les ADR antérieures au modèle sont ignorées.
- Fichier désigné (`--path`, hook) : toujours contrôlé.

## Contrat de vérification (`checks`)

| Contrôle | Règle |
| --- | --- |
| Front matter | En tête de fichier, clés `auteurs`, `parties_prenantes`, `accepte_par`, `accepte_le`, `supersedes`, `superseded_by` |
| `Status` | Une seule valeur : `Proposed`, `Accepted`, `Rejected`, `Superseded`, `Deprecated` |
| Sections | `Status`, `Date de création` (YYYY-MM-DD), `Contexte`, `Critères de décision`, `Décision`, `Conséquences`, `Alternatives étudiées`, `Notes d'implémentation`, `Références`, toutes non vides |
| Numéro | Nom `NNNN-slug.md` ; aucun autre fichier du dossier du service ne porte le même `NNNN` |
| Emplacement | Fichier sous `architecture/decisions/<domaine>/<service>/` ; `<domaine>` et `<service>` en `[a-z0-9-]+` |
| Secret | Aucun identifiant reconnu (affectation de mot de passe, jeton ou clé, URL avec identifiants, jeton de forme connue, clé privée, identifiant AWS) : emplacement et type signalés, jamais la valeur |
| Remplacement | Chaque cible de `supersedes` cite cette ADR dans son `superseded_by`, et inversement ; cible au modèle seulement ; `superseded_by` renseigné ⇒ `Status` `Superseded` ; cible hors de `architecture/decisions/` : écart, jamais lue |

## Sortie (piste d'audit)

```
Sensor adr-service-sections — <fichier>   (source : homelab/sensors/sensors/adr-service-sections.md @ <commit>)
- verdict : ✅ ADR de service conforme | ⚠️ <règle non respectée> | ⛔ indisponible : <motif>
```

## Garde-fou

Le sensor ne remplace ni les revues de l'ADR, ni la validation humaine du gate (SG-3). Parsing statique uniquement (SG-4).
