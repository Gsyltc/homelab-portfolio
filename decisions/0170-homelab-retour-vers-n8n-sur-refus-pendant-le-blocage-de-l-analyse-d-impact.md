---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Expert n8n, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-31"
supersedes: "0168"
superseded_by: ""
---

# homelab : retour vers n8n sur un refus pendant le blocage de l'analyse d'impact

## Status

Accepted

## Date de création

2026-12-31

## Contexte

- **Problème** : une mise à jour refusée pendant le blocage de l'analyse d'impact ne produit aucun retour, donc n8n n'apprend pas le refus.
- **Technique** : un enjeu relevé par l'analyse bloque la demande avant la validation de la mise à jour.
- **Technique** : le compte-rendu de blocage est composé par un script et publié sans retouche.
- **Technique** : sur `refusée`, le flux de confirmation supprime le mail de la demande.
- **Organisation / humain** : seul l'Expert n8n accède à n8n, et la réponse de l'humain autorise l'exécution.
- **Métier** : le suivi de la demande doit refléter son sort réel.
- **Tension** : informer n8n dès le refus ⇄ ne rien supprimer sur un message mal compris.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | L'information envoyée correspond au sort réel | 3 |
| CRI-002 | L'humain connaît l'effet de sa réponse | 3 |
| CRI-003 | L'exécution n8n reste bornée | 2 |

## Décision

Un refus écrit pendant un blocage sur enjeu envoie `statut` = `refusée` à n8n, pour que le suivi reflète la fin de la demande.

- **Blocage concerné** : un enjeu relevé par l'analyse d'impact (rupture, version non stable, migration, variable d'environnement, sources incomplètes, impact sécurité).
- **Refus** : message d'un humain, postérieur au blocage, qui refuse la mise à jour ou annule la demande. En cas de doute, la question lui est posée.
- **Aucune exécution** : silence, autre version visée, reroutage, service introuvable, contrôle indisponible.
- **Autorisation** : le compte-rendu de blocage annonce l'exécution et la suppression du mail. Le refus qui suit vaut autorisation.
- **Refus antérieur à l'annonce** : il faut une demande écrite de l'humain pour le transmettre.
- **Exécution** : par l'Expert n8n, une fois par service, avec `service`, la `version` visée et `statut`, avant de clore la demande comme annulée.
- **Échec** : une exécution impossible ou en erreur est signalée et la demande reste annulée.

Dans [ADR-0168](0168-homelab-retour-vers-n8n-par-l-expert-n8n-sur-le-sort-d-une-mise-a-jour.md), seules changent l'absence d'exécution sur « analyse bloquée » et l'autorisation limitée à la demande de validation.

## Conséquences

### Positives

- **POS-001** : n8n apprend un refus prononcé avant la validation.
- **POS-002** : L'humain est prévenu de l'effet avant de répondre.

### Négatives

- **NEG-001** : Un message mal lu supprime le mail à tort.
  - Mitigation : Exiger un refus explicite et poser la question en cas de doute.
- **NEG-002** : Une exécution n8n devient possible dès l'analyse.
  - Mitigation : Limiter au même flux, aux mêmes trois champs et à `refusée`.
- **NEG-003** : Le refus n'est contrôlé que par lecture, sans contrôle automatique.
  - Mitigation : L'Expert n8n vérifie l'auteur, la date et le contenu du message avant d'exécuter.

## Alternatives étudiées

### ALT-001 - Conserver l'absence de retour

Le refus pendant le blocage annule la demande sans informer n8n.

**Raison du rejet** : Le suivi reste en attente d'une mise à jour abandonnée.

### ALT-002 - Retour sur tout blocage de l'analyse

S'ajoutent le service introuvable et le contrôle indisponible.

**Raison du rejet** : La version viendrait de la demande brute, sans analyse qui la confirme.

### ALT-003 - Retour sur tout refus avant la validation

S'ajoute l'annulation aux questions de routage, avant l'analyse.

**Raison du rejet** : La demande n'est pas encore qualifiée comme mise à jour de version.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | Décision |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | 0 | -3 | +3 |
| CRI-003 | 2 | 0 | -2 | -2 | -2 |
| **Total** | | **0** | **+1** | **-2** | **+4** |

## Notes d'implémentation

- **IMP-001** : `version-impact-analysis` : suite donnée au refus, avec l'Expert n8n en agent d'appui.
- **IMP-002** : `version-update-approval` : situation, autorisation et bornes ajoutées à la mission de retour.
- **IMP-003** : conducteur, définition des stages, fiches du Tech Lead et de l'Expert n8n, fiche du scope.
- **IMP-004** : ligne d'annonce dans le compte-rendu de blocage, avec son test.
- **IMP-005** : entrée datée dans l'historique des amendements d'ADR-0168, qui nomme la partie remplacée, et entrée CHANGELOG.

## Références

- **REF-001** : [ADR-0168 - Retour vers n8n](0168-homelab-retour-vers-n8n-par-l-expert-n8n-sur-le-sort-d-une-mise-a-jour.md) — remplace
- **REF-002** : [ADR-0085 - Analyse d'impact en Idéation](0085-analyse-d-impact-de-version-en-ideation.md) — dépend de
- **REF-003** : [ADR-0146 - Contrôles et compte-rendu](0146-controles-deterministes-de-l-analyse-d-impact-de-version.md) — complète
