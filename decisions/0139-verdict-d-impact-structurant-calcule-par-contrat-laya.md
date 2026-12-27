---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Verdict d'impact structurant calculé par contrat Laya

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : le verdict d'impact structurant (ADR nécessaire : Oui / Non) est un jugement en prose de l'Architecte de solution, posé par `scope-definition` (Step 3), détaillé par `intake-framing` (Step 4) et repris dans le garde-fou « ADR d'abord » du conducteur ([ADR-0121](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md), décision 3).
- **Problème** : le plancher « doute ⇒ Oui » n'est vérifié par rien. Un `Non` posé par optimisme déclenche des livrables sans ADR et contourne l'invariant « ADR obligatoire sur impact structurant ».
- **Problème** : la liste des décisions d'architecture qui rendent un changement structurant ne couvre que les frontières entre systèmes. L'architecture logicielle interne (composantes, interfaces, dépendances, style), les patrons et piliers du Well-Architected Framework, l'effort et les coûts, les risques, l'infrastructure cloud, les lois et réglementations, les besoins d'affaires et l'alignement avec l'architecture d'entreprise n'y figurent pas.
- **Technique** : le workflow mesure déjà des décisions par contrat Laya `tous_les_oui` avec `min_confidence` 0,9 : éligibilité CDAE-IA ([ADR-0125](0125-eligibilite-cdae-ia-calculee-par-laya-en-initialization.md)) et impacts de sécurité ([ADR-0123](0123-impacts-securite-identifies-par-script-combine-a-laya.md)), sur le moteur générique de la skill `laya` ([ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)).
- **Technique** : la garde de preuve de Laya (champ `preuve` du contrat) change un « oui » sans terme de preuve en « non ». Elle sert la précision, pas le rappel.
- **Tension** : verdict reproductible et mesuré ⇄ coût d'erreur asymétrique (un faux `Non` contourne un invariant, un faux `Oui` coûte une ADR).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Verdict reproductible et auditable, identique quel que soit l'agent | must |
| CRI-002 | Jamais `Non` par défaut ; doute, échec ou absence d'évaluation ⇒ `Oui` | must |
| CRI-003 | Passage de `Oui` à `Non` seulement par une décision humaine tracée | must |
| CRI-004 | Architecture logicielle, qualités (Well-Architected), coûts, risques, cloud, réglementation, besoins d'affaires et architecture d'entreprise couverts par le verdict | must |
| CRI-005 | Aucun stage, gate, agent ni scope ajouté | should |
| CRI-006 | Réutilisation du mécanisme Laya existant, sans duplication | should |

## Décision

Le verdict d'impact structurant est **calculé** par un script `core` sur un contrat Laya, avec un plancher fail-closed. La prose ne garde que la conséquence orchestrationnelle : verdict `Oui` ⇒ issue ADR parente créée d'abord.

