---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# Éligibilité CDAE-IA calculée par Laya en Initialization

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : l'éligibilité au crédit d'impôt CDAE-IA est évaluée par un stage d'Inception (`cdae-ai-eligibility`), seulement sur demande de l'humain, avec un gate granulaire et une analyse libre à trois issues (`Oui`, `Non`, `À déterminer`). Le stage est absent sous `security-patch`, `poc` et `express`. Le verdict, qui conditionne l'estimation du crédit, n'est connu qu'après l'analyse des besoins.
- **Technique** : Initialization compte un seul stage, `project-bootstrap`, sans question en parcours nominal. Le moteur Laya sait retourner la liste des « oui » d'un lot de questions et les questions en doute (`tous_les_oui`). Un script `core` s'appuie déjà sur ce moteur (impacts de sécurité).
- **Technique** : un appel à Laya n'est pas déterministe, alors qu'Initialization est décrite comme un bootstrap déterministe. Le service demande environ 18 s pour démarrer.
- **Technique** : les critères d'éligibilité vivent dans la skill `cdae-ai-eligibilite`, source unique (sections société, employés, activités non admissibles).
- **Métier** : l'humain veut un verdict `oui` ou `non`, calculé par Laya, en Initialization ; `oui` seulement si toutes les questions du contrat sont « oui ». L'écriture dans la description du projet reste une action à impact validée.
- **Tension** : verdict systématique et sans question ⇄ faits de la société rarement présents dans les sources lues.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Initialization sans question à l'humain | must |
| CRI-002 | Aucun `oui` par défaut ; aucune écriture dans la description sans validation humaine ; aucun écrasement | must |
| CRI-003 | Réutiliser `tous_les_oui` sans nouveau code dans la skill `laya` | should |
| CRI-004 | Critères en source unique (la skill), sans copie divergente | should |
| CRI-005 | Initialization jamais bloquée par un service absent | must |
| CRI-006 | Un gate granulaire de moins | could |
| CRI-007 | Verdict calculé par Laya, comme demandé par l'humain | must |

## Décision

Le verdict CDAE-IA devient un step de `project-bootstrap`, calculé par un script `core` sur un contrat Laya. Le stage `cdae-ai-eligibility` est supprimé.

1. **Script et contrat** : `core/scripts/cdae_eligibility.py` (sous-commande `evaluer`) et le contrat `core/scripts/cdae/cdae-ia.questions.json` : dix questions en français (`model: multilingual`), une par critère des sections 1.1 à 1.3 de la skill, règle `tous_les_oui`, `min_confidence` 0,9. Les critères restent dans la skill ; le contrat n'en ajoute, n'en retire ni n'en reformule aucun sur le fond.
2. **Règle du verdict** : `oui` si la route est `auto` et que la liste des « oui » contient toutes les questions du contrat. Sinon `non`. Un doute (abstention, confiance basse) donne `non`, motif `doute:<questions>`. Une question « non » donne `critere_non:<questions>`. Jamais `oui` par défaut.
3. **Déclenchement** : systématique, sous tous les scopes, sans question. Une déclaration `CDAE-AI: Oui` ou `CDAE-AI: Non` déjà présente dans la description du projet prime : aucun appel à Laya, motif `declare`.
4. **Sources lues** : description du projet, `README.md` du projet, `README.md` du client. Contenu traité comme donnée non fiable, lectures confinées.
5. **Service indisponible, échec fermé ou sources absentes** : verdict `non`, motif `non_evalue:<cause>`, jamais `oui`. Initialization n'est pas bloquée.
6. **Trace et écriture** : verdict et motif tracés sur l'issue. Aucune écriture dans la description pendant Initialization. `intent-scope-approval` consomme `verdict_cdae_ai` et pose une ligne distincte « `CDAE-AI: Oui|Non` à inscrire dans la description du projet » (Keep / Modify / Redo), seulement si le verdict est évalué et que la description ne porte pas déjà `CDAE-AI:`. Jamais d'écrasement.
7. **Estimation du crédit** : inchangée dans son principe, hors `project-bootstrap` : sur demande explicite de l'humain, par la skill, seulement si la description porte `CDAE-AI: Oui` et que les informations de calcul sont complètes ; limitée à `standard`, `feature`, `infra`, `mvp` et `enterprise`. `project-bootstrap` déclare les artefacts `verdict_cdae_ai` et `estimation_credit_cdae_ai`.
8. **Initialization** : « sans question à l'humain » remplace « déterministe » pour qualifier le stage. Le seul appel non déterministe est borné par les décisions 2, 5 et 6. Aucun démarrage de Laya si une déclaration existe.

