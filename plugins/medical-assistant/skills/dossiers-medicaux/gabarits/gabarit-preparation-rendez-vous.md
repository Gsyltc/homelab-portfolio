<!--
Gabarit de PRÉPARATION DE RENDEZ-VOUS MÉDICAL.
À utiliser pour tout document de préparation remis avant un rendez-vous (consultation, suivi, examen).
But : donner au clinicien (et au patient) une vue synthétique, actionnable et à jour.

Règles :
- Contenu consultatif : jamais de diagnostic définitif. Avertissement consultatif visible (en-tête + pied de page).
- Données cliniques uniquement (pas de méta-commentaire de process). Aucune donnée inventée : marquer `[incertain]` ou lister en « Questions ouvertes ».
- Source de vérité = `synthese.md` du patient (et synthèses dédiées : laboratoire/synthese-bilans.md, examens/synthese-examens.md, suivi-morphologie). Ne pas recopier tout le dossier.
- La section « Médicaments en cours » est OBLIGATOIRE (tableau). Reprendre les médicaments actifs depuis `synthese.md` (nom, dose/schéma, remarque pertinente : surveillance, interaction, prudence).
- Garder le document court (1–3 pages). Points de vigilance et questions concrètes > prose.
- Export PDF par défaut (nom suggéré : preparation-rdv-<medecin-ou-objet>-<date>.pdf). `.docx` uniquement sur demande explicite.
- Après génération : déléguer le dépôt au `Rédacteur Docs privé` du patient (issue assignée, destination **répertoire privé du patient** dans `Docs` → dossier `Suivi médical`, visibilité privée), sans donnée de santé en clair dans le commentaire public.
-->

# Préparation du rendez-vous — [Médecin / objet du rendez-vous]

| Champ | Valeur |
| --- | --- |
| **ID rendez-vous** | [id, si connu] |
| **Date / heure** | [AAAA-MM-JJ, HHhMM – HHhMM (TZ)] |
| **Lieu** | [lieu ou « non précisé »] |
| **Médecin / service** | [nom, spécialité, établissement] |
| **Patiente / Patient** | [Prénom NOM, âge, taille / poids (date de mesure)] |

> ⚕️ **Consultatif — validation médicale requise.** Document de préparation (non un diagnostic). À valider par un professionnel de santé.

## Contexte à jour

<!-- 3–6 puces maximum. Résumer l'essentiel pertinent pour CE rendez-vous : pathologies actives, traitements structurants récents, événements récents. Renvois vers suivi.md si pathologie déclarée. -->

- [Problème actif clé + statut actuel]
- [Traitement structurant / changement récent]
- [Élément de contexte pertinent (allergie/intolérance, antécédent majeur)]

## Motif probable / objectif du rendez-vous

<!-- Motif déclaré ou probable (marquer [incertain] si déduit). Rappeler le contexte immédiat du motif. -->

[Motif probable : …]

- [Symptôme / évolution / point à vérifier]
- [Traitement en cours lié au motif + depuis quand / tolérance]
- [Examens déjà faits / demandés / à prévoir (avec fenêtre de temps si utile)]

## Médicaments en cours (d'après la synthèse du dossier)

<!-- OBLIGATOIRE. Reprendre les médicaments actifs de synthese.md. Une ligne par médicament. « Remarque » = surveillance, interaction, effet utile au rendez-vous (pas de posologie inventée). -->

| Médicament | Dose / schéma | Remarque |
| --- | --- | --- |
| [générique (marque)] | [dose, fréquence] | [surveillance / interaction / point de vigilance] |
|  |  |  |

<!-- Si un traitement est en pause, l'indiquer sous le tableau (une ligne), sans le mélanger aux actifs. -->
<!-- En pause : [médicament (motif/pause)]. -->

## Points à aborder

<!-- 3–8 points concrets, actionnables, spécifiques à ce rendez-vous. Prioriser sécurité, interactions, décisions à prendre. -->

1. [Point à aborder / décision attendue]
2. [Point à aborder]
3. [Point à aborder]

## Questions ouvertes

<!-- OBLIGATOIRE. Lacunes ou incertitudes à lever pendant le rendez-vous. -->

- [Question / donnée manquante]
- [Question / donnée manquante]

---
⚕️ Consultatif — validation médicale requise. — Source : `synthese.md` — Export : [AAAA-MM-JJ_hh-mm]
