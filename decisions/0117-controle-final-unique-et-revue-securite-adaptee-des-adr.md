---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-17"
supersedes: ""
superseded_by: ""
---

# Contrôle final unique et revues d'ADR sans gate, porteuses de notes d'implémentation

## Status

Accepted

## Date de création

2026-12-17

## Contexte

- **Problème** : un livrable de Construction passe par une revue de cohérence, une revue de sécurité et le spécialiste, soit au moins cinq réveils d'agents. Les revues se répètent livrable après livrable.
- **Technique** : `walking-skeleton` et `detailed-deliverables` portent chacun un reviewer, et `detailed-deliverables` crée une sous-tâche dynamique à l'Architecte cybersécurité. Le gate de Construction est déjà unique.
- **Technique** : sous `express` et `poc`, `consolidation-handoff` exige un artefact de contrôle dont le producteur est inactif.
- **Sécurité** : le plancher de sécurité exige une revue indépendante, non substituable, avant toute validation humaine d'une architecture. Affaiblir une revue est elle-même une modification soumise au contrôle de sécurité.
- **Métier** : l'humain veut les revues en dernier, juste avant le gate unique, avec la cohérence jouant le rôle de QA. Il veut aussi que l'ADR soit relue par le QA et par la sécurité, sans que ces revues forment un gate : elles ajoutent à l'ADR des notes d'implémentation que les producteurs suivent.
- **Tension** : moins de réveils ⇄ une faille de conception découverte tard.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Plancher de sécurité intact : revue indépendante non substituable avant chaque validation humaine d'une architecture | must |
| CRI-002 | Réveils d'agents réduits | should |
| CRI-003 | Faille de conception visible par l'humain avant le gate d'Inception | should |
| CRI-004 | Notes de sécurité et de cohérence propagées vers les producteurs et vérifiées | should |
| CRI-005 | Coût de la revue d'ADR proportionné au scope | could |

## Décision

Les revues de Construction sont portées par un contrôle final unique, juste avant le gate unique. L'ADR reçoit deux revues, sécurité et cohérence, sans gate, avant le gate d'Inception.

1. **Contrôle final unique** : `security-consistency-check` s'exécute après `detailed-deliverables` et avant le gate de `consolidation-handoff`. Il vérifie le lot complet.
2. **Deux revues en parallèle, une seule jointure** :
   - Revue de cohérence (rôle QA) par le Reviewer de cohérence : structure, complétude, correspondance documentation ↔ ADR, conflits, orphelins, conventions.
   - Revue de sécurité adversariale par le Reviewer de sécurité : OWASP / STRIDE sur le lot, couverture de chaque impact de sécurité, suivi des notes d'implémentation de sécurité, recherche de ce qui n'a pas été vu en amont.
   - Deux tâches d'une même étape, même lot. Chaque reviewer joint son rapport et clôt sa tâche, sans mention ni commentaire. Le coordinateur est réveillé une seule fois, quand les deux sont closes, et rend une synthèse unique.
