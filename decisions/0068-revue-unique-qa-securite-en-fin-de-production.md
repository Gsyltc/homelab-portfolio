---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Analyste QA, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: ""
superseded_by: ""
---

# Revue unique QA + sécurité en fin de Production, jointure d'étape et réveil unique

## Status

Accepted

## Date de création

2026-12-10

## Contexte

- **Problème** : sur un dossier mesuré (HOM-334), le Tech Lead a été réveillé 2 fois pour attendre le second rapport de revue, et deux agents ont relu le même lot en chargeant chacun leur contexte.
- **Technique** : chaque reviewer remettait son rapport par un commentaire avec mention du Tech Lead. Chaque mention enfilait un run, y compris pour un retour partiel qui n'appelait aucune action.
- **Organisation / humain** : la décision Q7 (HOM-348) demande une seule passe QA + sécurité en fin de Production.
- **Tension** : moins de runs ⇄ deux regards indépendants (contrôle technique de la QA, jugement de posture de l'Architecte de sécurité).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Garde-fous SG-1..6 et plancher SG-3 inchangés | must |
| CRI-002 | Deux rapports distincts, un par rôle de revue | must |
| CRI-003 | Un seul réveil du Tech Lead pour la revue | must |
| CRI-004 | Aucune revue pendant la Production | should |
| CRI-005 | Mécanisme de plateforme isolé dans `plateforme.md` | should |

## Décision

1. **Aucune revue pendant la Production.** Les producteurs ne lancent que leurs sensors déterministes et closent leur tâche à la remise.
2. **Une seule passe de revue** sur le lot complet, ouverte par le Tech Lead dans le même tour pour l'Analyste QA et l'Architecte de sécurité Homelab : deux tâches d'une même étape, même version (`sha256`).
3. **Retour sans commentaire ni mention.** Le reviewer joint son rapport à sa tâche et la clôt. Un retour partiel ne déclenche rien.
4. **Jointure d'étape.** La plateforme réveille le Tech Lead une seule fois, quand la dernière tâche de l'étape est close. Le Tech Lead rend alors une synthèse unique.
5. **Statuts.** `done` signifie « remise faite ». L'acceptation est portée par le verdict `OK` des deux rapports.
6. **Source unique.** Le parcours est décrit dans `homelab/common/protocols/reviewer.md`. Le mécanisme concret est décrit dans `homelab/common/protocols/plateforme.md`.

Inchangé : deux reviewers, deux rapports, SG-1..6, plancher SG-3, validation humaine granulaire, synthèse unique avant tout correctif, un seul lot de correctifs par livrable.

## Conséquences

### Positives

- **POS-001** : un seul réveil du Tech Lead entre la fin de la Production et la synthèse, au lieu d'un par rapport.
- **POS-002** : aucun commentaire de retour pour les reviewers et les producteurs d'étape.
- **POS-003** : le parcours tient dans un seul fichier, les autres textes y renvoient.

### Négatives

- **NEG-001** : un défaut de conception est remonté plus tard (fin de Production). Le Tech Lead signale à l'avance les risques connus au choix d'une source.
- **NEG-002** : un reviewer qui oublie de clore sa tâche bloque la jointure. Le blocage se signale par mention du Tech Lead.
- **NEG-003** : deux agents chargent encore leur contexte, un par rôle.
- **NEG-004** : le comportement dépend d'une primitive de jointure de la plateforme. Sans elle, l'agent s'arrête et demande.

## Alternatives étudiées

### ALT-001 - Une seule revue combinée par un seul agent

Une seule tâche, deux sections de rapport (QA et sécurité).

**Raison du rejet** : un seul agent porterait à la fois le contrôle technique et le jugement de posture. L'indépendance des deux regards et le plancher SG-3 seraient affaiblis. Option rouvrable par une décision dédiée et une revue de l'Architecte de sécurité.

### ALT-002 - Statu quo (revues parallèles, une mention par rapport)

**Raison du rejet** : 2 runs du Tech Lead pour attendre le second rapport, mesurés sur HOM-334.

### ALT-003 - Règle de réveil explicite sur l'issue parente

**Raison du rejet** : la plateforme réveille déjà le parent à la clôture de la dernière tâche d'une étape. Une règle de plus doublerait le réveil.

## Notes d'implémentation

- **IMP-001** : fichiers modifiés : `reviewer.md` (parcours), `stage-protocol.md` (statuts, barrière), `governance-security.md` (retour A2A, séquence), `report-format.md`, `producer-report.md`, `plateforme.md`, fiches `quality-assurance`, `security-delegation`, `central-quality-control`, `docker-compose-creation`, `terraform-configuration`, `conductor.md` et fiches d'agent.
- **IMP-002** : la re-vérification après correctifs réutilise le même mécanisme (nouvelle étape). Son remplacement par un contrôle scripté relève de HOM-354.
- **IMP-003** : revue de l'Architecte de sécurité Homelab requise avant fusion (règle de sécurité et retour A2A touchés).

## Historique des amendements

- `2026-12-28` — Remplacée en partie par [ADR-0160](0160-ecarts-graves-rappels-et-corrections-dans-les-taches-existantes.md) : retour sans mention, clôture des revues et nouvelles tâches de re-revue.
- `2026-12-29` — Remplacée en partie par [ADR-0162](0162-homelab-revues-livrees-en-revue-et-reveil-a-la-livraison.md) : clôture des tâches de revue par le reviewer, réveil à la clôture et statut de remise des revues.

## Références

- **REF-001** : [Revue de lot — parcours de revue unique](../homelab/common/protocols/reviewer.md)
- **REF-002** : [Plateforme d'exécution](../homelab/common/protocols/plateforme.md)
- **REF-003** : [Cycle de statut et barrière de stage](../homelab/common/protocols/stage-protocol.md)
- **REF-004** : [ADR-0039 - Alignement du flux A2A new-stack Homelab](0039-alignement-flux-a2a-new-stack-homelab.md)
