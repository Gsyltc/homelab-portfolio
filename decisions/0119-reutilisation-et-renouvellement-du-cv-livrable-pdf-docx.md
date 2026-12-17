---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-17"
supersedes: ""
superseded_by: ""
---

# Réutilisation et renouvellement du CV livrable (PDF ou DOCX), gabarit `cv-entretien` par défaut

## Status

Accepted

## Date de création

2026-12-17

## Contexte

- **Problème** : chaque demande d'export régénère le CV livrable, même sans donnée nouvelle, et les anciens livrables s'accumulent dans `cv/`.
- **Technique** : le livrable est un DOCX nommé `<YYYY-mm-dd>-<nom>-<type-gabarit>.docx` ([ADR-0035](0035-nommage-date-unifie-archivage-derniere-analyse-cv.md)). Le PDF n'existe pas ; le Markdown n'est produit que sur demande explicite.
- **Technique** : la skill `cv-generation` interdit d'écraser ou de supprimer un livrable antérieur.
- **Technique** : un CV porte des dates (`present`) et des durées en mois qui vieillissent sans que le YAML change.
- **Technique** : le répertoire des gabarits contient `cv-entretien.docx`, `cv-long.docx` et `cv-desjardins.docx` ; la skill attend encore `cv-court.docx` et `format-client-<client>.docx`.
- **Métier** : par défaut, le CV est celui des entretiens ; un export récent et à jour est réutilisé.
- **Organisation / humain** : le protocole de gouvernance interdit toute action à impact sans validation humaine explicite.
- **Tension** : moins de régénérations ⇄ livrable toujours à jour.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Pas de régénération sans raison | must |
| CRI-002 | Le livrable remis est à jour (dates, mois, données) | must |
| CRI-003 | Pas d'accumulation de livrables dans `cv/` | should |
| CRI-004 | La traçabilité des données est conservée (YAML et Markdown archivés) | should |

## Décision

Le stage `export-cv` ([ADR-0118](0118-separation-acquisition-et-production-des-cv-stage-export-cv.md)) réutilise un livrable récent et à jour, sinon le remplace.

1. **Formats** : DOCX ou PDF. Le PDF est obtenu par conversion du DOCX rempli, jamais d'un gabarit PDF. Le Markdown reste produit sur demande explicite seulement, sans gabarit.
2. **Gabarit par défaut** : `cv-entretien.docx`, quand l'humain ne précise ni thème ni gabarit. Types de gabarits : `cv-entretien` (défaut), `cv-long`, `cv-<client>` (ex. `cv-desjardins`). `cv-court` et `format-client-<client>` disparaissent de la skill.
3. **Réutilisation** : un livrable du **même format et du même gabarit** est réutilisé sans écriture si les deux conditions tiennent :
   - son âge est d'au plus 7 jours (préfixe `<YYYY-mm-dd>` du nom) ;
   - `date_derniere_modification` du YAML courant n'est pas postérieure à la date du livrable.
4. **Renouvellement** : sinon, produire un nouveau livrable avec les dates et durées **recalculées au rendu** à la date du jour : périodes `present`, durées en mois des expériences, `mois_experience` et `derniere_utilisation` des compétences. Le YAML n'est pas modifié.
5. **Suppression** : après production et vérification du nouveau livrable, supprimer l'ancien livrable **du même format et du même gabarit**. Les YAML et fiches Markdown ne sont jamais supprimés : ils suivent l'archivage de l'acquisition et de la mise à jour des données ([ADR-0035](0035-nommage-date-unifie-archivage-derniere-analyse-cv.md)).
6. **Aucune gate** : la demande d'export de l'humain vaut validation de l'écriture et de la suppression du livrable remplacé (invariant « aucune action à impact sans validation humaine explicite »). L'export est journalisé sur l'issue : réutilisé ou régénéré, format, gabarit, fichier supprimé.
7. **Conversion PDF absente ou en échec** : arrêt avec demande à l'humain, sans repli.

## Conséquences

### Positives

- **POS-001** : un export répété dans la semaine ne régénère rien.
- **POS-002** : les dates et durées d'un livrable régénéré sont celles du jour, sans réécrire le YAML.
- **POS-003** : `cv/` ne garde qu'un livrable par format et gabarit.
- **POS-004** : `cv-entretien` est le défaut explicite ; plus de question sur le gabarit.