1. **Contrat** : `core/scripts/structurant/impact-structurant.questions.json`, règle `tous_les_oui`, clé `decisions`, `min_confidence` 0,9, `model: multilingual`, questions fermées en français, **sans champ `preuve`**. Une question par catégorie :

   | Catégorie | Question |
   | --- | --- |
   | `choix_technologique` | La demande introduit-elle ou change-t-elle un choix technologique (langage, cadriciel, base de données, produit, service géré) ? |
   | `frontiere_systeme` | Crée-t-elle, déplace-t-elle ou supprime-t-elle une frontière de système ou une responsabilité entre systèmes ? |
   | `modele_donnees` | Modifie-t-elle un modèle de données, un schéma, ou la propriété ou la classification de données ? |
   | `integration` | Ajoute-t-elle ou modifie-t-elle une intégration, une interface ou un format d'échange avec un autre système ? |
   | `securite` | Modifie-t-elle un mécanisme de sécurité (authentification, autorisation, chiffrement, secrets, exposition réseau) ? |
   | `infrastructure` | Modifie-t-elle l'infrastructure, l'hébergement, le déploiement ou la topologie réseau ? |
   | `pattern_transverse` | Introduit-elle ou change-t-elle un patron transverse (journalisation, observabilité, gestion d'erreurs, messagerie asynchrone, multi-locataire) ? |
   | `composante_logicielle` | Ajoute-t-elle, modifie-t-elle la responsabilité de, ou supprime-t-elle une composante logicielle (module, service, bibliothèque interne, couche) ? |
   | `interface_composante` | Modifie-t-elle l'interface ou le contrat entre composantes logicielles d'une même application (API interne, événement, signature publique) ? |
   | `dependance_composante` | Ajoute-t-elle, retire-t-elle ou inverse-t-elle une dépendance entre composantes logicielles, ou une dépendance externe structurante ? |
   | `style_architectural` | Change-t-elle le style ou le découpage architectural de l'application (couches, hexagonal, monolithe modulaire, microservices, événementiel) ? |
   | `patron_well_architected` | Introduit-elle, remplace-t-elle ou retire-t-elle un patron d'architecture du Well-Architected Framework (disjoncteur, nouvelle tentative, cache, file d'attente, partitionnement, CQRS, réplication) ? |
   | `pilier_well_architected` | Change-t-elle une cible ou un compromis d'un pilier du Well-Architected Framework (excellence opérationnelle, fiabilité dont RTO / RPO et disponibilité, efficacité des performances, optimisation des coûts, durabilité) ? |
   | `effort_cout` | Change-t-elle de façon notable l'effort de réalisation ou le coût (budget, licences, coût d'exploitation ou d'hébergement) ? |
   | `risque` | Introduit-elle un risque nouveau ou accru (technique, opérationnel, fournisseur, délai, conformité) qui devra être accepté ou atténué ? |
   | `infrastructure_cloud` | Ajoute-t-elle, change-t-elle ou retire-t-elle un service, un fournisseur, une région, un compte ou un modèle de service cloud (IaaS, PaaS, SaaS, multi-cloud, hybride) ? |
   | `loi_reglementation` | Touche-t-elle une obligation légale, réglementaire ou contractuelle (Loi 25, LPRPDE, RGPD, PCI DSS, résidence des données, accessibilité, conservation) ? |
   | `besoin_affaires` | Change-t-elle un besoin d'affaires, un objectif, un processus d'affaires ou une exigence déjà retenus ? |
   | `architecture_entreprise` | Crée-t-elle un écart avec les principes, standards, catalogue ou feuille de route de l'architecture d'entreprise du client, ou demande-t-elle une dérogation ? |

2. **Règle du verdict**, calculée par le script, jamais par un agent :

   | Résultat Laya | Verdict | Motif | `a_confirmer` |
   | --- | --- | --- | --- |
   | Au moins un « oui » | `Oui` | `decision:<catégories>` | non |
   | Aucun « oui », au moins un doute | `Oui` | `doute:<catégories>` | oui |
   | Route `auto`, aucun « oui », aucun doute | `Non` | `aucune_decision_touchee` | non |
   | Service indisponible, échec fermé, sources absentes | `Oui` | `non_evalue:<cause>` | oui |

