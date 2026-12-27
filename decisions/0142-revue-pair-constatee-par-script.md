---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Part « revue pair » de la checklist constatée par script sur l'enregistrement du commentaire

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : la part +10 % « revue pair » de la checklist d'architecture ([ADR-0043](0043-checklist-architecture-avancement-en-pourcentage-bareme-80-10-10.md), barème 80/10/10) a un prédicat écrit en prose depuis l'amendement du 2026-12-26 (`architecture-checklist.md`, section 3) : pair humain distinct de l'humain qui accepte, annonce rédigée par un humain sur l'issue (même rapportée), élément et pair nommés, part à 0 en cas de doute, contrôle à nouveau à l'acceptation.
- **Problème** : chaque condition est jugée par le coordinateur, qui saisit ensuite le %. La distinction « pair ≠ acceptant » se fait sur des noms en texte libre. Une pondération qui dépend du jugement de l'agent qui saisit le % n'est pas un score reproductible.
- **Technique** : chaque condition est mesurable sur l'enregistrement du commentaire tel que la plateforme le rend : identifiant, type et identifiant de l'auteur (humain ou agent), contenu, humains mentionnés. L'élément appartient à la liste fixe des 15 éléments de la checklist (section 2).
- **Technique** : le modèle existe déjà : fichier d'état par issue sous `.a-valider/<issue>/`, empreinte, historique, écriture sous verrou, codes 0 / 1 / 2 ([ADR-0140](0140-scope-propose-par-classification-laya-avec-plancher.md), [ADR-0141](0141-overrides-d-axes-calcules-relever-seulement.md)).
- **Technique** : le sensor `checklist-progress` lit les % saisis dans le fichier d'état, sans les recalculer ([ADR-0048](0048-sensor-checklist-progress-gate-granulaire-construction.md)). Le calcul du barème est un travail séparé, qui lira la part produite ici.
- **Tension** : les scripts du harnais local ne lisent pas la plateforme. L'enregistrement est fourni par l'agent ; le script retire le jugement, pas la confiance dans l'export.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Les conditions « auteur humain », « pair distinct de l'acceptant » et « élément nommé » sont vérifiées par code, sur des identifiants | must |
| CRI-002 | Fail-closed : toute condition non établie, fichier absent ou modifié ⇒ part à 0 | must |
| CRI-003 | Le prédicat reste écrit une seule fois (protocole, section 3), jamais recopié dans une fiche | must |
| CRI-004 | L'agent ne recopie pas les faits : ils sont extraits de l'enregistrement du commentaire | must |
| CRI-005 | Aucun stage, gate, agent, sensor ni artefact déclaré ajouté | should |

## Décision

La part « revue pair » de chaque élément est **constatée** par `core/scripts/peer_review.py`, dans `<projet>/.a-valider/<issue>/revue_pair.json`. Le coordinateur ne saisit plus cette part : il la lit.

1. **Faits** : chaque sous-commande d'écriture prend `--annonce <fichier>`, l'enregistrement d'un commentaire exporté tel quel de la plateforme (JSON : identifiant, type d'auteur, identifiant d'auteur, contenu). Les humains mentionnés sont extraits du contenu par le script. Fichier hors du projet, lien symbolique, taille au-delà de la borne, champ manquant ou JSON invalide ⇒ code 2, rien d'écrit. La façon d'exporter un commentaire est décrite dans `plateforme.md`, seul fichier qui nomme la plateforme.
2. **`constater --projet P --issue I --element E --annonce F`** :
   - auteur de type agent ⇒ refus, code 2 ;
   - `E` hors de la liste fixe des 15 éléments ⇒ refus, code 2 ;
   - pair = l'humain mentionné s'il y en a un seul, sinon l'auteur ; plusieurs humains mentionnés ⇒ refus (pair ambigu), code 2 ;
   - pair identique à l'acceptant déjà enregistré pour `E` ⇒ part à 0, motif `pair_egal_acceptant`, entrée tracée ;
   - sinon part = 1, avec la référence du commentaire, l'identifiant du pair et l'empreinte de l'enregistrement.
