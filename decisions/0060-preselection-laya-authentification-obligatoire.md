---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: "0055-canal-ombre-laya-preselection-advisory-parallele.md"
superseded_by: "0065-regle-authentification-laya-v6.md"
---

# Pré-sélection Laya de l'authentification obligatoire à l'initialisation (D5)

## Status

Superseded par [ADR-0065](0065-regle-authentification-laya-v6.md)

## Date de création

2026-12-10

## Contexte

- **Problème** : deux pré-sélections identiques coexistent. La pré-sélection Laya du type d'authentification a été mesurée en parallèle de la pré-sélection sans Laya (expérience). La mesure est concluante : le mécanisme fonctionne.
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

La pré-sélection Laya du type d'authentification remplace la pré-sélection existante : elle devient l'unique voie de pré-sélection, obligatoire à l'initialisation.

- Conserver le mécanisme : scripts, contrats, échec fermé (`humain` / `review`).
- Supprimer la pré-sélection sans Laya (fiche et règle propre).
- Retirer le statut d'essai : plus de `shadow`, d'« ombre », de `livrable: false`.
- Contrats et scripts dans `homelab/scripts/decisions/auth-preselection/`, emplacement unique.
- La règle v5 du script Laya devient la règle active (`oidc → saml → ldap → local`, `forwardauth` si l'auth locale est désactivable ou par défaut). SAML et LDAP ne sont jamais recommandés (non implémentés en aval, [ADR-0024](0024-retrait-temporaire-saml-ldap-authentification.md)) : renvoi à l'humain.

## Conséquences

### Positives

- **POS-001** : Laya est exécuté à chaque demande concernée, avec une trace sur l'issue.
- **POS-002** : un seul mécanisme, déjà testé sans réseau.

### Négatives

- **NEG-001** : le service `laya-serve` devient un prérequis d'initialisation ; son indisponibilité renvoie à l'humain.
- **NEG-002** : la règle active change (critère « OIDC gratuit » abandonné, défaut `forwardauth`) : contrôle sécurité requis avant fusion.

## Alternatives étudiées

### ALT-001 - Conserver les deux voies en parallèle

Laya en essai, pré-sélection sans Laya comme référence.

**Raison du rejet** : les deux font la même chose ; la mesure est concluante.

### ALT-002 - Laya comme source de la valeur, sans traitement des types non implémentés

Recommander tout type renvoyé par Laya, y compris SAML et LDAP.

**Raison du rejet** : SAML et LDAP ne sont pas déployables ; les recommander produirait une valeur inutilisable.

## Notes d'implémentation

- **IMP-001** : fiche `*-laya` branchée sur les consommateurs (approbation d'intention, contrôle de `preselection.json`) ; ancienne fiche supprimée.
- **IMP-002** : démarrage du service à la demande traité séparément.

## Références

- **REF-001** : [ADR-0055 - Canal ombre Laya D5](0055-canal-ombre-laya-preselection-advisory-parallele.md)
