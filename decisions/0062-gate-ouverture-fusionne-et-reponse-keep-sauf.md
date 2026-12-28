---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: ""
superseded_by: ""
---

# Gate d'ouverture fusionné et réponse « Keep sauf … »

## Status

Accepted

## Date de création

2026-12-10

## Contexte

- **Problème** : l'Idéation et le Cadrage présentent deux messages successifs. Sur un dossier mesuré, environ 77 % des décisions ont reçu un simple Keep, et 5 lignes portaient « Alternatives : aucune ».
- **Technique** : la validation granulaire impose une réponse par ligne. Le registre de décisions numérote chaque ligne sans réutiliser d'identifiant.
- **Organisation / humain** : chaque aller-retour humain coûte un tour de plus et une notification.
- **Tension** : moins d'allers-retours ⇄ validation explicite de chaque ligne.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque ligne reste présentée et validée séparément | must |
| CRI-002 | Aucune validation par silence | must |
| CRI-003 | Moins de messages avant la Production | should |
| CRI-004 | Une ligne sans choix réel n'occupe pas un tour de décision | should |

## Décision

Trois règles liées :

1. **Ligne sans alternative** : ce n'est pas une décision. Elle est présentée dans « Paramètres déduits » et validée par la réponse au gate.
2. **Réponse « Keep sauf … »** : valide chaque ligne présentée sauf celles listées avec leur verbe (Modify, Redo). Chaque ligne est tracée séparément au registre.
3. **Gate d'ouverture fusionné** : l'Idéation et la demande de paramètres du Cadrage forment un seul message quand toutes les conditions sont réunies (stack, aucun doute de pré-sélection, aucune valeur détenue par l'humain seul, documentation suffisante pour OIDC). Sinon, deux gates.

Inchangé : un silence ne vaut jamais Keep. Le gate final revalide l'ensemble des livrables.

## Conséquences

### Positives

- **POS-001** : un message de moins avant la Production sur une stack à pré-sélections confiantes.
- **POS-002** : les tableaux de décisions ne contiennent plus que des choix réels.
- **POS-003** : une réponse courte reste exploitable par le registre.

### Négatives

- **NEG-001** : un Keep global valide aussi le bloc « Paramètres déduits » ; une erreur y passe plus facilement qu'avec une ligne dédiée.
- **NEG-002** : la fusion avance des paramètres du Cadrage avant la fin de l'Idéation ; une modification d'une ligne oblige à re-présenter ses dépendantes.

## Alternatives étudiées

### ALT-001 - Conserver deux gates et une ligne par valeur

Statu quo.

**Raison du rejet** : tours et lignes sans choix réel, mesurés sur un dossier réel.

### ALT-002 - Silence vaut Keep

Aucune réponse = validation.

**Raison du rejet** : contraire à la validation explicite ; une action à impact ne se déclenche jamais par défaut.

## Notes d'implémentation

- **IMP-001** : le sensor `initial-proposal` avertit, sans rejeter, quand une section de pré-sélection n'a ni `alternatives` ni `deduit`. Le sensor `required-parameters` s'exécute avant le gate fusionné.
- **IMP-002** : la lecture de « Keep sauf … » est portée par le script de gate ; ses ambiguïtés renvoient une question, jamais une devinette.
- **IMP-003** : le gate `ouverture` du script de gate produit le message et la consigne de notification.

## Historique des amendements

- `2026-12-27` — Remplacée en partie par [ADR-0155](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) : la réponse « Keep sauf … » s'écrit « Accepter sauf … ».

## Références

- **REF-001** : [Format de retour vers l'humain](../homelab/common/protocols/output-format.md)
- **REF-002** : [ADR-0060 - Pré-sélection Laya de l'authentification](0060-preselection-laya-authentification-obligatoire.md)
- **REF-003** : [ADR-0061 - Pré-sélection Laya de la base de données](0061-preselection-laya-base-de-donnees-obligatoire.md)
