# Protocole — revue

Deux natures de revue, adaptées au domaine matching AO ↔ CV.

## 1. Revue de cohérence

Portée : cohérence **exigences AO ↔ profils extraits**, absence de conflits entre critères, complétude / structure / format des livrables YAML.

- **Reviewer de cohérence** (si la fonction existe dans le workspace), sollicité par le coordinateur à réception d'un livrable.
- Vérifie : correspondance exigences ↔ profils, absence de critère non tracé, absence de profil orphelin, respect des conventions (YAML joint pour l'A2A + commentaire minimal ; Markdown focalisé sur la décision aux gates humaines — voir [governance-security](governance-security.md) § Communication).
- Verdict : demande de correction à l'agent responsable (via le coordinateur), ou passage à la validation humaine.
- `review_class: advisory` — **ne remplace jamais** la validation humaine.

## 2. Pas de revue de sécurité

Le workflow ne produit ni architecture ni infrastructure. La revue de sécurité **n'est pas applicable** par défaut. Exception : domaine sensible (santé, finance, données personnelles) → revue sollicitée sur décision de l'humain.

## Articulation avec la gate humaine

```mermaid
flowchart LR
    L[Livrable] --> RC[Revue cohérence - optionnelle]
    RC --> VH[Validation humaine granulaire]
    VH -.->|Correction demandée| L
```

La revue **prépare** la gate humaine ; elle ne la remplace pas. La **validation humaine granulaire** reste l'unique gate décisionnel contraignant.

## Fin de revue

L'agent de revue notifie l'assigneur/demandeur avec un résumé clair des conclusions. Une revue n'est jamais close sans cette notification.