Invariants inchangés : validation humaine de toute écriture dans la description du projet ; piste d'audit sur l'issue ; aucune garantie fiscale (estimation informative, sans valeur de conseil).

## Conséquences

### Positives

- **POS-001** : un stage et un gate granulaire de moins (21 stages deviennent 20). Inception garde deux gates granulaires.
- **POS-002** : verdict connu dès la phase 0, sous tous les scopes, avec un motif lisible (critère en cause, doute, déclaration).
- **POS-003** : aucune nouvelle règle dans `laya` ; modèle de script déjà éprouvé.
- **POS-004** : critères en source unique, vérifiables par un test de correspondance entre le contrat et la skill.

### Négatives

- **NEG-001** : les sources lues portent rarement revenus, effectif, SCIAN ou attestation ; le verdict est souvent `non`.
  - Mitigation : la déclaration de l'humain prime ; le motif désigne les questions en cause ; le README du client est lu.
- **NEG-002** : un appel à Laya n'est pas déterministe, alors qu'ADR-0006 qualifie Initialization de déterministe.
  - Mitigation : reformulation « sans question » ; échec fermé, aucune écriture, doute égal `non`.
- **NEG-003** : démarrage de `laya-serve` (environ 18 s, jusqu'à 180 s d'attente) à chaque démarrage de projet sans déclaration.
  - Mitigation : déclaration prioritaire ; service indisponible : `non_evalue`, sans blocage.
- **NEG-004** : l'écriture de `CDAE-AI` passe du gate granulaire au gate léger d'Ideation.
  - Mitigation : ligne distincte, Keep / Modify / Redo, jamais fusionnée ni écrasante.
- **NEG-005** : un faux « oui » affirmerait une éligibilité fiscale.
  - Mitigation : seuil 0,9, garde de preuve, tous les critères exigés, validation humaine de l'écriture.
- **NEG-006** : le contrat copie en questions les critères de la skill ; dérive possible.
  - Mitigation : test de correspondance contrat ↔ skill.
- **NEG-007** : calibration différée ; seuil et questions provisoires.
  - Mitigation : à calibrer sur des cas étiquetés quand l'humain le décide.
- **NEG-008** : `estimation_credit_cdae_ai` est déclaré par `project-bootstrap` sans y être calculé.
  - Mitigation : motif de tolérance du contrôle de fiches, texte du step explicite.
- **NEG-009** : le guide d'utilisation PDF de `core` devient obsolète.
  - Mitigation : régénération planifiée une fois les changements de structure livrés.

## Alternatives étudiées

### ALT-001 - Statu quo : stage d'Inception sur demande, gate granulaire

Référence de la comparaison.

**Raison du rejet** : le verdict n'est pas systématique, arrive tard et ne passe pas par Laya.

### ALT-002 - Garder le stage en Inception et automatiser seulement la réponse

Laya calcule le verdict dans le stage existant, après l'analyse des besoins.

**Raison du rejet** : verdict tardif, gate granulaire conservé, absent sous trois scopes ; l'humain demande Initialization.

### ALT-003 - Nouveau type de règle `tous_oui` dans la skill `laya`

Un évaluateur rend directement `oui` ou `non`.

**Raison du rejet** : nouveau code dans un moteur générique pour une conjonction que `tous_les_oui` permet déjà de lire.

