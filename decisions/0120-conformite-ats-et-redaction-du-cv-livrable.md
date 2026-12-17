---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-17"
supersedes: ""
superseded_by: ""
---

# Conformité ATS et rédaction du CV livrable, contrôle par script

## Status

Accepted

## Date de création

2026-12-17

## Contexte

- **Problème** : un CV livrable doit être lu correctement par les systèmes de suivi des candidatures (ATS) pour obtenir un meilleur score ; rien ne le vérifie aujourd'hui.
- **Technique** : inspection des gabarits du répertoire (2026-12-17). `cv-entretien.docx` n'a ni tableau, ni image, ni zone de texte, ni en-tête, ni pied de page, et une seule colonne. `cv-long.docx` et `cv-desjardins.docx` ont des tableaux, des images, des zones de texte, des en-têtes et des pieds de page.
- **Technique** : les titres de `cv-entretien.docx` sont mis en forme à la main ; seul le style « List Bullet » est utilisé.
- **Technique** : les guides publics (Canva, Microsoft Word, Enhancv) recommandent une mise en page simple, sans tableaux à plusieurs colonnes ni graphiques ni polices stylisées, des sections standard, des dates cohérentes, un fichier PDF ou DOCX de moins de 2 Mo.
- **Technique** : aucun dictionnaire français n'est installé sur la machine d'exécution (`aspell` sans dictionnaire `fr`) ; `python-docx` et `pdftotext` sont disponibles.
- **Métier** : le gabarit `cv-desjardins.docx` est un format client imposé.
- **Organisation / humain** : un outil en ligne de vérification enverrait des données personnelles à un tiers.
- **Tension** : conformité stricte aux ATS ⇄ gabarits clients imposés.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | La conformité ATS est vérifiable de façon répétable | must |
| CRI-002 | Aucune donnée personnelle n'est transmise à un tiers | must |
| CRI-003 | Les gabarits clients imposés restent utilisables | should |
| CRI-004 | La qualité rédactionnelle (paragraphes, phrases, vocabulaire, orthographe) est contrôlée | should |

## Décision

Le stage `export-cv` ([ADR-0118](0118-separation-acquisition-et-production-des-cv-stage-export-cv.md)) contrôle chaque livrable avec un **script local** et applique des **règles de rédaction**.