3. **`accepter --projet P --issue I --element E --annonce F`** : enregistre l'identifiant de l'acceptant (auteur humain ; auteur agent ⇒ refus, code 2). Si cet identifiant est celui du pair, la part repasse à 0, motif `pair_egal_acceptant`, et l'entrée le trace. Le script ne calcule pas la part « acceptation humaine », qui reste donnée au gate unique de `consolidation-handoff`.
4. **`retirer --projet P --issue I --element E --annonce F`** : part à 0 sur annonce humaine (auteur agent ⇒ refus). C'est, avec la règle 3, la seule voie de 1 vers 0.
5. **`lire --projet P --issue I`** : rend, pour chacun des 15 éléments, `part` (0 ou 1), `pair`, `acceptant`, `reference` et `motif`. Fichier absent, illisible ou modifié (empreinte) ⇒ toutes les parts à 0, code 1. Jamais 1 par défaut.
6. **Intégrité** : écriture atomique sous verrou exclusif, seulement si l'empreinte du fichier est celle lue au départ ; sinon code 2. Chaque écriture ajoute une entrée à `historique` (action, élément, référence, empreinte de l'enregistrement, avant, après, motif) ; aucune entrée n'est évincée.
7. **Prose** : le protocole garde le prédicat (section 3) et renvoie au script pour le constat ; `consolidation-handoff` appelle `accepter` à chaque acceptation d'un élément.

| Annonce | Résultat |
| --- | --- |
| commentaire d'un agent | refusé, code 2 |
| humain, élément connu, sans mention | part 1, pair = auteur |
| humain, un humain mentionné | part 1, pair = humain mentionné |
| humain, plusieurs humains mentionnés | refusé (pair ambigu), code 2 |
| acceptation par le pair | part 0, tracé |
| fichier d'état absent ou modifié | `lire` : parts à 0, code 1 |

Hors périmètre : le calcul du barème 80/10/10, du % global et du gate ≥ 80 % (travail séparé, lecteur de `lire`). Invariants inchangés : aucun agent ne vaut pair, acceptation humaine seul chemin vers 100 %, sensors advisory, aucune note de méta-production dans le fichier d'état de la checklist.

## Conséquences

### Positives

- **POS-001** : « humain », « distinct de l'acceptant » et « élément nommé » sont vérifiés sur des identifiants, plus sur des noms.
- **POS-002** : la part est reproductible : même enregistrement, même résultat ; le calcul du barème lit une valeur calculée.
- **POS-003** : le prédicat reste écrit une seule fois ; le script l'applique.

### Négatives

- **NEG-001** : l'enregistrement est fourni par l'agent ; un export falsifié n'est pas détecté par le script.
  - Mitigation : la référence et l'empreinte de l'enregistrement sont tracées et citées dans la piste d'audit ; la revue de sécurité du contrôle final peut les recouper. Même limite que les ADR-0139 à 0141.
- **NEG-002** : une revue rapportée sans mention fait du rapporteur le pair ; s'il accepte aussi, la part tombe à 0.
  - Mitigation : voulu (fail-closed) ; le message de refus et la fiche invitent à mentionner le pair.
- **NEG-003** : un pair sans compte sur la plateforme n'est pas représentable.
  - Mitigation : le rapporteur humain devient le pair ; la règle de distinction s'applique à lui.
- **NEG-004** : l'empreinte est un hachage non clé ; elle détecte une écriture hors script, pas une falsification qui la recalcule.
  - Mitigation : l'historique est présenté au gate de `consolidation-handoff`.

## Alternatives étudiées

### ALT-001 - Statu quo : prédicat en prose, part saisie

Référence de la comparaison.

**Raison du rejet** : chaque condition dépend du jugement du coordinateur ; « pair ≠ acceptant » se compare sur des noms.

### ALT-002 - Fonction pure, sans état, appelée par le calcul du barème