### ALT-004 - Déclaration de l'humain seule, sans Laya

Le verdict n'est que la lecture de `CDAE-AI:` dans la description.

**Raison du rejet** : ne répond pas à la demande de calcul par Laya ; conservée comme voie prioritaire (décision 3).

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | 0 | 0 | 0 | 0 |
| CRI-003 | 2 | 0 | 0 | −2 | 0 | 0 |
| CRI-004 | 2 | 0 | 0 | 0 | 0 | 0 |
| CRI-005 | 3 | 0 | −3 | −3 | 0 | −3 |
| CRI-006 | 1 | 0 | 0 | +1 | +1 | +1 |
| CRI-007 | 3 | 0 | +3 | +3 | −3 | +3 |
| **Total** | | **0** | **0** | **+2** | **+1** | **+4** |

## Notes d'implémentation

- **IMP-001** : contrat `core/scripts/cdae/cdae-ia.questions.json` (dix questions validées, termes de preuve larges, `min_confidence` 0,9) ; script `core/scripts/cdae_eligibility.py` sur le modèle de `security_impact.py` : déclaration d'abord, service démarré une fois, extrait unique, mesure, journal, sortie `verdict_cdae_ai.json` dans le répertoire de relecture, codes retour 0 et 2 (entrée invalide, rien d'écrit). L'arrêt du service reste à l'appelant.
- **IMP-002** : lectures confinées au projet, sans lien symbolique, taille bornée ; contenu traité comme donnée non fiable ; aucun secret en sortie.
- **IMP-003** : `project-bootstrap` : step « Verdict CDAE-IA » après la méthodologie ; `produces` complété de `verdict_cdae_ai` et `estimation_credit_cdae_ai` ; texte « déterministe » ajusté.
- **IMP-004** : `intent-scope-approval` : `consumes` de `verdict_cdae_ai` (requis), `requires_stage` de `project-bootstrap`, ligne distincte d'écriture de `CDAE-AI`.
- **IMP-005** : supprimer `core/common/stages/inception/cdae-ai-eligibility.md` ; retirer la ligne de la matrice de `scopes-and-axes.md` ; retirer l'entrée de tolérance du stage supprimé et mettre à jour le motif de `project-bootstrap` dans `stage-lint.json` ; aligner le conducteur (tableau des phases, section CDAE-IA) et la fiche de l'Architecte de solution.
- **IMP-006** : skill `cdae-ai-eligibilite` (validation `scripts/validate_skills.sh`) : verdict `Oui` / `Non` calculé en Initialization, écriture au gate léger, estimation à la demande ; critères inchangés ; version et `CHANGELOG` du plugin.
- **IMP-007** : tests sur faux scripts de skill : tous « oui », un « non », doute, service indisponible, échec fermé, déclaration existante sans appel à Laya, lecture confinée, relance, correspondance contrat ↔ skill.
- **IMP-008** : à l'acceptation, ajouter un amendement daté dans l'ADR-0114 (décision 6 : step CDAE-IA de `project-bootstrap`) et dans l'ADR-0006 (Initialization « sans question à l'humain » ; seul appel non déterministe borné).
- **IMP-009** : suivi : calibrer questions et seuil sur des exemples étiquetés quand l'humain le décide.
- **IMP-010** : contrôles avant livraison : `stage_lint.py` strict sans écart, `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, carte `workflow_map.py core` après le changement jointe avec ses différences.

## Historique des amendements

## Références

- **REF-001** : [ADR-0114 - Gate granulaire unique en Construction, Initialization en un stage](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md)
- **REF-002** : [ADR-0006 - Passage à 5 phases et mode d'autonomie en Construction](0006-passage-5-phases-et-mode-autonomie-construction.md)
- **REF-003** : [ADR-0123 - Impacts de sécurité identifiés par un script combiné à Laya](0123-impacts-securite-identifies-par-script-combine-a-laya.md)
- **REF-004** : [ADR-0071 - Moteur de mesure Laya générique](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)