3. **Suite** : sans écart, l'artefact `controle_securite_coherence` est produit. Avec écarts, un seul lot de correctifs par spécialiste, puis une seule re-revue limitée aux éléments listés et à leurs effets directs.
4. **Plancher SG-3** : aucun script, sensor ou gate ne porte, ne remplace ni ne conditionne le contrôle final.
5. **Plus de revue par livrable en Construction** : `walking-skeleton` et `detailed-deliverables` n'ont plus de reviewer. La sous-tâche dynamique à l'Architecte cybersécurité est supprimée. Un impact de sécurité émergent est tracé par le lead, listé dans son retour et revu au contrôle final.
6. **Mission du producteur** : le message de délégation porte `impacts_securite` (impacts à intégrer, liste vide admise) et `notes_implementation` (références `IMP-nnn` de l'ADR, de nature sécurité et cohérence). Le retour peut lister des impacts émergents.
7. **Revues de l'ADR, sans gate** :
   - Deux reviewers relisent l'ADR l'un après l'autre, dans la même tâche (l'issue de l'ADR), avant le gate d'Inception : d'abord le Reviewer de cohérence (QA), puis le Reviewer de sécurité. Pas de tâche de revue séparée, pas de jointure.
   - Sécurité, portée adaptée par défaut : l'ADR (décision, alternatives, conséquences) et les impacts de sécurité identifiés sur l'issue. Sous `security-patch` et `enterprise` : revue complète, de même profondeur que le contrôle final.
   - Cohérence : correspondance avec les ADR existantes, conflits, complétude, conventions.
   - Chaque reviewer retourne son rapport à l'auteur de l'ADR, qui lance la revue suivante. Ces revues ne forment pas un gate : aucun renvoi, aucune boucle de correction, aucune nouvelle revue. Chaque rapport porte `revue.notes_implementation` (liste de `{nature, note, cible}`, nature `securite` ou `coherence`).
   - L'auteur de l'ADR reporte les notes telles quelles dans `## Notes d'implémentation` (`IMP-nnn` marquées `[sécurité]` ou `[cohérence]`) avant de proposer l'ADR, et corrige le texte de l'ADR s'il le juge utile. Un écart grave de sécurité qu'il ne lève pas est présenté à l'humain, avec le rapport, au gate d'Inception.
   - L'ADR n'est proposée que si l'issue de l'ADR porte les deux rapports indépendants, non rédigés par l'auteur. Le plancher SG-3 est tenu : la revue de sécurité précède la validation humaine.
   - Les notes sont reprises dans la mission de chaque producteur ; le contrôle final vérifie leur suivi.
8. **Actif sous tous les scopes** : `security-consistency-check` couvre les huit scopes. Sous `express` et `poc`, il s'exécute dès qu'il y a déploiement ou action à impact.
9. **Faille de conception sur une ADR acceptée** : l'ADR est amendée ou remplacée, avec arrêt et mention de l'humain.
10. **Exception de retour** : au contrôle final seulement, les reviewers ne retournent pas au spécialiste. La clôture de la tâche déclenche la jointure. Pour l'ADR, le rapport est retourné à l'auteur.

Invariants inchangés : validation humaine choix par choix ; contrôle de sécurité OWASP / STRIDE systématique et précédant chaque validation humaine d'une architecture ; piste d'audit ; plancher SG-3.

## Conséquences

### Positives

- **POS-001** : plus de revue par livrable ; deux reviewers, une jointure, un réveil du coordinateur.
- **POS-002** : le plancher SG-3 est tenu aux deux points décisifs : ADR avant Inception, lot avant le gate unique.
- **POS-003** : les notes d'implémentation de sécurité et de cohérence de l'ADR parviennent aux producteurs, et le contrôle final vérifie leur suivi.
- **POS-004** : l'artefact de contrôle a un producteur actif sous tous les scopes.
- **POS-005** : le parcours de revue est aligné sur celui du workflow `homelab`.

### Négatives

- **NEG-001** : la revue de sécurité des livrables est différée en fin de Construction ; un défaut de squelette se découvre après la production du lot.
  - Mitigation : revue de l'ADR en amont avec notes, impacts dans la mission, règle de reprise (ADR amendée), arrêt sur impact émergent.
- **NEG-002** : la portée de la revue de sécurité d'ADR est restreinte (affaiblissement au sens SG-6).
  - Mitigation : la présente ADR est relue par le Reviewer de sécurité ; revue complète sous `security-patch` et `enterprise` ; plancher SG-3 inchangé.
- **NEG-003** : une tâche de revue jamais close bloque la jointure sans signal.
  - Mitigation : le coordinateur contrôle l'état des deux tâches à chaque réveil ; l'issue en attente reste visible.
- **NEG-004** : les reviewers du contrôle final ne mentionnent personne : l'invariant « le reviewer retourne au spécialiste » ne vaut plus.
  - Mitigation : exception écrite une seule fois dans le protocole de revue.
- **NEG-009** : sans renvoi ni nouvelle revue, une correction de l'ADR décidée par l'auteur n'est pas revérifiée avant le gate.
  - Mitigation : le contrôle final relit la cohérence documentation ↔ ADR ; un écart grave de sécurité non levé est présenté à l'humain au gate d'Inception.
- **NEG-005** : une re-revue limitée peut manquer un effet de bord de correctif.
  - Mitigation : la re-revue vérifie les effets directs et signale toute modification hors liste.
- **NEG-006** : sous `express` et `poc`, l'étape amont `detailed-deliverables` reste inactive ; l'écart de graphe se déplace de `consolidation-handoff` vers `security-consistency-check`.
  - Mitigation : résolution avec le registre des exigences et la validation des fiches de stage ; le contrôle porte sur les fichiers modifiés par le travail.
- **NEG-007** : sous `poc`, la condition de déploiement ne se réalise jamais (pas d'Operation).
  - Mitigation : stage déclaré actif pour respecter la décision et le plancher en cas de changement de scope.
- **NEG-008** : le guide d'utilisation PDF de `core` devient obsolète.
  - Mitigation : régénération planifiée après les changements de structure.

## Alternatives étudiées

### ALT-001 - Statu quo : revue de cohérence puis de sécurité par livrable

Référence de la comparaison.

**Raison du rejet** : au moins cinq réveils par livrable ; revues répétées.

### ALT-002 - Contrôle final unique, ADR sans revue

Le gate d'Inception valide l'ADR sur la seule vue des impacts.

**Raison du rejet** : l'ADR serait validée sans revue indépendante (CRI-001) ; aucune note de production (CRI-004).

### ALT-003 - Contrôle final unique, revues d'ADR avec gate (renvoi et boucle de correction)

**Raison du rejet** : l'humain veut des revues sans gate qui enrichissent l'ADR de notes ; la boucle de renvoi conserve les réveils par ADR (CRI-002).

### ALT-004 - Revues par livrable conservées, lancées en parallèle

**Raison du rejet** : la répétition par livrable subsiste ; le gain de réveils est faible.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 | 0 | 0 |
| CRI-002 | 2 | 0 | +2 | 0 | 0 | +2 |
| CRI-003 | 2 | 0 | −2 | 0 | 0 | 0 |
| CRI-004 | 2 | 0 | −2 | +2 | 0 | +2 |
| CRI-005 | 1 | 0 | +1 | 0 | 0 | +1 |
| **Total** | | **0** | **−4** | **+2** | **0** | **+5** |

## Notes d'implémentation

- **IMP-001** : `core/common/stages/construction/security-consistency-check.md` : réécrire (décisions 1 à 4, 8, 9) ; `execution: CONDITIONAL` ; huit scopes ; `support_agents: [Reviewer de cohérence]` ; `mode: inline` ; `reviewer` inchangé.
- **IMP-002** : `walking-skeleton` et `detailed-deliverables` : `reviewer: null`, `review_class: none`, retrait de `review_artifact` et des lignes « Review artifact ». `detailed-deliverables` : supprimer le Step 1.1 et le Step 2 de revue, renuméroter, ajouter le traitement d'un impact émergent (décision 5).
- **IMP-003** : `design-and-decisions` : Step 2 devient deux revues successives sans gate (cohérence puis sécurité, décision 7), notes d'implémentation reportées dans l'ADR, garde-fou de proposition, tableau des statuts, flux ADR. `deliverables-breakdown` : diagramme du flux ADR, cycle de livrable, « Les revues ne sont pas des issues » (exception du contrôle final), mission déléguée (décision 6).
- **IMP-004** : `reviewer.md` (QA = Reviewer de cohérence, revues d'ADR successives sans gate, adaptée ou complète pour la sécurité, parcours de revue unique, exception de retour, notes d'implémentation, diagramme) ; `stage-protocol.md` (cycle de livrable, fenêtre de pose du lien de retour, checklist de sortie) ; `governance-security.md` (rôles, contrôle sécurité systématique, champs `impacts_securite` et `notes_implementation` du message A2A, ligne `express`) ; `scopes-and-axes.md` (matrice) ; `stage-definition.md` (exception de la règle du reviewer de sécurité) ; `conductor.md` (tableau, diagrammes, séquence).
- **IMP-005** : créer `core/common/protocols/plateforme.md` minimal : primitive de jointure d'étape et correspondance Multica (étape, clôture par le titulaire, réveil à la dernière clôture).
- **IMP-006** : `consolidation-handoff` Step 1 : présenter la synthèse du contrôle final, écarts résiduels en points bloquants. `delivery-handoff` : précondition « réalisés et revus » renvoie au contrôle final.
- **IMP-007** : `core/agents/security-reviewer-agent.md` et `consistency-reviewer-agent.md` : modes de revue, rôle QA, retour par clôture de tâche. Relire `cybersecurity-architect-agent.md` et `solution-architect-agent.md`.
- **IMP-008** : amendements datés dans les ADR 0006 (contrôle de sécurité des livrables porté par le contrôle final, avant le gate unique), 0008 et 0009 (stages sans reviewer), 0050 (deux champs du message A2A).
- **IMP-009** : `python3 scripts/adr_index.py add 0117`, compléter `resume`, `mots_cles`, `portee`, `composants` ; `adr_index.py check` ; entrée `CHANGELOG`.
- **IMP-010** : contrôles avant livraison : `stage_lint.py` sans écart nouveau sur `core` (21 écarts de référence), `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), carte `workflow_map.py core` après le changement et ses différences.
- **IMP-011** : hors périmètre, à traiter ailleurs : script d'impacts de sécurité, registre des exigences, `stage_lint` adapté à `core`, conformité des skills et agents, guide PDF.

## Historique des amendements

- 2026-12-17 : décision 1, le contrôle final porte aussi le sensor `openspec-valide` (advisory, il remplace l'attestation manuelle de l'OpenSpec Expert) ; l'OpenSpec Expert est en appui du contrôle et corrige le change dans le lot de correctifs unique ; la revue de cohérence vérifie que les livrables couvrent les deltas et les tâches du change. Le plancher SG-3 est inchangé. Voir [ADR-0121](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md).
- 2026-12-18 : décision 7, les impacts de sécurité sur lesquels porte la revue adaptée de l'ADR proviennent d'un fichier `impacts_securite.json`, produit par un script combiné à Laya, complété par l'auteur de l'ADR ; le contrôle final vérifie que chaque impact a son exigence et son suivi. Le plancher SG-3 est inchangé : ce traitement ne remplace aucune revue. Voir [ADR-0123](0123-impacts-securite-identifies-par-script-combine-a-laya.md).
- 2026-12-19 : décision 8, le contrôle final suit deux voies exclusives selon le scope : `complet` (livrables détaillés requis) et `allege` sous `poc` et `express` (fichiers modifiés, `design-and-decisions` seul requis). Il reste actif sous les huit scopes ; le plancher SG-3 est inchangé. Voir [ADR-0127](0127-controle-final-voies-complet-et-allege-sous-poc-et-express.md).
- 2026-12-19 : la revue de sécurité de l'ADR (décision 7) est **complète** aussi dès que le script d'impacts signale un impact critique ou un doute, en plus de `security-patch` et `enterprise` ; une revue de sécurité ciblée de la proposition s'ajoute, sans validation propre, sur impact critique, doute, ou changement sans ADR avec impact. Le plancher SG-3 est précisé : un script peut ajouter une revue ou en augmenter la profondeur, jamais l'alléger ni la remplacer ; la condition de scope de la revue de l'ADR et du contrôle final est inchangée. Aucune supersession : le contrôle final unique et les revues d'ADR sans gate restent la décision. Voir [ADR-0129](0129-revues-de-securite-fondees-sur-limpact-critique-et-impacts-avant-la-proposition.md).
- 2026-12-19 : décision 8, le contrôle final est exécuté sous les huit scopes et produit toujours `controle_securite_coherence`. Sous `express` et `poc` sans déploiement ni action à impact, il consigne « sans objet : plancher OWASP / STRIDE actif » et ne lance aucune revue. Sans ADR, `adr_a_jour` et `coherence_doc_adr` sont consignés « sans objet : aucune ADR ».. Voir [ADR-0131](0131-gates-dinception-sous-poc-et-express-et-controle-final-toujours-produit.md).
- 2026-12-29 : décisions 2 et 10 remplacées en partie. Au contrôle final, le reviewer passe sa tâche en revue au lieu de la clore ; le coordinateur est réveillé à la livraison des deux revues et les clôt après lecture. Le reste est inchangé. Voir [ADR-0163](0163-core-revues-livrees-en-revue-et-reveil-a-la-livraison.md).

## Références

- **REF-001** : [ADR-0005 - Verification gates et Sensors déterministes advisory](0005-verification-gates-et-sensors.md)
- **REF-002** : [ADR-0006 - Passage à 5 phases et mode d'autonomie en Construction](0006-passage-5-phases-et-mode-autonomie-construction.md)
- **REF-003** : [ADR-0008 - Alignement des définitions d'agents sur AI-DLC](0008-alignement-definitions-agents-sur-ai-dlc.md)
- **REF-004** : [ADR-0009 - Alignement des fiches de stage sur AI-DLC](0009-alignement-fiches-de-stage-sur-ai-dlc.md)
- **REF-005** : [ADR-0050 - Message A2A du workflow `core` en YAML joint](0050-message-a2a-core-fichier-yaml-joint-et-transmission-sensors.md)
- **REF-006** : [ADR-0068 - Revue unique QA + sécurité en fin de Production, jointure d'étape et réveil unique](0068-revue-unique-qa-securite-en-fin-de-production.md)
- **REF-007** : [ADR-0114 - Gate granulaire unique en Construction, Initialization en un stage](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md)
