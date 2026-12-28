# Protocole de plateforme : Multica

- La fiche de changement est déposée en pièce jointe de l'issue de la demande. Le commentaire se limite à la référencer et à demander la validation de la fiche.
- La validation de l'ADR se demande de la même façon (fichier du répertoire de travail, non encore commité).
- Les validations humaines sont recueillies en commentaire de l'issue. Sans réponse explicite, l'issue reste en attente de décision.
- Les agents déployés se re-synchronisent après toute modification d'une fiche d'agent (protocole `plateforme.md` du workflow concerné, s'il existe).
- Contrôle final : les deux revues sont déléguées aux agents Reviewer de cohérence et Reviewer de sécurité du workflow par mention valide, UUID résolus par `multica agent list --output json`. Le rapport du script est joint à l'issue ; chaque reviewer joint son verdict et clôt sa tâche.
- Découpage par ADR : une sous-issue par ADR (`--parent <issue de la demande>`), une vague par `--stage N`, statut `todo`. La vague suivante démarre quand toutes les sous-issues de la précédente sont `done`, donc après leurs merges. Le patch des changements déjà écrits est joint à l'issue de la demande.
