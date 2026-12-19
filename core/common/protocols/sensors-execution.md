# Protocole — exécution des sensors : verdict `indisponible`, codes retour, hook d'écriture

**Source unique** de la manière dont s'exécutent les sensors et les verification gates de `core`, et de ce qu'un agent reporte quand un sensor ne peut pas s'exécuter. La convention d'invocation (`$CORE_HOME`) et le lancement au temps 4 sont dans [`stage-protocol.md`](stage-protocol.md). Les clauses SG-1..6 ont leur source unique dans [`governance-security.md`](governance-security.md) ; ce protocole n'en recopie aucune.

## Nature

- Un **manifeste** (`core/sensors/sensors/<id>.md`) fixe le contrat : périmètre de déclenchement, règles, sortie.
- Un **dispatcher Python** (`core/scripts/sensor.py`) l'exécute de façon déterministe : Python 3.9+, bibliothèque standard uniquement, un script par sensor.
- Tous les sensors et gates sont **advisory** : ils ne bloquent jamais la validation humaine et ne la remplacent pas. Un signal au vert ne vaut pas validation ; un signal en échec n'autorise aucun raccourci.
- Rendre un sensor **bloquant** est une décision structurante (ADR + contrôle sécurité). Par défaut, tout reste advisory.
- Les sensors ne portent, ne remplacent, ne conditionnent ni ne court-circuitent le contrôle sécurité systématique ni le plancher de sécurité des scopes (SG-3).

## Codes retour

| Code | Cas |
| --- | --- |
| 0 | Toujours, même en écart (`⚠️`) ou `⛔` : le rapport est advisory |
| 2 | Erreur d'usage de la commande |
| 1 | Seulement avec `--strict`, s'il y a un écart ou un `⛔` : usage CI uniquement |

`--format json` donne une sortie exploitable par un script.

## Verdict `⛔ indisponible`

Un sensor ou un gate **non exécuté** produit `⛔ indisponible`, tracé comme un écart, jamais comme un vert (SG-2). L'agent reprend le **motif donné par le script** et le reporte avec ce verdict, sans le réinterpréter.

Motifs :

- script du sensor absent ou invalide ;
- Python absent ;
- erreur d'exécution ;
- périmètre vide, ou fichier hors du périmètre `matches` ;
- manifeste sans `origine` ou `kind` invalide (SG-1) ;
- inclusion distante : signalée, jamais suivie (SG-4) ;
- commit source non traçable (SG-5). Le rapport porte `manifeste @ commit` ; la variable `SENSORS_SOURCE_COMMIT` surcharge le commit.

Un sensor non exécuté est toujours `indisponible`, jamais un silence ni une vérification en prose. L'absence d'un signal attendu est elle-même un écart.

## Hook d'écriture

Filet **déterministe** qui lance les sensors à chaque écriture de fichier, sans dépendre de la discipline manuelle du temps 4.

- **Entrée** : le JSON du harnais sur stdin, avec `tool_input.file_path`. Le point d'entrée (`core/sensors/hooks/post_write.py`) est agnostique du harnais et délègue à `sensor.py hook`.
- **Sensors lancés** : ceux de `fire_on: write` dont `matches` correspond, et ceux de `fire_on: gate` dont `write_matches` correspond.
- **Sortie** : toujours 0, signal advisory.
- **Options** : `--sensors a,b` restreint aux sensors déclarés par le stage actif ; `--audit-file <fichier>` ajoute le rapport à un fichier append-only (hors plateforme) ; `--format` adapte la sortie au harnais.
- **Enregistrement** : champ `hooks.postToolUse` de la fiche de l'agent, matcher `fs_write`, avec un chemin **ancré** sur le checkout `core` (`$CORE_HOME`). Un chemin relatif échoue en « script introuvable » quand le répertoire courant est le dépôt du projet vérifié.
- **Portée** : branché par défaut sur les agents de production de livrables.
- Le hook **ne remplace pas** le lancement explicite des sensors au temps 4 ni le compte rendu `## Sensors`.

## Résultats et piste d'audit

- Les résultats vivent **sur l'issue**, jamais dans un fichier `audit.md` : rapport de gate posté à chaque frontière de phase avant la validation humaine ; signal de sensor consigné à l'écriture d'un artefact.
- Faits vérifiables uniquement. Le jugement reste humain.
- Le contrôle de gate du compte rendu (`report-check`) signale `⚠️` quand la section `## Sensors` manque alors que la fiche de stage déclare `sensors:` non vide.
