---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: "0056-canal-ombre-laya-preselection-base-de-donnees.md"
superseded_by: ""
---

# Pré-sélection Laya de la base de données obligatoire à l'initialisation (D6)

## Status

Accepted

## Date de création

2026-12-10

## Contexte

- **Problème** : deux pré-sélections identiques coexistent. La pré-sélection Laya du type de base de données a été mesurée en parallèle de la pré-sélection sans Laya (expérience). La mesure est concluante : le mécanisme fonctionne.
- **Technique** : les contrats, scripts et tests Laya existent mais leurs chemins documentés pointaient vers des emplacements inexistants.
- **Organisation / humain** : le responsable de la plateforme retient le mécanisme comme norme d'initialisation.
- **Tension** : une seule voie fiable ⇄ dépendance au service `laya-serve`.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Mécanisme éprouvé conservé tel quel (scripts, contrats, échec fermé) | must |
| CRI-002 | Une seule voie de pré-sélection | must |
| CRI-003 | Un seul emplacement pour les contrats | should |

## Décision

La pré-sélection Laya du type de base de données remplace la pré-sélection existante : elle devient l'unique voie de pré-sélection, obligatoire à l'initialisation.

- Conserver le mécanisme : scripts, contrats, échec fermé (`humain` / `review`).
- Supprimer la pré-sélection sans Laya (fiche et règle propre).
- Retirer le statut d'essai : plus de `shadow`, d'« ombre », de `livrable: false`.
- Contrats et scripts dans `homelab/scripts/decisions/database-preselection/`, emplacement unique.
- La règle (PostgreSQL mutualisé, sinon moteur exigé, sinon `none`) est reprise à l'identique par le script Laya.

## Conséquences

### Positives

- **POS-001** : Laya est exécuté à chaque demande concernée, avec une trace sur l'issue.
- **POS-002** : un seul mécanisme, déjà testé sans réseau.

### Négatives

- **NEG-001** : le service `laya-serve` devient un prérequis d'initialisation ; son indisponibilité renvoie à l'humain.
- **NEG-002** : le doute et l'échec du service renvoient à l'humain, sans valeur par défaut.

## Alternatives étudiées

### ALT-001 - Conserver les deux voies en parallèle

Laya en essai, pré-sélection sans Laya comme référence.

**Raison du rejet** : les deux font la même chose ; la mesure est concluante.

### ALT-002 - Laya comme source de la valeur, sans renvoi à l'humain

Recommander une valeur par défaut quand Laya échoue.

**Raison du rejet** : le doute et l'échec du service doivent rester décidés par l'humain, jamais par un choix implicite.

## Notes d'implémentation

- **IMP-001** : fiche `*-laya` branchée sur les consommateurs (approbation d'intention, contrôle de `preselection.json`) ; ancienne fiche supprimée.
- **IMP-002** : démarrage du service à la demande traité séparément.

## Références

- **REF-001** : [ADR-0056 - Canal ombre Laya D6](0056-canal-ombre-laya-preselection-base-de-donnees.md)

## Historique des amendements

- 2026-12-11 : le script et les tests de D6 sont supprimés ; le contrat `database-preselection.questions.json` porte la règle (`premier_oui`) et le moteur vit dans la skill `laya` ([ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)). Le mécanisme, la règle, les contrats et l'échec fermé décrits ici sont inchangés ; seul l'emplacement des scripts (section Décision, IMP-001) est modifié.