1. **Script de vérification ATS** dans `scripts/`, sans réseau, appelé par le Gestionnaire CV après production et avant la remise. Il lit le DOCX ou le PDF produit et rend un verdict par règle :
   - aucun tableau, image, zone de texte, en-tête ni pied de page portant du contenu, une seule colonne ;
   - intitulés de section standard, présents et dans l'ordre du gabarit ;
   - styles de titre Word utilisés pour les titres de section et le rôle des expériences ;
   - langue du document `fr-FR`, propriétés du document vides ;
   - PDF avec texte extractible (pas d'image de page), taille d'au plus 2 Mo ;
   - format de dates uniforme, aucun jeton `{{…}}` résiduel ;
   - règles mécaniques de rédaction (point 4).
2. **Niveau de contrôle** : `cv-entretien` est déclaré conforme ATS, donc **bloquant** : une non-conformité arrête l'export. Les autres gabarits (`cv-long`, `cv-<client>`) produisent un **avertissement** consigné dans le retour, avec le motif.
3. **Exigences du gabarit** : styles Titre, Titre 1 et Titre 2 appliqués avec l'apparence actuelle, langue `fr-FR`, propriétés vides (aucune note de génération, [ADR-0040](0040-aucune-note-de-generation-dans-les-livrables.md)). Le gabarit est fourni par l'humain ; la skill liste ces exigences.
4. **Règles de rédaction** du livrable (reformulation seulement : jamais un fait, un chiffre ou un résultat absent du YAML) :
   - profil professionnel en 3 à 5 phrases ; une idée par phrase ;
   - phrases courtes à la voix active, puces commençant par un verbe d'action au même temps, sans première personne, sans même verbe d'ouverture sur des puces voisines ;
   - registre soutenu et précis, intitulés standard des technologies et des méthodes, abréviations développées à la première occurrence ;
   - orthographe, accents, ponctuation et espaces corrects ;
   - quantification seulement avec les chiffres présents dans les données.
5. **Orthographe** : relecture par le Gestionnaire CV avant la remise, car le script ne dispose pas de dictionnaire. Le script contrôle seulement les règles mécaniques : longueur des puces (au plus 200 caractères), première personne, répétition de l'ouverture des puces, espaces doubles, langue, format des dates.
6. **Hors périmètre** : adapter le contenu aux mots-clés d'un appel d'offres (adaptation au mandat, [ADR-0032](0032-adaptation-cv-selon-mandat-apres-scoring.md)).

## Conséquences

### Positives

- **POS-001** : le CV par défaut est conforme ATS et vérifié à chaque export.
- **POS-002** : le contrôle est local, répétable et testé ; aucune donnée ne sort.
- **POS-003** : les gabarits clients restent utilisables, avec un avertissement visible.
- **POS-004** : les règles de rédaction sont écrites une fois dans la skill.

### Négatives

- **NEG-001** : le score réel d'un ATS donné n'est pas garanti ; le script applique des règles issues de guides publics.
  - Mitigation : règles listées et versionnées dans le script ; amendement quand un guide change.
- **NEG-002** : le script ne vérifie pas l'orthographe.
  - Mitigation : relecture du Gestionnaire CV ; dictionnaire français installable plus tard, sans changer la décision.
- **NEG-003** : `cv-long` et `cv-desjardins` restent non conformes ATS.
  - Mitigation : avertissement avec motif ; l'humain peut fournir un gabarit conforme.
- **NEG-004** : un gabarit sans styles de titre fait échouer l'export de `cv-entretien`.
  - Mitigation : exigence documentée dans la skill ; message d'échec indiquant la règle et le correctif.
- **NEG-005** : dépendances externes : `python-docx` et `pdftotext`.
  - Mitigation : absence d'un outil = échec explicite, jamais un contrôle passé sous silence.
- **NEG-006** : seuils (200 caractères par puce, 2 Mo, 3 à 5 phrases) arbitraires.
  - Mitigation : constantes nommées, modifiables par amendement.

## Alternatives étudiées

### ALT-001 - Règles ATS purement textuelles dans la skill, sans script

Référence de la comparaison.

**Raison du rejet** : aucun contrôle répétable ; l'agent peut livrer un CV non conforme sans le savoir.

### ALT-002 - Outil en ligne de vérification de CV

**Raison du rejet** : le CV d'un collaborateur est transmis à un tiers.

### ALT-003 - Contrôle bloquant pour tous les gabarits

**Raison du rejet** : `cv-desjardins` est imposé par le client et ne peut pas devenir conforme.

<!-- Notes par rapport à ALT-001 (référence, 0 partout), multipliées par le poids. -->

| Critère | Poids | ALT-002 | ALT-003 | Retenue |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | +3 | +3 | +3 |
| CRI-002 | 3 | −3 | 0 | 0 |
| CRI-003 | 2 | 0 | −2 | 0 |
| CRI-004 | 2 | +2 | 0 | +2 |
| **Total** | | **+2** | **+1** | **+5** |

## Notes d'implémentation

- **IMP-001** : script `scripts/ats_check.py` : entrée un fichier DOCX ou PDF et le gabarit ; sortie texte ou JSON ; code de sortie non nul si une règle bloquante échoue ; tests dans `scripts/tests/test_ats_check.py` (un cas par règle, DOCX de test construits par `python-docx`).
- **IMP-002** : skill `cv-generation` : section « Conformité ATS » (niveau par gabarit, exigences du gabarit) et section « Rédaction du CV livrable » ; étape de contrôle ajoutée à la procédure ; fiche `export-cv.md` appelle le script après la production.
- **IMP-003** : retour du stage : verdict ATS par règle, avertissements, résultat de la relecture orthographique ; journalisé sur l'issue.
- **IMP-004** [sécurité] : le script ne fait aucun accès réseau et n'exécute aucun contenu du document ; chemin canonique sous `${ROOT_DIRECTORY}`, taille bornée avant lecture, archive DOCX lue sans extraction sur disque, `pdftotext` appelé sans shell, avec délai borné. Tests : fichier trop gros, archive invalide, chemin hors racine.
- **IMP-005** : mise à jour de `cv-entretien.docx` (styles de titre, langue `fr-FR`, propriétés vides) par l'humain, dans `${ROOT_DIRECTORY}/gabarits/cv/`, avant le premier export bloquant.
- **IMP-006** : `python3 scripts/adr_index.py add 0120`, compléter l'entrée, `check` ; entrée `CHANGELOG`.

## Historique des amendements

2026-12-17 : précisions à l'implémentation. La langue contrôlée est la langue effective de chaque segment de texte (run, style du paragraphe, valeur par défaut), non la seule valeur par défaut du document. Les propriétés du document sont vidées par l'agent sur la copie de travail avant remise ; elles ne sont plus une exigence du gabarit (décision 3 et IMP-005).

2026-12-17 : la langue `fr-FR` est appliquée par l'agent à chaque segment de texte de la copie de travail, comme les propriétés ; elle n'est plus une exigence du gabarit. Seuls les styles Titre 1 et Titre 2 restent une exigence du gabarit (décision 3 et IMP-005). Le contrôle de langue du script s'applique toujours au fichier remis.

2026-12-17 : la règle « ouverture des puces » du script s'applique aux puces de la section Expérience, mandat par mandat (verbes d'action) ; les listes de certifications en sont exclues (essai de production : plusieurs certifications commencent par « AWS »). La longueur des puces reste contrôlée partout.

2026-12-17 : deux règles de mise en forme ajoutées, appliquées par l'agent et contrôlées par le script. (1) Le texte courant est justifié (tous les paragraphes après le premier titre de section, hors titres). (2) Un mandat qui porte des projets et des responsabilités a deux sous-paragraphes en style Titre 3 : « Projets », puis « Responsabilités, réalisations et biens livrables » ; un seul des deux ensembles ne donne aucun sous-titre. Même niveau de contrôle que les autres règles (bloquant pour `cv-entretien`).

2026-12-17 : le second sous-titre est « Responsabilités et réalisations » (et non « Responsabilités, réalisations et biens livrables »). Les deux sous-titres sont aussi portés par le gabarit `cv-entretien.docx`.

## Références

- **REF-001** : [ADR-0032 - Adaptation du CV selon le mandat après scoring](0032-adaptation-cv-selon-mandat-apres-scoring.md)
- **REF-002** : [ADR-0040 - Aucune note de génération dans les livrables](0040-aucune-note-de-generation-dans-les-livrables.md)
- **REF-003** : [ADR-0118 - Séparation de l'acquisition et de la production des CV](0118-separation-acquisition-et-production-des-cv-stage-export-cv.md)
- **REF-004** : [Canva, Comment faire un CV ATS](https://www.canva.com/fr_fr/decouvrir/comment-faire-un-cv-ats/)
- **REF-005** : [Enhancv, Vérificateur de CV ATS](https://enhancv.com/fr/cv-checker/)
- **REF-006** : [Microsoft Word, Modèles compatibles avec ATS](https://word.cloud.microsoft/create/fr/ats-templates/)