### Négatives

- **NEG-001** : suppression irréversible de l'ancien livrable, sans gate.
  - Mitigation : suppression après vérification du nouveau fichier ; la demande de l'humain vaut validation et est journalisée ; les YAML et fiches restent archivés.
- **NEG-002** : l'historique des livrables est perdu.
  - Mitigation : un livrable se régénère depuis le YAML courant ou un YAML archivé.
- **NEG-003** : la fraîcheur se mesure à la date du YAML, pas au contenu.
  - Mitigation : toute modification de données écrit un nouveau YAML daté ([ADR-0118](0118-separation-acquisition-et-production-des-cv-stage-export-cv.md)).
- **NEG-004** : la conversion PDF dépend de LibreOffice sur le poste d'exécution.
  - Mitigation : échec explicite sans repli ; version de l'outil consignée sur l'issue.
- **NEG-005** : le seuil d'une semaine est une valeur fixe.
  - Mitigation : le seuil est une constante nommée, modifiable par amendement.

## Alternatives étudiées

### ALT-001 - Statu quo : régénérer à chaque demande et tout conserver

Référence de la comparaison.

**Raison du rejet** : régénérations inutiles, accumulation de livrables, pas de recalcul des durées.

### ALT-002 - Réutiliser toujours le dernier livrable, sans limite d'âge

**Raison du rejet** : un livrable ancien garde des durées et des dates périmées.

### ALT-003 - Régénérer toujours et archiver les anciens livrables dans `archives/`

**Raison du rejet** : l'accumulation se déplace dans `archives/` et l'humain n'a pas demandé cet historique.

<!-- Notes par rapport à ALT-001 (référence, 0 partout), multipliées par le poids. -->

| Critère | Poids | ALT-002 | ALT-003 | Retenue |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | +3 | 0 | +3 |
| CRI-002 | 3 | −3 | 0 | +3 |
| CRI-003 | 2 | +2 | 0 | +2 |
| CRI-004 | 2 | 0 | +2 | −2 |
| **Total** | | **+2** | **+2** | **+6** |

## Notes d'implémentation

- **IMP-001** : skill `cv-generation` : formats (DOCX, PDF par conversion, Markdown sur demande), types de gabarits réels, gabarit par défaut, règle de réutilisation, recalcul au rendu, suppression après vérification, garde-fou « Versionnage » réécrit pour les livrables (la règle des YAML et fiches ne change pas).
- **IMP-002** : fiche `export-cv.md` : étapes (choix du format et du gabarit, test de réutilisation, production, vérification, suppression de l'ancien, retour), sans gate.
- **IMP-003** : conversion PDF : LibreOffice en mode sans interface, profil temporaire, arguments fixes, durée bornée, sans macro ni réseau ; sortie vérifiée (fichier non vide, texte extractible).
- **IMP-004** [sécurité] : suppression limitée au répertoire `cv/` du collaborateur, au fichier exact du même format et gabarit ; chemin canonique, aucun lien symbolique suivi ; jamais d'effacement avant la vérification du nouveau livrable.
- **IMP-005** : recalcul au rendu : règle de calcul des durées et des mois commune avec `cv-analyse` (une seule définition dans la skill, l'autre renvoie).
- **IMP-006** : `README.md` du workflow et `conductor.md` : format par défaut et gabarit par défaut alignés.
- **IMP-007** : `python3 scripts/adr_index.py add 0119`, compléter l'entrée, `check` ; entrée `CHANGELOG`.

## Historique des amendements

## Références

- **REF-001** : [ADR-0035 - Nommage daté unifié et archivage de la dernière analyse CV](0035-nommage-date-unifie-archivage-derniere-analyse-cv.md)
- **REF-002** : [ADR-0040 - Aucune note de génération dans les livrables](0040-aucune-note-de-generation-dans-les-livrables.md)
- **REF-003** : [ADR-0118 - Séparation de l'acquisition et de la production des CV](0118-separation-acquisition-et-production-des-cv-stage-export-cv.md)