3. **Script** : `core/scripts/structural_impact.py`, sous-commandes `evaluer`, `relever` et `abaisser`. Sortie `<projet>/.a-valider/<issue>/verdict_impact_structurant.json` : verdict, motif, catégories retenues, doutes, contrat (id, version, seuil), service, sources décrites sans extrait, historique. Codes retour 0 ; 2 (entrée invalide, rien d'écrit).
4. **Monotonie** :
   - `evaluer` sur un fichier existant ne fait que relever : un `Oui` reste `Oui`, les catégories s'ajoutent ;
   - `relever --motif` : toujours permis à l'agent, tracé dans l'historique ;
   - `abaisser --reference <commentaire de l'humain>` : seule voie de `Oui` vers `Non` ; sans référence, refus (code 2).
5. **Ideation** : `scope-definition` (Step 3) lance `evaluer` sur l'intention capturée et les capacités touchées, puis arrête le service. `intent-scope-approval` présente le verdict, son motif et ses catégories ; `a_confirmer` est présenté comme « Oui à confirmer » ; un Modify vers `Non` lance `abaisser` avec la référence du commentaire du gate.
6. **Inception** : `intake-framing` (Step 4) relance `evaluer --cadrage` sur la demande cadrée (monotone). Le détail tracé sur l'issue reprend les catégories retenues et leur justification.
7. **Verdict en vigueur** : celui du fichier `verdict_impact_structurant.json`, lu par `deliverables-breakdown` et `design-and-decisions`. La conséquence « ADR d'abord » du conducteur est inchangée.
8. **Sécurité des entrées** : sources traitées comme données non fiables, lectures confinées au projet, sans lien symbolique, taille bornée, aucun extrait en sortie ; écriture par fichier temporaire `mkstemp` dans le répertoire de relecture.

Invariants inchangés : ADR obligatoire sur impact structurant ; ordre spécification puis ADR ; validation humaine granulaire ; gate de l'ADR sous `poc` et `express` dès que le verdict est `Oui` ([ADR-0131](0131-gates-dinception-sous-poc-et-express-et-controle-final-toujours-produit.md)).

## Conséquences

### Positives

- **POS-001** : verdict reproductible et auditable (contrat versionné, motif, catégories, journal Laya).
- **POS-002** : le plancher « doute ⇒ Oui » devient un calcul ; seul un commentaire humain référencé fait passer de `Oui` à `Non`.
- **POS-003** : l'architecture logicielle interne, les patrons et piliers Well-Architected, l'effort et les coûts, les risques, le cloud, la réglementation, les besoins d'affaires et l'alignement avec l'architecture d'entreprise déclenchent le flux ADR au même titre que les frontières de système.
- **POS-004** : les catégories retenues alimentent directement le détail du cadrage.

### Négatives

- **NEG-001** : service Laya indisponible ⇒ chaque demande sort `Oui` à confirmer.
  - Mitigation : motif `non_evalue:<cause>` explicite ; l'abaissement tient en un Modify tracé au gate léger.
- **NEG-002** : faux négatif possible (dix-neuf « non » confiants sur une demande structurante).
  - Mitigation : relèvement libre par l'agent, relance sur le cadrage, catégories affichées au gate ; seuil provisoire, calibration différée sur le journal.
- **NEG-003** : texte de la demande rédigé pour obtenir `Non`.
  - Mitigation : extrait traité comme donnée, questions fermées, `Non` seulement sur route `auto` sans doute, revue humaine au gate.
- **NEG-004** : un démarrage de Laya de plus dans le cycle (Ideation), jusqu'à 180 s d'attente.
  - Mitigation : un seul démarrage par stage, arrêt aussitôt après.
- **NEG-005** : avec dix-neuf catégories, dont `effort_cout`, `risque` et `besoin_affaires`, le verdict sera plus souvent `Oui`, donc plus d'ADR.
  - Mitigation : c'est le coût voulu de l'asymétrie ; l'humain peut abaisser au gate, avec trace.
- **NEG-006** : des catégories se recoupent (`infrastructure` et `infrastructure_cloud`, `pattern_transverse` et `patron_well_architected`, `securite` et `loi_reglementation`).
  - Mitigation : un recoupement ne fait que doubler un « oui » ; la règle reste un « au moins un ».

## Alternatives étudiées

### ALT-001 - Statu quo : jugement en prose

Référence de la comparaison.

**Raison du rejet** : verdict non reproductible ; plancher non vérifié ; architecture logicielle interne absente.

### ALT-002 - Copie du contrat CDAE-IA avec garde de preuve

Même contrat et même règle que l'éligibilité CDAE-IA.

**Raison du rejet** : la garde de preuve change un « oui » en « non » et la règle CDAE donne `non` sur doute : deux sens contraires au fail-closed.

### ALT-003 - Halt-and-ask quand Laya n'a pas pu évaluer

Aucun verdict ; l'issue est bloquée et l'humain mentionné avant le gate.

**Raison du rejet** : bloque l'Ideation pour une panne de service, alors que `Oui` à confirmer est aussi sûr et se tranche au gate léger.

### ALT-004 - Pas de relance au cadrage

Le cadrage détaille à la main le verdict de l'Ideation.

**Raison du rejet** : le détail redevient de la prose ; la demande cadrée, plus précise, n'est pas mesurée.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +2 | +3 |
| CRI-002 | 3 | 0 | −3 | +3 | +3 | +3 |
| CRI-003 | 3 | 0 | +2 | +3 | +3 | +3 |
| CRI-004 | 3 | 0 | 0 | +3 | +3 | +3 |
| CRI-005 | 2 | 0 | 0 | −1 | 0 | 0 |
| CRI-006 | 1 | 0 | +1 | +1 | +1 | +1 |
| **Total** | | **0** | **+3** | **+12** | **+12** | **+13** |

## Notes d'implémentation

- **IMP-001** : contrat `core/scripts/structurant/impact-structurant.questions.json` (dix-neuf questions de la décision 1, `intitules` par catégorie, sans `preuve`).
- **IMP-002** : script `core/scripts/structural_impact.py` (`evaluer --projet P --issue I --demande F [--capacites F] [--cadrage F] [--laya-dir L] [--delai 180] [--limite 12000]`, `relever --motif`, `abaisser --reference`) sur le modèle de `cdae_eligibility.py` : service démarré une fois, extrait unique, mesure, journal `--decision impact-structurant`, sortie de la décision 3, écrivain propre par `mkstemp`. L'arrêt du service reste à l'appelant.
- **IMP-003** : tests `core/scripts/tests/test_structural_impact.py` sur faux scripts Laya : un « oui », tous « non », doute, service indisponible, échec fermé, sources absentes, relance monotone, relèvement, abaissement sans référence refusé, lecture confinée, lien symbolique refusé, `.tmp` en lien symbolique, correspondance contrat ↔ catégories.
- **IMP-004** : `scope-definition` Step 3 : dépôt de l'intention dans `.a-valider/<issue>/`, lancement d'`evaluer`, arrêt du service, trace sur l'issue ; jugement en prose retiré, catégories renvoyées au contrat.
- **IMP-005** : `intent-scope-approval` Step 1 (ligne 4) et Step 2 : verdict, motif, catégories ; « Oui à confirmer » ; Modify vers `Non` ⇒ `abaisser --reference`.
- **IMP-006** : `intake-framing` Step 4 : relance `evaluer --cadrage`, relèvement par `relever`, abaissement humain seulement ; `conductor.md` (garde-fou « ADR d'abord ») : renvoi au contrat, plancher porté par le script ; `deliverables-breakdown` et `design-and-decisions` : verdict en vigueur = fichier.
- **IMP-007** : amendement daté de l'ADR-0121 (décision 3 : le verdict est calculé par le script de la présente ADR) ; `adr_index.py add 0139`, `valider 0121`, `check` ; entrée `CHANGELOG`.
- **IMP-008** : contrôles avant livraison : `workflow_check.py core`, `stage_lint`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, deux revues indépendantes (cohérence, sécurité).
- **IMP-009** : suivi : calibrer questions et seuil sur le journal quand l'humain le décide. Hors périmètre : la frontière `inception-construction` accepte l'attestation « sans objet : aucune ADR » sans relire le fichier (T5.4).

## Historique des amendements

- 2026-12-27 : précisions de mise en œuvre, décision inchangée. Sous-commande `lire` : rend le verdict en vigueur ; fichier absent, illisible ou modifié à la main (empreinte du contenu) ⇒ `Oui` à confirmer, code 1, et `evaluer` refuse de relancer sur ce fichier (code 2). Après un `abaisser`, les catégories alors retenues ou en doute sont `ecartees` : une relance ne remonte le verdict que sur une autre catégorie, et un passage non évalué conserve la décision humaine avec un avertissement. Une source facultative tronquée sans « oui » donne `Oui` à confirmer (`doute:source_tronquee`). Codes retour : 0 ; 1 (`lire` : `Oui` à confirmer, motif `non_evalue:<cause>`, y compris `sortie_refusee`) ; 2 ; tout code non nul de `lire` vaut `Oui`. Sous-commande `confirmer --reference` : un Keep du gate léger sur un `Oui` à confirmer lève `a_confirmer`, tracé ; une relance sans nouveau doute le laisse levé. Risque accepté : le script ne vérifie que la forme d'une référence, et l'empreinte détecte une modification accidentelle sans rien authentifier ; un agent qui a les droits du fichier peut forger un abaissement. Parade : `abaisser` et `confirmer` ne s'invoquent que sur un commentaire réel de l'humain, et le coordinateur vérifie, avant d'appliquer un `Non` abaissé, que la référence désigne un commentaire de l'humain sur l'issue ; les entrées humaines de l'historique ne sont jamais évincées.

## Références

- **REF-001** : [ADR-0121 - Cycle OpenSpec rattaché aux phases, spec validée avant l'ADR, archivage dans la livraison](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md) — complète
- **REF-002** : [ADR-0125 - Éligibilité CDAE-IA calculée par Laya en Initialization](0125-eligibilite-cdae-ia-calculee-par-laya-en-initialization.md) — dépend de
- **REF-003** : [ADR-0123 - Impacts de sécurité identifiés en amont par un script combiné à Laya](0123-impacts-securite-identifies-par-script-combine-a-laya.md) — dépend de
- **REF-004** : [ADR-0071 - Moteur de mesure Laya générique dans la skill, règles paramétrées par contrat](0071-moteur-de-mesure-laya-generique-dans-la-skill.md) — dépend de
- **REF-005** : [ADR-0131 - Gates d'Inception sous `poc` et `express`, contrôle final toujours produit](0131-gates-dinception-sous-poc-et-express-et-controle-final-toujours-produit.md) — dépend de
- **REF-006** : [ADR-0116 - Architecture d'entreprise TOGAF légère par client, chargée à la demande](0116-architecture-entreprise-togaf-legere-par-client-chargee-a-la-demande.md) — dépend de
- **REF-007** : [ADR-0122 - Registre besoins / exigences, couverture de la solution, matrice de traçabilité et checklist par couverture](0122-registre-besoins-exigences-couverture-de-la-solution-et-matrice-de-tracabilite.md) — dépend de