**Raison du rejet** : le contrôle à l'acceptation et la trace de chaque changement de part passeraient dans un autre script ; écarté par l'humain.

### ALT-003 - Faits saisis en arguments par le coordinateur

**Raison du rejet** : le script vérifierait la forme d'identifiants recopiés, sans retirer la recopie ; écarté par l'humain.

### ALT-004 - Supprimer la part et réallouer à 90 / 10

**Raison du rejet** : écarté par l'humain lors de l'amendement d'ADR-0043 (la part est une revue par un pair humain).

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +2 | +3 | +3 |
| CRI-002 | 3 | 0 | +2 | +3 | +3 | +3 |
| CRI-003 | 3 | 0 | +3 | +3 | 0 | +3 |
| CRI-004 | 3 | 0 | +3 | 0 | +3 | +3 |
| CRI-005 | 1 | 0 | +1 | +1 | +1 | +1 |
| **Total** | | **0** | **+34** | **+25** | **+28** | **+37** |

## Notes d'implémentation

- **IMP-001** : `core/scripts/peer_review.py` : sous-commandes `constater`, `accepter`, `retirer`, `lire` (décisions 1 à 5), intégrité (décision 6) ; liste des 15 éléments tenue dans le script.
- **IMP-002** : tests `core/scripts/tests/test_peer_review.py` : auteur agent refusé, pair mentionné ou auteur, pair ambigu, élément inconnu, enregistrement invalide ou hors projet, pair = acceptant avant et après acceptation, retrait, fichier modifié ⇒ parts à 0, écriture concurrente refusée, liste des éléments recoupée avec la section 2 du protocole.
- **IMP-003** : `architecture-checklist.md` sections 3 (puce « Constat ») et 4 (point 2) : constat par le script, prédicat non recopié.
- **IMP-004** : `consolidation-handoff.md`, ligne « Acceptation de la checklist » : `accepter` à chaque acceptation d'un élément.
- **IMP-005** : `plateforme.md`, section de la plateforme : export de l'enregistrement d'un commentaire.
- **IMP-006** : `adr_index.py add 0142`, `check` ; entrées `CHANGELOG` et `CONTRIBUTING`.
- **IMP-007** : contrôles avant livraison : `workflow_check.py core`, `stage_lint`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, deux revues indépendantes (cohérence, sécurité).

## Historique des amendements

- **2026-12-27** — Précisions de l'implémentation, avant livraison ; décision inchangée :
  - décision 1 : l'export d'un fil (liste d'enregistrements) est accepté avec `--commentaire <identifiant>`, qui désigne le seul commentaire lu ; identifiant absent ou en double ⇒ code 2. Seules les mentions d'humains comptent ; une mention d'agent est ignorée ;
  - décision 6 : un fichier d'état qui dépasserait la borne de taille n'est pas écrit (code 2), pour ne jamais évincer d'entrée ; une part à 1 sans pair est un fichier invalide ;
  - décisions 1 et 2 (revue de sécurité) : une mention dans un texte cité (bloc de code, code en ligne, ligne de citation) ne désigne pas le pair ; les identifiants sont comparés sans casse ; un fichier d'état mal formé (types inattendus, part à 1 avec pair égal à l'acceptant) est invalide, et `lire` rend alors toutes les parts à 0, code 1, y compris sur un identifiant d'issue refusé ;
  - sous-commande `elements` : liste des 15 éléments et de leurs identifiants.

## Références

- **REF-001** : [ADR-0043 - Checklist d'architecture — avancement en pourcentage par élément (barème 80/10/10, suivi par section)](0043-checklist-architecture-avancement-en-pourcentage-bareme-80-10-10.md) — complète
- **REF-002** : [ADR-0048 - Sensor `checklist-progress` de catégorie `progress` attaché au gate granulaire de Construction](0048-sensor-checklist-progress-gate-granulaire-construction.md) — dépend de
- **REF-003** : [ADR-0141 - Overrides Depth / vérification calculés : relever seulement](0141-overrides-d-axes-calcules-relever-seulement.md) — dépend de
