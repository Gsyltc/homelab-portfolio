---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: ""
superseded_by: ""
---

# Capitalisation des règles : candidats structurants ou récurrents seulement

## Status

Accepted

## Date de création

2026-12-10

## Contexte

- **Problème** : sur un dossier mesuré, trois candidats-règles (D26 à D28) ont coûté 6 runs, dont un renvoi sécurité, pour une règle écrite.
- **Technique** : la clôture présente chaque candidat capturé dans un message séparé, une décision par candidat, avec contrôle de conflit et contrôle sécurité après réponse.
- **Organisation / humain** : chaque candidat de faible portée consomme un tour humain et une notification.
- **Tension** : moins de sollicitations ⇄ ne perdre aucun apprentissage utile.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Contrôle de conflit et revue sécurité inchangés | must |
| CRI-002 | Aucune règle écrite sans validation humaine explicite | must |
| CRI-003 | Aucun apprentissage perdu | should |
| CRI-004 | Moins de messages de clôture | should |

## Décision

1. **Présentation** : un candidat est proposé à la clôture seulement s'il est **structurant** (touche un invariant ou un contrat) ou **récurrent** (même signature dans au moins 2 workflows).
2. **Récapitulatif** : les autres candidats sont ajoutés à `homelab/rules/recapitulatif.md`, sans message ni notification. Le Tech Lead Homelab le présente quand il compte 10 lignes ou sur demande, une décision par ligne.
3. **Doute** : un doute sur « structurant » se tranche en proposant le candidat. Un candidat visé par SEC-2 ou SEC-4 est structurant.

Inchangé : contrôle de conflit à l'admission, contrôle sécurité, application au prochain workflow, aucune écriture sans réponse humaine.

## Conséquences

### Positives

- **POS-001** : les messages de clôture ne portent que des candidats à fort effet ou confirmés par la répétition.
- **POS-002** : la récurrence devient mesurable (signature, issue, date).

### Négatives

- **NEG-001** : un apprentissage ordinaire attend sa récurrence ou le seuil de 10 lignes avant d'être décidé.
- **NEG-002** : une signature mal choisie masque une récurrence ; la signature est posée à la capture et relue à la qualification.
- **NEG-003** : un fichier de plus à tenir, versionné et revu en PR.

## Alternatives étudiées

### ALT-001 - Présenter tous les candidats

Statu quo.

**Raison du rejet** : coût mesuré (6 runs pour une règle écrite).

### ALT-002 - Écrire les candidats ordinaires sans validation

**Raison du rejet** : contraire à SEC-3 et SEC-5 ; aucune règle sans validation humaine explicite.

## Notes d'implémentation

- **IMP-001** : la qualification et le récapitulatif sont décrits une seule fois dans `homelab/rules/README.md`. `closure` Step 3 et `conductor` y renvoient.
- **IMP-002** : `recapitulatif.md` est hors des couches de règles et sans valeur normative.

## Historique des amendements

- 2026-12-16 : le lien de REF-002 vise `homelab/common/stages/deploiement/closure.md` ([ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md)). Sans changement de décision (HOM-508).
- 2026-12-27 : la qualification et le récapitulatif sont décrits dans `homelab/common/protocols/learning-loop.md`. Sans changement de décision (HOM-602).

## Références

- **REF-001** : [Règles persistantes](../homelab/rules/README.md)
- **REF-002** : [Clôture](../homelab/common/stages/deploiement/closure.md)
- **REF-003** : [ADR-0062 - Gate d'ouverture fusionné et réponse « Keep sauf … »](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md)
