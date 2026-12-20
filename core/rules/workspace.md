# Règles — couche `workspace`

Règles valables pour **tout le workspace**, chargées au démarrage de chaque workflow. Couche de plus forte précédence. Toute règle ajoutée ici passe par un **contrôle sécurité systématique** du Reviewer de sécurité à l'admission (voir « Règles & boucle d'apprentissage »).

Ces règles reprennent les **invariants non négociables** déjà en vigueur (elles ne peuvent pas être affaiblies par une couche inférieure ni par un override) :

- **RULE-WS-001** — Toute modification d'architecture passe par le contrôle sécurité indépendant du Reviewer de sécurité, obligatoire et non substituable, avant la validation humaine.
  - _portée_ : workspace · _origine_ : core-workflow.md, HOM-520 · _ajoutée le_ : 2026-09-02 · _modifiée le_ : 2026-12-19
- **RULE-WS-002** — Chaque décision structurante est tracée dans un ADR ; aucune décision acceptée sans validation humaine.
  - _portée_ : workspace · _origine_ : core-workflow.md · _ajoutée le_ : 2026-09-02
- **RULE-WS-003** — La piste d'audit vit sur l'issue de la plateforme ; on ajoute des commentaires, on n'écrase jamais l'historique.
  - _portée_ : workspace · _origine_ : core-workflow.md · _ajoutée le_ : 2026-09-02 · _modifiée le_ : 2026-12-20
- **RULE-WS-004** — Chaque choix est validé / rejeté / commenté séparément (validation humaine granulaire) ; rien n'avance sur un élément non validé.
  - _portée_ : workspace · _origine_ : core-workflow.md · _ajoutée le_ : 2026-09-02
- **RULE-WS-005** — Information requise manquante → demander à l'humain et attendre ; ne jamais supposer.
  - _portée_ : workspace · _origine_ : core-workflow.md · _ajoutée le_ : 2026-09-02

> Les nouvelles règles apprises de portée `workspace` sont ajoutées ci-dessous, après confirmation humaine **et** contrôle sécurité.

## Documentation finale

- **RULE-WS-006** — **OBLIGATOIRE.** Dans toute documentation finale livrée, aucun nom d'agent, aucune mention de skill et aucun nom de fichier ne doit apparaître. En conséquence :
  - **Liens internes** : un lien Markdown vers un autre document utilise le **titre du document** (son titre H2) comme libellé, jamais le nom de fichier. Ex. : un lien vers `11-securite.md` s'affiche `Sécurité`.
  - **Noms de responsables** : lorsqu'un nom doit être renseigné, indiquer le **nom réel du responsable du projet** tel que défini dans les Arrimages (matrice RACI, colonne « Nom »), jamais un placeholder ni un nom d'agent.
  - _portée_ : workspace · _origine_ : demande workspace multica.gaston (chat) · _ajoutée le_ : 2026-09-10

- **RULE-WS-007** — **OBLIGATOIRE.** Tout document livrable suit le style concis défini dans `core/common/protocols/document-style.md`. En résumé :
  - **Strictement nécessaire** : information utile uniquement, sans remplissage ni reformulation.
  - **Puces à plusieurs niveaux** plutôt que prose, quand c'est pertinent.
  - **Texte aéré** : paragraphes courts, lignes vides, un sujet par section.
  - **Tableaux** : ceux imposés par un gabarit sont **toujours utilisés** ; hors gabarit, seulement pour une structure comparative, cellules télégraphiques.
  - **Précision** : chiffres, noms et décisions explicites ; un terme défini une fois, puis renvoyé.
  - **Concision sans perte** : aucun risque, norme ou décision structurante omis.
  - _portée_ : workspace · _origine_ : HOM-282 · _ajoutée le_ : 2026-11-06
