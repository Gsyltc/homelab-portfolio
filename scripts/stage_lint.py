#!/usr/bin/env python3
"""Contrôle de cohérence des fiches de stage de tous les workflows du dépôt (sans agent, advisory).

  stage_lint.py [--root R] [--workflow W ...] [--phase P] [--format text|json] [--strict]

Lit `<workflow>/common/stages/<phase>/<stage>.md` (front-matter + corps), pour chaque workflow
qui porte ce dossier, et applique les règles de `<workflow>/common/protocols/stage-definition.md`
(§ Règles de cohérence). Chaque workflow est contrôlé isolément ; l'ordre des phases est lu dans
la ligne `phase: <a|b|c>` de son `stage-definition.md`. Les règles `observer-*` ne s'appliquent
qu'au workflow qui déclare sa phase d'observation dans `<workflow>/common/stage-lint.json`
(`{"observer_phase": "<phase>"}`). De même, `deployment_phase` désigne la phase des actions réelles : chaque stage y consomme une autorisation. La même config porte `"strict": true` : les écarts du workflow
font alors échouer le contrôle sans passer `--strict` (hook, CI).

  frontmatter            fiche illisible, slug ou phase incohérents avec le chemin, `summary_confirmation` hors `required|optional|none`,
                         `gate_par_scope` mal formé (mapping {scope: none|conditional}, scopes déclarés, `human_gate` autre que `none`),
                         `scopes_alleges` mal formé (liste de scopes déclarés dans `scopes`, chacun cité dans le corps),
                         `review_class` hors de l'énumération de la ligne `review_class: <a|b|c>` du `stage-definition.md`
  consumes-producteur    `consumes` sans producteur, ou obligatoire produit plus tard
  consumes-requires      `consumes` dont aucun producteur n'est dans `requires_stage`
  consumes-incomplet     stage de `requires_stage` dont le stage ne consomme aucun artefact
  consumes-en-trop       `consumes` en double, ou artefact que seul le stage produit
  artefact-orphelin      artefact produit que personne ne consomme
  observer-gate          phase d'observation : `human_gate` autre que `none`
  observer-question      phase d'observation : interrogation de l'humain
  observer-learn         phase d'observation : `## Learn` avec remontée
  deploiement-autorisation  phase de déploiement : aucun `consumes` obligatoire, même par voie (autorisation absente)
  garde-fou-ordre        garde-fou ou prérequis placé après l'action qu'il protège
  voie-invalide          `requires_stage_any_of` ou `required_on` mal formé ou incohérent
  renvoi-invalide        slug, sensor, fichier ou ancre introuvable
  scope-prerequis        prérequis ou artefact obligatoire sans producteur actif sous un scope du stage ou de sa voie
  voie-scope             scope d'une voie absent des `scopes` du stage
  voie-artefact          voie sans artefact obligatoire (ni `required: true`, ni `required_on` de la voie)
  gate-plafond           `human_gate` au-dessus du plafond de sa phase
  imports-miroir         `Imports:` différent de `sensors:`
  tolerance              écart toléré périmé ou entrée de `tolerated` mal formée

Règles facultatives, actives seulement si `<workflow>/common/stage-lint.json` les liste dans
`enabled_rules` (aucune clé : aucune de ces règles, comportement inchangé pour les autres workflows) :

  matrice-scopes         matrice stage × scope (`scope_matrix`, chemin relatif au workflow) : ❌ sur un stage actif,
                         ✅ ou ➖ sur un stage inactif, ✅ sur un scope de `scopes_alleges`, ➖ hors `scopes_alleges`,
                         ligne illisible, stage à scopes restreints sans ligne nommée
  autorisation-validation  stage de `deployment_phase` (hors `autorisation_exempt`) qui n'exige (`required: true` ou
                         `required_on`) aucun artefact produit dans `validation_phase`
  gate-artefact          artefact de `artefacts_requis` de `<workflow>/sensors/gates.md` sans stage producteur
  agent-inconnu          `lead_agent`, `reviewer` ou `support_agents` absent des `display_name` de
                         `<workflow>/agents/` et `common/agents/`
  adr-dans-workflow      numéro ou lien d'ADR dans un `.md` ou `.json` du workflow (hors `README.md` et `scripts/`)
  conducteur-stages      le tableau des phases du conducteur (`conductor`, chemin relatif au workflow) ne liste pas
                         exactement les stages des fiches, ou les range sous une autre phase que leur dossier
  readme-reference       fichier `.md`, `.json` ou `.py` du workflow ou de `common/agents/` (hors `README.md`,
                         `tests`) qui renvoie à un `README.md` : lien ou chemin avec dossier vers un README existant,
                         ou chemin qualifié par le nom du workflow ; un `README.md` nu (projet, client) et un chemin
                         à variable (`<projet>/README.md`) ne sont jamais signalés
  interventions-humaines tableau des interventions humaines par scope (`interventions_table`, chemin relatif au
                         workflow ; en-tête `Scopes | Interventions | Toujours | Selon le cas`) en désaccord avec les
                         gates des fiches : scope de `<workflow>/scopes/` absent ou listé deux fois, scope inconnu,
                         nombre faux, stage manquant ou en trop dans `Toujours` ou `Selon le cas`
  schema-scopes          fichiers de `<workflow>/scopes/` et vue des axes en désaccord avec `scope_schema` : front-matter
                         illisible, `name` différent du fichier, clé requise absente ou inconnue, valeur hors énumération,
                         `keywords` hors liste, `review_cap` différent du mapping de `verification` hors exception nommée,
                         exception périmée ou sur un scope inconnu, scope gardé sous son plancher (`depth`, `verification`)
                         ou avec un `review_cap`, `priority` qui ne liste pas chaque scope une fois, `default` inconnu ;
                         vue (`view`) : ligne d'ordre `a` > `b` > ..., ligne « Défaut : » ou tableau
                         `Scope | Depth ... | Vérification ... | review_cap` différents du schéma ou des fichiers
  compartiments          titres `##` du corps d'une fiche (hors blocs de code) différents de `body_sections` : titre
                         non autorisé, section absente, ordre différent

Configuration facultative de `<workflow>/common/stage-lint.json` pour les règles de scopes et de gates :
`route_scopes` ({voie: [scope, ...]}, active `voie-scope` et le contrôle des voies de `scope-prerequis`),
`interventions_table` (chemin, active la lecture du tableau d'`interventions-humaines`),
`scope_schema` (schéma des scopes de `schema-scopes` : `required`, `optional`, `enums` ordonnés, `review_cap_by_verification`,
`review_cap_exceptions` {scope: {review_cap, reason}}, `guarded` {scopes, min_depth, min_verification}, `priority`,
`default`, `view` : chemin relatif au workflow, confiné au workflow),
`body_sections` (liste ordonnée des titres `##` autorisés et obligatoires du corps, active la lecture de `compartiments`),
`gate_ceilings` ({phase: gate}, active `gate-plafond`), `gate_exceptions` ({slug: gate}, plafond propre à un
stage) et `tolerated` ([{rule, stage, reason}], écart connu non bloquant ; une entrée sans écart est signalée).

Voies exclusives : `requires_stage_any_of: {<voie>: [<slug>, ...], ...}` déclare des voies dont une
seule est suivie ; `requires_stage` ne garde que les prérequis communs. Une entrée de `consumes`
peut porter `required_on: [<voie>, ...]` : obligatoire sur ces voies seulement.

Complétude de `consumes` / `produces` : `requires_stage` est la dépendance déclarée. Chaque
stage requis qui produit des artefacts doit en fournir au moins un au `consumes` du stage
(`consumes-incomplet`) ; chaque artefact consommé vient d'un stage requis (`consumes-requires`)
et n'est ni dupliqué ni produit par ce seul stage (`consumes-en-trop`). Chaque artefact produit est consommé
(`artefact-orphelin`, avec les stages dépendants à compléter) par un stage ou par une frontière de
`<workflow>/sensors/gates.md` (`artefacts_requis`). Chaque écart nomme l'action :
ajouter ou supprimer.

Parsing statique (aucune exécution, aucun réseau). Python >= 3.9, bibliothèque standard seule.
Code retour : 0 (advisory, même en écart). `--strict`, ou `"strict": true` dans `stage-lint.json` du
workflow : 1 en cas d'écart ou de ⛔ (usage CI).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

REQUIRED_KEYS = ("slug", "phase", "human_gate", "produces", "consumes", "requires_stage", "sensors")
SUMMARY_CONFIRMATION = ("required", "optional", "none")
RULES = (
    "frontmatter", "consumes-producteur", "consumes-requires", "consumes-incomplet", "consumes-en-trop",
    "artefact-orphelin",
    "observer-gate", "observer-question", "observer-learn",
    "garde-fou-ordre", "voie-invalide", "renvoi-invalide",
    "scope-prerequis", "voie-scope", "voie-artefact", "gate-plafond", "imports-miroir", "tolerance",
    "matrice-scopes", "gate-artefact", "agent-inconnu", "adr-dans-workflow", "conducteur-stages", "readme-reference",
    "interventions-humaines", "schema-scopes", "compartiments", "autorisation-validation",
)
OPTIONAL_RULES = ("matrice-scopes", "gate-artefact", "agent-inconnu", "adr-dans-workflow", "conducteur-stages",
                  "readme-reference", "interventions-humaines", "schema-scopes", "compartiments", "autorisation-validation")
GATES = ("none", "light", "granular", "explicit")
GATE_SCOPE_VALUES = ("none", "conditional")

# Heuristiques de texte (listes fermées, à enrichir par PR revue : SG-1, SG-6).
QUESTION_RE = re.compile(
    r"halt-and-ask|demand\w* à l['’]humain|interrog\w+|poser (?:une|la) question|question à l['’]humain",
    re.IGNORECASE)
REMONTEE_RE = re.compile(r"remont\w+", re.IGNORECASE)
NEGATION_RE = re.compile(r"\b(?:aucune?|sans|jamais|ne\s+\w+\s+rien|n['’]\w+\s+rien)\b", re.IGNORECASE)
GUARD_RE = re.compile(r"garde-?\s?fou|pr[ée]-?\s?requis|pr[ée]alable", re.IGNORECASE)
ACTION_RE = re.compile(
    r"^(?:[^:]*:\s*)?(?:lancer|d[ée]ployer|d[ée]placer|[ée]crire|[ée]criture|appliquer|autoriser|approuver"
    r"|d[ée]poser|nettoyer|encha[iî]ner|supprimer|publier|pousser|cr[ée]er)\b", re.IGNORECASE)

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
IMPORTS_RE = re.compile(r"^Imports:\s*(.*)$")
SENSOR_TOKEN_RE = re.compile(r"`([a-z0-9][a-z0-9-]*)`")
CONDUCTOR_LINK_RE = re.compile(r"\]\(\s*(?:\./)?stages/([^/\s)]+)/([^/\s)#]+)\.md[^)]*\)")
MD_LINK_TARGET_RE = re.compile(r"\]\(\s*<?([^)\s>#]+)")
README_PATH_RE = re.compile(r"(?<![\w./<>{}$-])(?:[\w.-]+/)+README\.md\b", re.IGNORECASE)
ADR_REF_RE = re.compile(r"\bADR[- ]?\d{2,4}\b|\bdécisions?\s+`?\[?`?\d{4}\b|decisions/\d{4}-", re.IGNORECASE)
MATRIX_SYMBOLS = ("❌", "✅", "➖")
NO_AGENT = ("", "none", "null", "-")


@dataclass
class Deviation:
    rule: str
    file: str
    line: int
    message: str
    workflow: str = ""
    phase: str = ""

    def to_dict(self) -> dict:
        return {"rule": self.rule, "workflow": self.workflow, "file": self.file, "line": self.line,
                "message": self.message}


@dataclass
class Stage:
    path: Path
    rel: str
    workflow: str
    folder: str
    meta: dict = field(default_factory=dict)
    meta_lines: dict = field(default_factory=dict)
    body: list = field(default_factory=list)  # [(n° de ligne, texte)]
    errors: list = field(default_factory=list)  # [(n° de ligne, message)]

    @property
    def slug(self) -> str:
        return str(self.meta.get("slug") or self.path.stem)

    @property
    def phase(self) -> str:
        return self.folder

    def produced(self) -> list:
        return [a for a in _as_list(self.meta.get("produces")) if isinstance(a, str)]

    def consumed(self) -> list:
        """[(artefact, obligatoire)]."""
        out = []
        for item in _as_list(self.meta.get("consumes")):
            if isinstance(item, dict) and item.get("artifact"):
                out.append((str(item["artifact"]), item.get("required") is True))
        return out

    def requires(self) -> list:
        return [s for s in _as_list(self.meta.get("requires_stage")) if isinstance(s, str)]

    def routes(self) -> dict:
        """{voie: [slug]} de `requires_stage_any_of` (vide si absent ou mal formé)."""
        raw = self.meta.get("requires_stage_any_of")
        if not isinstance(raw, dict):
            return {}
        return {str(k): [x for x in v if isinstance(x, str)] for k, v in raw.items() if isinstance(v, list)}

    def required_on(self) -> dict:
        """{artefact: [voie]} des entrées de `consumes` qui portent `required_on`."""
        out = {}
        for item in _as_list(self.meta.get("consumes")):
            if isinstance(item, dict) and item.get("artifact") and "required_on" in item:
                out[str(item["artifact"])] = [v for v in _as_list(item["required_on"]) if isinstance(v, str)]
        return out

    def scopes(self) -> list | None:
        """Scopes déclarés ; None si le champ est absent (stage actif sous tout scope)."""
        raw = self.meta.get("scopes")
        return [x for x in raw if isinstance(x, str)] if isinstance(raw, list) else None

    def active_under(self, scope: str) -> bool:
        scopes = self.scopes()
        return scopes is None or scope in scopes

    def scopes_alleges(self) -> list:
        """Scopes de `scopes_alleges` (vide si absent ou mal formé) : traitement réduit décrit par la fiche."""
        return [x for x in _as_list(self.meta.get("scopes_alleges")) if isinstance(x, str)]

    def gate_par_scope(self) -> dict:
        """{scope: none|conditional} de `gate_par_scope` (vide si absent ou mal formé)."""
        raw = self.meta.get("gate_par_scope")
        return {str(k): str(v) for k, v in raw.items()} if isinstance(raw, dict) else {}

    def gate_under(self, scope: str) -> str:
        """Gate effectif sous `scope` : `human_gate`, ou `none` / `conditional` si `gate_par_scope` le précise."""
        gate = str(self.meta.get("human_gate", "none"))
        return self.gate_par_scope().get(scope, gate) if gate != "none" else gate

    def all_requires(self) -> list:
        """Slugs de `requires_stage` et de toutes les voies, sans doublon."""
        seen: list = []
        for slug in self.requires() + [x for v in self.routes().values() for x in v]:
            if slug not in seen:
                seen.append(slug)
        return seen


def _as_list(v) -> list:
    return v if isinstance(v, list) else []


# --------------------------------------------------------------------------- #
# Lecture du front-matter (sous-ensemble : scalaires, listes `[...]`, mappings `{...}`)
# --------------------------------------------------------------------------- #

def _split_top(s: str) -> list:
    parts, depth, quote, cur = [], 0, None, []
    for ch in s:
        if quote:
            cur.append(ch)
            quote = None if ch == quote else quote
        elif ch in "\"'":
            quote = ch
            cur.append(ch)
        elif ch in "[{":
            depth += 1
            cur.append(ch)
        elif ch in "]}":
            depth -= 1
            cur.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    return parts


def _value(raw: str):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        return [_value(p) for p in _split_top(raw[1:-1])]
    if raw.startswith("{") and raw.endswith("}"):
        out = {}
        for part in _split_top(raw[1:-1]):
            k, sep, v = part.partition(":")
            if not sep:
                raise ValueError(f"mapping invalide : {part!r}")
            out[k.strip()] = _value(v)
        return out
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    if raw in ("null", "~", ""):
        return None
    if raw in ("true", "false"):
        return raw == "true"
    return raw


def load_stage(path: Path, root: Path, workflow: str) -> Stage:
    st = Stage(path=path, rel=path.relative_to(root).as_posix(), workflow=workflow, folder=path.parent.name)
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        st.errors.append((1, "front-matter absent"))
        return st
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        st.errors.append((1, "front-matter non fermé"))
        return st
    for i in range(1, end):
        text = lines[i]
        if not text.strip() or text.lstrip().startswith("#"):
            continue
        key, sep, raw = text.partition(":")
        if not sep or text[0] in " \t":
            st.errors.append((i + 1, f"ligne non prise en charge : {text.strip()[:60]!r}"))
            continue
        try:
            st.meta[key.strip()] = _value(raw.split(" #", 1)[0] if raw.strip()[:1] not in "\"'" else raw)
            st.meta_lines[key.strip()] = i + 1
        except ValueError as exc:
            st.errors.append((i + 1, f"{key.strip()} : {exc}"))
    st.body = [(i + 1, lines[i]) for i in range(end + 1, len(lines))]
    return st


# --------------------------------------------------------------------------- #
# Corps : sections, étapes, liens
# --------------------------------------------------------------------------- #

def _outside_fences(body: list):
    inside = False
    for n, text in body:
        if FENCE_RE.match(text):
            inside = not inside
            continue
        if not inside:
            yield n, text


def sections(st: Stage) -> dict:
    """Nom de section `##` -> [(n°, texte)] (hors blocs de code)."""
    out, cur = {}, None
    for n, text in _outside_fences(st.body):
        if text.startswith("## "):
            cur = text[3:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append((n, text))
    return out


def headings(body: list) -> list:
    """[(n°, titre)] des `###` d'une section."""
    return [(n, t[4:].strip()) for n, t in body if t.startswith("### ")]


def anchors(path: Path, cache: dict) -> set:
    if path in cache:
        return cache[path]
    found, seen = set(), {}
    inside = False
    for text in path.read_text(encoding="utf-8").splitlines():
        if FENCE_RE.match(text):
            inside = not inside
        m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", text)
        if inside or not m:
            continue
        slug = _github_slug(m.group(1))
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        found.add(slug if n == 0 else f"{slug}-{n}")
    cache[path] = found
    return found


def _github_slug(title: str) -> str:
    t = re.sub(r"`", "", title)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = unicodedata.normalize("NFC", t).lower()
    t = re.sub(r"[^\w\- ]", "", t, flags=re.UNICODE)
    return t.replace(" ", "-")


# --------------------------------------------------------------------------- #
# Règles
# --------------------------------------------------------------------------- #

def workflows_of(root: Path) -> list:
    """Workflows du dépôt : dossiers de premier niveau portant `common/stages/`."""
    return sorted(d.name for d in root.iterdir() if d.is_dir() and (d / "common" / "stages").is_dir())


def declared_phases(root: Path, wf: str) -> list:
    """Ordre des phases, lu dans la ligne `phase: <a|b|c>` du `stage-definition.md` du workflow."""
    path = root / wf / "common" / "protocols" / "stage-definition.md"
    if path.is_file():
        m = re.search(r"^phase:\s*<([^>]+)>", path.read_text(encoding="utf-8"), re.MULTILINE)
        if m:
            return [p.strip() for p in m.group(1).split("|") if p.strip()]
    return []


def declared_review_classes(root: Path, wf: str) -> list:
    """Valeurs de `review_class`, lues dans la ligne `review_class: <a|b|c>` du `stage-definition.md` du workflow."""
    path = root / wf / "common" / "protocols" / "stage-definition.md"
    if path.is_file():
        m = re.search(r"^review_class:\s*<([^>]+)>", path.read_text(encoding="utf-8"), re.MULTILINE)
        if m:
            return [v.strip() for v in m.group(1).split("|") if v.strip()]
    return []


def _phase_config(root: Path, wf: str, key: str) -> str | None:
    cfg = root / wf / "common" / "stage-lint.json"
    if not cfg.is_file():
        return None
    try:
        value = json.loads(cfg.read_text(encoding="utf-8")).get(key)
    except (ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None


def observer_phase(root: Path, wf: str) -> str | None:
    return _phase_config(root, wf, "observer_phase")


def deployment_phase(root: Path, wf: str) -> str | None:
    return _phase_config(root, wf, "deployment_phase")


def _config(root: Path, wf: str, key: str):
    """Valeur brute de `key` dans `<wf>/common/stage-lint.json` (None si absente ou illisible)."""
    cfg = root / wf / "common" / "stage-lint.json"
    try:
        return json.loads(cfg.read_text(encoding="utf-8")).get(key)
    except (OSError, ValueError, AttributeError):
        return None


def _config_map(root: Path, wf: str, key: str) -> dict:
    value = _config(root, wf, key)
    return value if isinstance(value, dict) else {}


def strict_workflow(root: Path, wf: str) -> bool:
    """Vrai si `<wf>/common/stage-lint.json` porte `"strict": true` (mode bloquant du workflow)."""
    cfg = root / wf / "common" / "stage-lint.json"
    try:
        return json.loads(cfg.read_text(encoding="utf-8")).get("strict") is True
    except (OSError, ValueError, AttributeError):
        return False


def sensor_ids(root: Path, wf: str) -> set:
    """Ids des manifestes : `<wf>/sensors/sensors/*.md`, sinon `<wf>/sensors/*.md` (hors README, gates)."""
    base = root / wf / "sensors"
    folder = base / "sensors" if (base / "sensors").is_dir() else base
    ids = set()
    for p in folder.glob("*.md") if folder.is_dir() else []:
        if p.stem.lower() in ("readme", "gates"):
            continue
        ids.add(p.stem)
        head = "\n".join(p.read_text(encoding="utf-8").splitlines()[:40])
        ids.update(re.findall(r"^id:\s*(\S+)", head, re.MULTILINE))
        ids.update(re.findall(r"^#\s+Sensor\s+`([^`]+)`", head, re.MULTILINE))
    return ids


def gate_artifact_lines(root: Path, wf: str) -> dict:
    """{artefact: (n° de ligne, id de frontière)} des listes `artefacts_requis` de `<wf>/sensors/gates.md`."""
    path = root / wf / "sensors" / "gates.md"
    found: dict = {}
    active, boundary = False, ""
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines() if path.is_file() else [], 1):
        ident = re.match(r"^\s*-\s+id:\s*(\S+)", line)
        if ident:
            boundary = ident.group(1)
        if line.strip().startswith("artefacts_requis:"):
            active = True
            continue
        item = re.match(r"^\s+-\s+([A-Za-z0-9_-]+)\s*(#.*)?$", line)
        if active and item:
            found.setdefault(item.group(1), (n, boundary))
        elif active and line.strip() and not line.strip().startswith("#"):
            active = False
    return found


def gate_artifacts(root: Path, wf: str) -> set:
    """Artefacts exigés par les frontières de `<wf>/sensors/gates.md` (listes `artefacts_requis`)."""
    return set(gate_artifact_lines(root, wf))


def lint(root: Path, workflows: list | None = None) -> tuple:
    """Retourne (stages, écarts, indisponibles) pour les workflows demandés (défaut : tous)."""
    names = workflows_of(root) if workflows is None else workflows
    if not names:
        return [], [], [f"aucun workflow avec `common/stages/` sous {root}"]
    all_stages, all_devs, all_unavailable = [], [], []
    for wf in names:
        stages, devs, unavailable = lint_workflow(root, wf)
        all_stages += stages
        all_devs += devs
        all_unavailable += unavailable
    return all_stages, all_devs, all_unavailable


def lint_workflow(root: Path, wf: str) -> tuple:
    stages_dir = root / wf / "common" / "stages"
    files = sorted(stages_dir.glob("*/*.md")) if stages_dir.is_dir() else []
    if not files:
        return [], [], [f"{wf} : aucune fiche de stage sous {stages_dir}"]
    unavailable = []
    phases = declared_phases(root, wf)
    if not phases:
        unavailable.append(f"{wf} : ordre des phases introuvable (ligne `phase: <a|b|c>` de stage-definition.md)")
    observer = observer_phase(root, wf)
    deployment = deployment_phase(root, wf)

    stages = [load_stage(p, root, wf) for p in files]
    review_classes = declared_review_classes(root, wf)
    if not review_classes and any("review_class" in s.meta for s in stages):
        unavailable.append(f"{wf} : énumération de `review_class` introuvable "
                           "(ligne `review_class: <a|b|c>` de stage-definition.md)")
    devs: list = []
    by_slug = {s.slug: s for s in stages if not s.errors}
    producers: dict = {}
    for s in stages:
        for art in s.produced():
            producers.setdefault(art, []).append(s)
    consumed_all = {a for s in stages for a, _ in s.consumed()} | gate_artifacts(root, wf)
    dependents: dict = {}
    for s in stages:
        for ref in s.all_requires():
            dependents.setdefault(ref, []).append(s.slug)
    known_sensors = sensor_ids(root, wf)
    anchor_cache: dict = {}
    route_scopes = _config_map(root, wf, "route_scopes")
    ceilings = _config_map(root, wf, "gate_ceilings")
    exceptions = _config_map(root, wf, "gate_exceptions")

    def add(rule, st, line, msg):
        devs.append(Deviation(rule, st.rel, line, msg, st.workflow, st.folder))

    for st in stages:
        for n, msg in st.errors:
            add("frontmatter", st, n, msg)
        if st.errors:
            continue
        for key in REQUIRED_KEYS:
            if key not in st.meta:
                add("frontmatter", st, 1, f"champ obligatoire absent : {key}")
        summary = st.meta.get("summary_confirmation")
        if summary is not None and summary not in SUMMARY_CONFIRMATION:
            add("frontmatter", st, st.meta_lines.get("summary_confirmation", 1),
                f"summary_confirmation « {summary} » inconnu : remplacer par {', '.join(SUMMARY_CONFIRMATION)}")
        review_class = st.meta.get("review_class")
        if review_classes and review_class is not None and review_class not in review_classes:
            add("frontmatter", st, st.meta_lines.get("review_class", 1),
                f"review_class « {review_class} » inconnu : remplacer par {', '.join(review_classes)}")
        _check_gate_par_scope(st, add)
        _check_scopes_alleges(st, add)
        if st.meta.get("slug") not in (None, st.path.stem):
            add("frontmatter", st, st.meta_lines["slug"], f"slug « {st.meta['slug']} » différent du nom de fichier")
        if st.meta.get("phase") not in (None, st.folder):
            add("frontmatter", st, st.meta_lines["phase"], f"phase « {st.meta['phase']} » différente du dossier")
        if phases and st.folder not in phases:
            add("frontmatter", st, 1, f"dossier de phase inconnu : {st.folder}")

        line_consumes = st.meta_lines.get("consumes", 1)
        seen_consumed: set = set()
        for art, _ in st.consumed():
            if art in seen_consumed:
                add("consumes-en-trop", st, line_consumes, f"`{art}` déclaré deux fois : supprimer le doublon de `consumes`")
            elif art in st.produced() and all(p is st for p in producers.get(art, [])):
                add("consumes-en-trop", st, line_consumes,
                    f"`{art}` produit par ce stage seul : supprimer de `consumes`")
            seen_consumed.add(art)
        for art, required in st.consumed():
            prods = [p for p in producers.get(art, []) if p is not st]
            if not prods:
                kind = "obligatoire" if required else "facultatif"
                add("consumes-producteur", st, line_consumes,
                    f"`{art}` ({kind}) n'a aucun producteur : ajouter le producteur ou supprimer de `consumes`")
                continue
            if required and phases and not any(_is_before(p, st, by_slug, phases) for p in prods):
                names = ", ".join(p.slug for p in prods)
                add("consumes-producteur", st, line_consumes,
                    f"`{art}` (obligatoire) est produit plus tard ({names})")
            if not any(p.slug in st.requires() for p in prods):
                _check_route_producers(st, art, required, prods, line_consumes, add)
        mine = {a for a, _ in st.consumed()}
        for ref in st.all_requires():
            prod = by_slug.get(ref)
            if prod and prod.produced() and not mine & set(prod.produced()):
                arts = ", ".join(f"`{a}`" for a in prod.produced())
                add("consumes-incomplet", st, st.meta_lines.get("requires_stage", line_consumes),
                    f"« {ref} » requis sans artefact consommé : ajouter à `consumes` l'un de {arts}, "
                    "ou retirer le stage de `requires_stage`")
        for art in st.produced():
            if art not in consumed_all:
                deps = dependents.get(st.slug, [])
                todo = (f"ajouter à `consumes` d'un stage dépendant ({', '.join(deps)}) ou supprimer de `produces`"
                        if deps else "aucun stage ne requiert ce stage : ajouter un consommateur ou supprimer de `produces`")
                add("artefact-orphelin", st, st.meta_lines.get("produces", 1), f"`{art}` produit, jamais consommé : {todo}")

        _check_routes(st, add)
        _check_scopes(st, by_slug, producers, route_scopes, add)
        _check_gate_ceiling(st, ceilings, exceptions, add)
        for ref in st.all_requires():
            if ref not in by_slug:
                add("renvoi-invalide", st, st.meta_lines.get("requires_stage", 1), f"requires_stage : « {ref} » inconnu")
        for sid in _as_list(st.meta.get("sensors")):
            if isinstance(sid, str) and known_sensors and sid not in known_sensors:
                add("renvoi-invalide", st, st.meta_lines.get("sensors", 1), f"sensor « {sid} » sans manifeste")

        secs = sections(st)
        _check_imports(st, secs, known_sensors, add)
        if observer and st.folder == observer:
            _check_observer(st, secs, add)
        if deployment and st.folder == deployment and not (
                any(required for _, required in st.consumed()) or st.required_on()):
            add("deploiement-autorisation", st, line_consumes,
                "stage de déploiement sans autorisation : ajouter à `consumes` l'artefact d'autorisation (`required: true`)")
        _check_guards(st, secs.get("Steps", []), add)
        _check_links(st, anchor_cache, root, add)

    enabled = _enabled_rules(root, wf, unavailable)
    devs += _workflow_rules(root, wf, stages, producers, enabled, unavailable)
    devs = _apply_tolerated(root, wf, devs)
    return stages, devs, unavailable


def _enabled_rules(root: Path, wf: str, unavailable: list) -> list:
    """Règles facultatives listées par `enabled_rules` ; une valeur mal formée ou inconnue est indisponible."""
    raw = _config(root, wf, "enabled_rules")
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(r, str) for r in raw):
        unavailable.append(f"{wf} : `enabled_rules` attend une liste de noms de règles ({', '.join(OPTIONAL_RULES)})")
        return []
    unknown = [r for r in raw if r not in OPTIONAL_RULES]
    for rule in unknown:
        unavailable.append(f"{wf} : règle « {rule} » inconnue dans `enabled_rules` ({', '.join(OPTIONAL_RULES)})")
    return [r for r in raw if r in OPTIONAL_RULES]


def _workflow_rules(root: Path, wf: str, stages: list, producers: dict, enabled: list, unavailable: list) -> list:
    """Écarts des règles facultatives du workflow (matrice, gates, agents, ADR)."""
    devs: list = []
    valid = [s for s in stages if not s.errors]
    if "matrice-scopes" in enabled:
        devs += _check_matrix(root, wf, valid, unavailable)
    if "gate-artefact" in enabled:
        devs += _check_gate_artifacts(root, wf, producers)
    if "agent-inconnu" in enabled:
        devs += _check_agents(root, wf, valid, unavailable)
    if "adr-dans-workflow" in enabled:
        devs += _check_adr_refs(root, wf)
    if "conducteur-stages" in enabled:
        devs += _check_conductor(root, wf, valid, unavailable)
    if "readme-reference" in enabled:
        devs += _check_readme_refs(root, wf)
    if "autorisation-validation" in enabled:
        devs += _check_validation_authorizations(root, wf, valid, producers, unavailable)
    if "interventions-humaines" in enabled:
        devs += _check_interventions(root, wf, valid, unavailable)
    if "schema-scopes" in enabled:
        devs += _check_scope_schema(root, wf, unavailable)
    if "compartiments" in enabled:
        devs += _check_compartments(root, wf, valid, unavailable)
    return devs


def _check_compartments(root: Path, wf: str, stages: list, unavailable: list) -> list:
    """Titres `##` du corps de chaque fiche (hors blocs de code) égaux, dans l'ordre, à `body_sections`."""
    expected = _config(root, wf, "body_sections")
    if not isinstance(expected, list) or not expected or not all(isinstance(x, str) and x for x in expected) \
            or len(set(expected)) != len(expected):
        unavailable.append(f"{wf} : `body_sections` absent ou mal formé (liste ordonnée de titres `##` distincts)")
        return []
    devs: list = []
    order = " / ".join(f"`## {x}`" for x in expected)
    for st in stages:
        found = [(n, t[3:].strip()) for n, t in _outside_fences(st.body) if t.startswith("## ")]
        for n, title in found:
            if title not in expected:
                devs.append(Deviation("compartiments", st.rel, n,
                                      f"titre « ## {title} » hors gabarit ({order}) : le rétrograder en `###` sous "
                                      "la section qui le porte, ou modifier le gabarit", wf, st.folder))
        titles = [t for _, t in found if t in expected]
        for name in expected:
            if name not in titles:
                devs.append(Deviation("compartiments", st.rel, 1,
                                      f"section « ## {name} » absente : l'ajouter ({order})", wf, st.folder))
        present = [x for x in expected if x in titles]
        if titles != present:
            line = next((n for n, t in found if t in expected), 1)
            devs.append(Deviation("compartiments", st.rel, line,
                                  f"sections dans l'ordre {' / '.join(titles)} : rétablir {order}", wf, st.folder))
    return devs


def _check_matrix(root: Path, wf: str, stages: list, unavailable: list) -> list:
    """Matrice stage × scope du protocole `scope_matrix` confrontée aux `scopes:` des fiches."""
    rel = _config(root, wf, "scope_matrix")
    path = root / wf / rel if isinstance(rel, str) and rel else None
    if path is None or not path.is_file():
        unavailable.append(f"{wf} : `scope_matrix` absent ou introuvable (chemin relatif au workflow)")
        return []
    file = path.relative_to(root).as_posix()
    by_slug = {s.slug: s for s in stages}
    devs: list = []
    header: list = []
    named: set = set()
    for n, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not text.startswith("|"):
            if header and text.strip():
                break  # fin du tableau
            continue
        cells = [c.strip() for c in text.strip().strip("|").split("|")]
        if not header:
            if cells and cells[0].lower().startswith("stage"):
                header = [c.strip("` ") for c in cells[1:]]
            continue
        if set(cells[0]) <= set("-: "):
            continue
        first = re.search(r"`([a-z0-9][a-z0-9-]*)`", cells[0])
        stage = by_slug.get(first.group(1)) if first else None
        if stage is None:
            continue
        named.add(stage.slug)
        if len(cells) - 1 != len(header):
            devs.append(Deviation("matrice-scopes", file, n,
                                  f"ligne de « {stage.slug} » illisible : {len(cells) - 1} colonne(s) pour {len(header)} scope(s) : "
                                  "corriger la ligne", wf))
            continue
        for scope, cell in zip(header, cells[1:]):
            symbol = next((x for x in MATRIX_SYMBOLS if x in cell), None)
            active = stage.active_under(scope)
            if symbol == "❌" and active:
                devs.append(Deviation("matrice-scopes", file, n,
                                      f"« {stage.slug} » ❌ sous « {scope} » mais actif dans ses `scopes` : "
                                      f"ajouter ✅ ou ➖ à la matrice, ou retirer « {scope} » des `scopes` du stage", wf))
            elif symbol in ("✅", "➖") and not active:
                devs.append(Deviation("matrice-scopes", file, n,
                                      f"« {stage.slug} » {symbol} sous « {scope} » mais inactif dans ses `scopes` : "
                                      f"mettre ❌ à la matrice, ou ajouter « {scope} » aux `scopes` du stage", wf))
            elif symbol == "✅" and scope in stage.scopes_alleges():
                devs.append(Deviation("matrice-scopes", file, n,
                                      f"« {stage.slug} » ✅ sous « {scope} » mais allégé dans ses `scopes_alleges` : "
                                      f"mettre ➖ à la matrice, ou retirer « {scope} » des `scopes_alleges` du stage", wf))
            elif symbol == "➖" and active and scope not in stage.scopes_alleges():
                devs.append(Deviation("matrice-scopes", file, n,
                                      f"« {stage.slug} » ➖ sous « {scope} » mais absent de ses `scopes_alleges` : "
                                      f"mettre ✅ à la matrice, ou ajouter « {scope} » aux `scopes_alleges` du stage "
                                      "et décrire l'allègement dans la fiche", wf))
    for st in stages:
        scopes = st.scopes()
        if header and scopes is not None and set(header) - set(scopes) and st.slug not in named:
            devs.append(Deviation("matrice-scopes", st.rel, st.meta_lines.get("scopes", 1),
                                  f"« {st.slug} » a des `scopes` restreints sans ligne nommée dans la matrice : "
                                  f"ajouter une ligne `{st.slug}` à {file}", wf, st.folder))
    return devs


def declared_scopes(root: Path, wf: str) -> list:
    """Scopes du workflow : noms des fichiers de `<wf>/scopes/` (hors README), triés."""
    folder = root / wf / "scopes"
    return sorted(p.stem for p in folder.glob("*.md") if p.stem.lower() != "readme") if folder.is_dir() else []


def gated_stages(stages: list, scope: str) -> tuple:
    """([toujours], [selon le cas]) : stages actifs sous `scope` dont le gate effectif n'est pas `none`.

    Seule règle de décompte des interventions humaines (lint et carte). Un gate est « selon le cas » si le stage
    est `CONDITIONAL` ou si `gate_par_scope` le rend `conditional` ; sinon il est « toujours ».
    """
    gated = [s for s in stages if not s.errors and s.active_under(scope) and s.gate_under(scope) != "none"]
    cond = [s for s in gated if s.meta.get("execution") == "CONDITIONAL" or s.gate_under(scope) == "conditional"]
    return [s for s in gated if s not in cond], cond


def interventions(stages: list, scope: str) -> tuple:
    """(total, {gate: n}, [slugs selon le cas]) des interventions humaines sous `scope` (voir `gated_stages`)."""
    always, cond = gated_stages(stages, scope)
    gated = [s for s in stages if s in always or s in cond]
    counts: dict = {}
    for st in gated:
        gate = str(st.meta["human_gate"])
        counts[gate] = counts.get(gate, 0) + 1
    order = [g for g in GATES if g in counts] + sorted(g for g in counts if g not in GATES)
    return len(gated), {g: counts[g] for g in order}, [s.slug for s in gated if s in cond]


def _interventions_label(low: int, high: int) -> str:
    return str(low) if low == high else f"{low} à {high}"


def _check_interventions(root: Path, wf: str, stages: list, unavailable: list) -> list:
    """Tableau `Scopes | Interventions | Toujours | Selon le cas` confronté au décompte des fiches."""
    rel = _config(root, wf, "interventions_table")
    path = root / wf / rel if isinstance(rel, str) and rel else None
    if path is None or not path.is_file():
        unavailable.append(f"{wf} : `interventions_table` absent ou introuvable (chemin relatif au workflow)")
        return []
    scopes = declared_scopes(root, wf)
    if not scopes:
        unavailable.append(f"{wf} : aucun scope dans `{wf}/scopes/` pour la règle `interventions-humaines`")
        return []
    file = path.relative_to(root).as_posix()
    devs: list = []
    seen: dict = {}
    header_line = 0
    for n, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not text.startswith("|"):
            if header_line and text.strip():
                break  # fin du tableau
            continue
        cells = [c.strip() for c in text.strip().strip("|").split("|")]
        if not header_line:
            if cells and cells[0].lower().startswith("scopes") and len(cells) >= 2 \
                    and cells[1].lower().startswith("interventions"):
                header_line = n
            continue
        if set(cells[0]) <= set("-: "):
            continue
        if len(cells) != 4:
            devs.append(Deviation("interventions-humaines", file, n,
                                  f"ligne illisible : {len(cells)} colonne(s) pour 4 "
                                  "(Scopes, Interventions, Toujours, Selon le cas) : corriger la ligne", wf))
            continue
        row_scopes = SENSOR_TOKEN_RE.findall(cells[0])
        always_cell = set(SENSOR_TOKEN_RE.findall(cells[2]))
        cond_cell = set(SENSOR_TOKEN_RE.findall(cells[3]))
        for sc in row_scopes:
            if sc not in scopes:
                devs.append(Deviation("interventions-humaines", file, n,
                                      f"scope « {sc} » inconnu (absent de `{wf}/scopes/`) : retirer le scope", wf))
                continue
            if sc in seen:
                devs.append(Deviation("interventions-humaines", file, n,
                                      f"scope « {sc} » déjà listé ligne {seen[sc]} : le retirer d'une des lignes", wf))
                continue
            seen[sc] = n
            always, cond = gated_stages(stages, sc)
            expected = _interventions_label(len(always), len(always) + len(cond))
            if cells[1].strip("` *") != expected:
                devs.append(Deviation("interventions-humaines", file, n,
                                      f"« {sc} » : {cells[1] or 'vide'} interventions, les fiches en donnent {expected} : "
                                      f"écrire « {expected} », ou corriger les gates des fiches", wf))
            for label, cell, want in (("Toujours", always_cell, always), ("Selon le cas", cond_cell, cond)):
                slugs = {s.slug for s in want}
                missing, extra = sorted(slugs - cell), sorted(cell - slugs)
                if missing:
                    devs.append(Deviation("interventions-humaines", file, n,
                                          f"« {sc} » : {', '.join(missing)} absent(s) de « {label} » : l'ajouter", wf))
                if extra:
                    devs.append(Deviation("interventions-humaines", file, n,
                                          f"« {sc} » : {', '.join(extra)} en trop dans « {label} » : le retirer, "
                                          "ou corriger le gate de la fiche", wf))
    if not header_line:
        unavailable.append(f"{wf} : tableau `Scopes | Interventions | Toujours | Selon le cas` introuvable dans {file}")
        return devs
    for sc in scopes:
        if sc not in seen:
            always, cond = gated_stages(stages, sc)
            devs.append(Deviation("interventions-humaines", file, header_line,
                                  f"scope « {sc} » absent du tableau : ajouter une ligne "
                                  f"({_interventions_label(len(always), len(always) + len(cond))})", wf))
    return devs


SCOPE_ENUM_KEYS = ("depth", "verification")
PRIORITY_LINE_RE = re.compile(r"^`[a-z0-9][a-z0-9-]*`(?:\s*>\s*`[a-z0-9][a-z0-9-]*`)+\s*$")
DEFAULT_LINE_RE = re.compile(r"^Défaut\s*:\s*\*{0,2}`([a-z0-9][a-z0-9-]*)`")


def _nfc(v):
    return unicodedata.normalize("NFC", v) if isinstance(v, str) else v


def _str_list(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x for x in v)


def _schema_errors(schema, root: Path, wf: str) -> list:
    """Défauts de forme de `scope_schema` (liste vide si le schéma est exploitable)."""
    if not isinstance(schema, dict):
        return ["`scope_schema` absent ou n'est pas un objet"]
    errs: list = []
    enums = schema.get("enums")
    if not isinstance(enums, dict) or not all(_str_list(enums.get(k)) and enums.get(k) for k in SCOPE_ENUM_KEYS) \
            or not all(_str_list(v) for v in enums.values()):
        return ["`enums` attend des listes de valeurs, dont `depth` et `verification` (ordonnées, plus faible d'abord)"]
    for key in ("required", "optional"):
        if not _str_list(schema.get(key)):
            errs.append(f"`{key}` attend une liste de clés")
    if _str_list(schema.get("required")) and "name" not in schema["required"]:
        errs.append("`required` doit contenir `name`")
    caps = enums.get("review_cap", [])
    mapping = schema.get("review_cap_by_verification")
    if not isinstance(mapping, dict) or set(mapping) != set(enums["verification"]) \
            or any(v is not None and v not in caps for v in mapping.values()):
        errs.append("`review_cap_by_verification` attend chaque valeur de `enums.verification`, "
                    "associée à null ou à une valeur de `enums.review_cap`")
    exceptions = schema.get("review_cap_exceptions", {})
    if not isinstance(exceptions, dict) or any(
            not isinstance(e, dict) or "review_cap" not in e or (e["review_cap"] is not None and e["review_cap"] not in caps)
            or not (isinstance(e.get("reason"), str) and e["reason"].strip()) for e in exceptions.values()):
        errs.append("`review_cap_exceptions` attend {scope: {review_cap: null ou valeur de `enums.review_cap`, "
                    "reason: motif non vide}}")
    guarded = schema.get("guarded")
    if not isinstance(guarded, dict) or not _str_list(guarded.get("scopes")) \
            or guarded.get("min_depth") not in enums["depth"] \
            or _nfc(guarded.get("min_verification")) not in [_nfc(x) for x in enums["verification"]]:
        errs.append("`guarded` attend {scopes: [...], min_depth: valeur de `enums.depth`, "
                    "min_verification: valeur de `enums.verification`}")
    if not _str_list(schema.get("priority")) or not isinstance(schema.get("default"), str):
        errs.append("`priority` attend une liste de scopes et `default` un nom de scope")
    view = schema.get("view")
    base = (root / wf).resolve()
    path = (base / view).resolve() if isinstance(view, str) and view else None
    if path is None or base not in path.parents or not path.is_file():
        errs.append("`view` absent, introuvable ou hors du workflow (chemin relatif au workflow)")
    return errs


def _check_scope_schema(root: Path, wf: str, unavailable: list) -> list:
    """Fichiers de `<wf>/scopes/` et vue des axes confrontés au schéma déclaratif `scope_schema`."""
    schema = _config(root, wf, "scope_schema")
    errs = _schema_errors(schema, root, wf)
    if errs:
        unavailable += [f"{wf} : `scope_schema` mal formé : {e}" for e in errs]
        return []
    scopes = declared_scopes(root, wf)
    if not scopes:
        unavailable.append(f"{wf} : aucun scope dans `{wf}/scopes/` pour la règle `schema-scopes`")
        return []
    enums = {k: [_nfc(x) for x in v] for k, v in schema["enums"].items()}
    mapping = {_nfc(k): v for k, v in schema["review_cap_by_verification"].items()}
    exceptions = schema.get("review_cap_exceptions", {})
    guarded = schema["guarded"]
    known = set(schema["required"]) | set(schema["optional"])
    cfg = f"{wf}/common/stage-lint.json"
    devs: list = []

    def dev(file: str, line: int, msg: str) -> None:
        devs.append(Deviation("schema-scopes", file, line, msg, wf))

    values: dict = {}
    for name in scopes:
        st = load_stage(root / wf / "scopes" / f"{name}.md", root, wf)
        rel, line = st.rel, (lambda k: st.meta_lines.get(k, 1))
        for n, msg in st.errors:
            dev(rel, n, f"front-matter illisible : {msg} : corriger le fichier de scope")
        if st.errors:
            continue
        meta = {k: _nfc(v) for k, v in st.meta.items()}
        values[name] = meta
        if meta.get("name") != name:
            dev(rel, line("name"), f"`name: {meta.get('name')}` différent du fichier : écrire `name: {name}`")
        for key in schema["required"]:
            if meta.get(key) in (None, ""):
                dev(rel, 1, f"clé requise `{key}` absente : l'ajouter au front-matter")
        for key in sorted(set(meta) - known):
            dev(rel, line(key), f"clé `{key}` inconnue du schéma : la retirer, ou l'ajouter à `scope_schema` ({cfg})")
        for key, allowed in enums.items():
            if key in meta and meta[key] is not None and meta[key] not in allowed:
                dev(rel, line(key), f"`{key}: {meta[key]}` hors énumération ({', '.join(allowed)}) : corriger la valeur")
        if "keywords" in meta and not isinstance(meta["keywords"], list):
            dev(rel, line("keywords"), "`keywords` attend une liste `[...]` : corriger la valeur")
        actual, verif = meta.get("review_cap"), meta.get("verification")
        if name in exceptions:
            expected, why = exceptions[name]["review_cap"], f"l'exception nommée de `review_cap_exceptions` ({cfg})"
        else:
            expected, why = mapping.get(verif), f"le mapping de `verification: {verif}`"
        if verif in mapping and actual != expected:
            have, want = (f"`review_cap: {v}`" if v is not None else "aucun `review_cap`" for v in (actual, expected))
            fix = "corriger la valeur, ou mettre à jour l'exception" if name in exceptions else \
                "corriger la valeur, ou déclarer une exception nommée avec motif"
            dev(rel, line("review_cap"), f"{have} alors que {why} donne {want} : {fix}")
        if name in guarded["scopes"]:
            for key, floor in (("depth", guarded["min_depth"]), ("verification", _nfc(guarded["min_verification"]))):
                if meta.get(key) in enums[key] and enums[key].index(meta[key]) < enums[key].index(floor):
                    dev(rel, line(key), f"scope gardé : `{key}: {meta[key]}` sous le plancher `{floor}` : "
                                        "le garde-fou ne s'abaisse pas, relever la valeur")
            if actual is not None:
                dev(rel, line("review_cap"), f"scope gardé : `review_cap: {actual}` interdit : le retirer")
    for name in sorted(set(exceptions) - set(scopes)):
        dev(cfg, 1, f"exception `review_cap` sur le scope « {name} » inconnu de `{wf}/scopes/` : la retirer")
    for name in sorted(set(exceptions) & set(guarded["scopes"])):
        dev(cfg, 1, f"exception `review_cap` sur le scope gardé « {name} » : interdite, la retirer")
    for name in sorted(set(guarded["scopes"]) - set(scopes)):
        dev(cfg, 1, f"scope gardé « {name} » inconnu de `{wf}/scopes/` : corriger `guarded.scopes`")
    priority = schema["priority"]
    dups = sorted({p for p in priority if priority.count(p) > 1})
    if dups or sorted(set(priority)) != scopes:
        missing, extra = sorted(set(scopes) - set(priority)), sorted(set(priority) - set(scopes))
        detail = "; ".join(x for x in (f"absent(s) : {', '.join(missing)}" if missing else "",
                                       f"inconnu(s) : {', '.join(extra)}" if extra else "",
                                       f"en double : {', '.join(dups)}" if dups else "") if x)
        dev(cfg, 1, f"`priority` doit lister chaque scope de `{wf}/scopes/` une fois ({detail}) : corriger la liste")
    if schema["default"] not in scopes:
        dev(cfg, 1, f"`default: {schema['default']}` inconnu de `{wf}/scopes/` : corriger la valeur")
    _check_scope_view(root, wf, schema, values, dev)
    return devs


def _check_scope_view(root: Path, wf: str, schema: dict, values: dict, dev) -> None:
    """Vue `view` : ligne d'ordre, ligne « Défaut : » et tableau des axes confrontés au schéma et aux fichiers."""
    path = root / wf / schema["view"]
    file = path.relative_to(root).as_posix()
    want_order = " > ".join(f"`{p}`" for p in schema["priority"])
    orders, defaults, seen = [], [], {}
    header, in_table = 0, False
    for n, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = text.strip()
        if PRIORITY_LINE_RE.match(stripped):
            orders.append(n)
            if re.sub(r"\s*>\s*", " > ", stripped) != want_order:
                dev(file, n, f"ordre de désambiguïsation différent de `priority` : écrire {want_order}")
        m = DEFAULT_LINE_RE.match(stripped)
        if m:
            defaults.append(n)
            if m.group(1) != schema["default"]:
                dev(file, n, f"défaut « {m.group(1)} » différent de `default` : écrire `{schema['default']}`")
        if not stripped.startswith("|"):
            in_table = in_table and not stripped  # une ligne de texte clôt le tableau
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if not in_table:
            if not header and len(cells) == 4 and cells[0].lower() == "scope" \
                    and cells[1].lower().startswith("depth") \
                    and _nfc(cells[2].lower()).startswith(_nfc("vérification")) and "review_cap" in cells[3]:
                header, in_table = n, True
            continue
        if set(cells[0]) <= set("-: "):
            continue
        token = SENSOR_TOKEN_RE.search(cells[0])
        name = token.group(1) if token else cells[0]
        if len(cells) != 4:
            dev(file, n, f"ligne d'axes illisible : {len(cells)} colonne(s) pour 4 : corriger la ligne")
            continue
        if name not in values and not (root / wf / "scopes" / f"{name}.md").is_file():
            dev(file, n, f"scope « {name} » inconnu de `{wf}/scopes/` : retirer la ligne")
            continue
        if name in seen:
            dev(file, n, f"scope « {name} » déjà listé ligne {seen[name]} : retirer une des lignes")
            continue
        seen[name] = n
        meta = values.get(name)
        if meta is None:
            continue  # fichier de scope illisible, déjà signalé
        cap = SENSOR_TOKEN_RE.search(cells[3])
        for label, cell, key in (("Depth", _nfc(cells[1].strip("`* ")), "depth"),
                                 ("Vérification", _nfc(cells[2].strip("`* ")), "verification"),
                                 ("review_cap", cap.group(1) if cap else None, "review_cap")):
            if cell != meta.get(key):
                shown = meta.get(key) if meta.get(key) is not None else "(absent)"
                dev(file, n, f"« {name} » : {label} « {cell if cell is not None else '(absent)'} », "
                             f"le fichier de scope donne « {shown} » : écrire la valeur du fichier")
    if not orders:
        dev(file, 1, f"ligne d'ordre de désambiguïsation introuvable : ajouter {want_order}")
    if not defaults:
        dev(file, 1, f"ligne « Défaut : `{schema['default']}` » introuvable : l'ajouter")
    if not header:
        dev(file, 1, "tableau `Scope | Depth défaut | Vérification défaut | review_cap` introuvable : l'ajouter")
    else:
        for name in sorted(set(values) - set(seen)):
            dev(file, header, f"scope « {name} » absent du tableau des axes : ajouter sa ligne")


def _check_gate_artifacts(root: Path, wf: str, producers: dict) -> list:
    """Chaque artefact de `artefacts_requis` est produit par au moins un stage."""
    gates = (root / wf / "sensors" / "gates.md")
    if not gates.is_file():
        return []
    rel = gates.relative_to(root).as_posix()
    return [Deviation("gate-artefact", rel, line,
                      f"`{art}` exigé par la frontière « {boundary} » sans stage producteur : "
                      "ajouter l'artefact au `produces` du stage qui le produit, ou le retirer de `artefacts_requis`", wf)
            for art, (line, boundary) in gate_artifact_lines(root, wf).items() if art not in producers]


def _check_validation_authorizations(root: Path, wf: str, stages: list, producers: dict, unavailable: list) -> list:
    """Chaque stage de déploiement exige (`required: true` ou `required_on`) un artefact produit en Validation.

    Phases lues dans `deployment_phase` et `validation_phase` ; `autorisation_exempt` liste les stages
    sans action à autoriser.
    """
    deployment, validation = deployment_phase(root, wf), _phase_config(root, wf, "validation_phase")
    exempt = _config(root, wf, "autorisation_exempt")
    exempt = [] if exempt is None else exempt
    if not deployment or not validation or not (isinstance(exempt, list) and all(isinstance(s, str) for s in exempt)):
        unavailable.append(f"{wf} : `autorisation-validation` attend `deployment_phase`, `validation_phase` "
                           "et, si présent, une liste de slugs `autorisation_exempt`")
        return []
    devs: list = []
    for st in stages:
        if st.folder != deployment or st.slug in exempt:
            continue
        needed = {a for a, required in st.consumed() if required} | set(st.required_on())
        if not any(p.folder == validation for art in needed for p in producers.get(art, [])):
            devs.append(Deviation(
                "autorisation-validation", st.rel, st.meta_lines.get("consumes", 1),
                f"aucun artefact de la phase `{validation}` exigé : ajouter à `consumes` l'artefact "
                "d'autorisation (`required: true` ou `required_on`)", st.workflow, st.folder))
    return devs


def _agent_names(root: Path, wf: str) -> set:
    names: set = set()
    for folder in (root / wf / "agents", root / "common" / "agents"):
        for p in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            if p.name.lower() == "readme.md":
                continue
            head = "\n".join(p.read_text(encoding="utf-8").splitlines()[:20])
            m = re.search(r'^display_name:\s*"?([^"\n]+?)"?\s*$', head, re.MULTILINE)
            if m:
                names.add(m.group(1).strip())
    return names


def _check_agents(root: Path, wf: str, stages: list, unavailable: list) -> list:
    """`lead_agent`, `reviewer` et `support_agents` désignent un agent défini (`display_name`)."""
    names = _agent_names(root, wf)
    if not names:
        unavailable.append(f"{wf} : aucun `display_name` sous {wf}/agents/ ni common/agents/")
        return []
    devs: list = []
    for st in stages:
        refs: list = []
        for key in ("lead_agent", "reviewer", "support_agents"):
            raw = st.meta.get(key)
            for item in raw if isinstance(raw, list) else [raw]:
                if isinstance(item, str):
                    refs += [(key, part.strip()) for part in item.split(",")]
        for key, name in refs:
            if name.lower() not in NO_AGENT and name not in names:
                devs.append(Deviation("agent-inconnu", st.rel, st.meta_lines.get(key, 1),
                                      f"`{key}` : agent « {name} » inconnu : corriger le nom ou ajouter l'agent à {wf}/agents/",
                                      wf, st.folder))
    return devs


def _check_adr_refs(root: Path, wf: str) -> list:
    """Aucun numéro ni lien d'ADR dans les fichiers du workflow (le lien vit dans `decisions/`)."""
    base = root / wf
    devs: list = []
    for p in sorted(base.rglob("*")):
        rel_parts = p.relative_to(base).parts
        if (not p.is_file() or p.suffix not in (".md", ".json") or p.name.lower() == "readme.md"
                or rel_parts[0] in ("scripts", "__pycache__")):
            continue
        for n, text in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            hit = ADR_REF_RE.search(text)
            if hit:
                devs.append(Deviation("adr-dans-workflow", p.relative_to(root).as_posix(), n,
                                      f"numéro ou lien d'ADR « {hit.group(0)} » : retirer la référence "
                                      "(le lien composant → ADR vit dans `decisions/`)", wf))
    return devs


def _check_conductor(root: Path, wf: str, stages: list, unavailable: list) -> list:
    """Le tableau des phases du conducteur (`conductor`) liste exactement les stages, sous la phase de leur dossier."""
    rel = _config(root, wf, "conductor")
    path = root / wf / rel if isinstance(rel, str) and rel else None
    if path is None or not path.is_file():
        unavailable.append(f"{wf} : `conductor` absent ou introuvable (chemin relatif au workflow)")
        return []
    file = path.relative_to(root).as_posix()
    listed: dict = {}  # slug -> (phase du lien, n° de ligne)
    header = False
    for n, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not text.startswith("|"):
            if header and text.strip():
                break  # fin du tableau
            continue
        if not header:
            cells = [c.strip().lower() for c in text.strip().strip("|").split("|")]
            header = bool(cells) and cells[0].startswith("phase") and any(c.startswith("stage") for c in cells)
            continue
        for phase, slug in CONDUCTOR_LINK_RE.findall(text):
            listed.setdefault(slug, (phase, n))
    if not header:
        unavailable.append(f"{wf} : tableau des phases introuvable dans {file} (en-tête « Phase » et « Stages »)")
        return []
    devs: list = []
    by_slug = {s.slug: s for s in stages}
    for st in stages:
        if st.slug not in listed:
            devs.append(Deviation("conducteur-stages", file, 1,
                                  f"stage « {st.slug} » absent du tableau des phases : l'ajouter sous « {st.folder} »", wf, st.folder))
        elif listed[st.slug][0] != st.folder:
            phase, n = listed[st.slug]
            devs.append(Deviation("conducteur-stages", file, n,
                                  f"stage « {st.slug} » listé sous « {phase} » mais sa fiche est dans « {st.folder} » : "
                                  "corriger le tableau", wf, st.folder))
    for slug, (_, n) in listed.items():
        if slug not in by_slug:
            devs.append(Deviation("conducteur-stages", file, n,
                                  f"« {slug} » listé dans le tableau des phases sans fiche de stage : le retirer", wf))
    return devs


def _check_readme_refs(root: Path, wf: str) -> list:
    """Aucun fichier du workflow ni de `common/agents/` ne renvoie à un `README.md`.

    Signalés : lien vers un README existant, chemin avec dossier désignant un README existant, chemin qualifié par
    le nom du workflow.
    """
    qualified = re.compile(rf"(?<![\w./-]){re.escape(wf)}/[^\s`'\")(\]]*README\.md\b")
    devs: list = []
    for base in (root / wf, root / "common" / "agents"):
        for p in sorted(base.rglob("*")):
            rel_parts = p.relative_to(base).parts
            if (not p.is_file() or p.suffix not in (".md", ".json", ".py") or p.name.lower() == "readme.md"
                    or "__pycache__" in rel_parts or "tests" in rel_parts):
                continue
            for n, text in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                hit = _readme_hit(root, p, text, qualified)
                if hit:
                    devs.append(Deviation("readme-reference", p.relative_to(root).as_posix(), n,
                                          f"renvoi à un README « {hit} » : le README est hors workflow, "
                                          "renvoyer vers le protocole qui porte le contrat", wf))
    return devs


def _readme_hit(root: Path, path: Path, text: str, qualified: re.Pattern) -> str | None:
    """Renvoi à un README porté par la ligne `text` du fichier `path`, ou None.

    Un chemin sans lien est résolu depuis le dossier du fichier puis chacun de ses parents, jusqu'à la racine ; la
    casse du nom `README.md` est ignorée.
    """
    hit = qualified.search(text)
    if hit:
        return hit.group(0)
    for target in MD_LINK_TARGET_RE.findall(text):
        if Path(target).name.lower() == "readme.md" and (path.parent / target).resolve().is_file():
            return target
    folders = [f for f in path.parents if f == root or root in f.parents]
    return next((t for t in README_PATH_RE.findall(text)
                 if any((f / t).with_name("README.md").is_file() for f in folders)), None)


def _check_route_producers(st: Stage, art: str, required: bool, prods: list, line: int, add) -> None:
    """Producteur d'un artefact consommé absent de `requires_stage` : il doit être dans les voies.

    Obligatoire : dans chaque voie. Facultatif : dans au moins une voie. `required_on` : dans chaque
    voie listée.
    """
    names = ", ".join(p.slug for p in prods)
    routes = st.routes()
    at = st.meta_lines.get("requires_stage_any_of", st.meta_lines.get("requires_stage", line))
    if not routes:
        add("consumes-requires", st, st.meta_lines.get("requires_stage", line),
            f"`{art}` consommé sans `requires_stage` sur son producteur ({names}) : "
            "ajouter le producteur à `requires_stage` ou supprimer l'artefact de `consumes`")
        return
    covering = {v for v, slugs in routes.items() if any(p.slug in slugs for p in prods)}
    on = [v for v in st.required_on().get(art, []) if v in routes]
    if on:
        missing = [v for v in on if v not in covering]
        if missing:
            add("consumes-requires", st, at,
                f"`{art}` obligatoire sur la voie {', '.join(missing)} sans producteur ({names}) dans cette voie : "
                "ajouter le producteur à la voie ou retirer la voie de `required_on`")
    elif required:
        missing = [v for v in routes if v not in covering]
        if missing:
            add("consumes-requires", st, at,
                f"`{art}` obligatoire sans producteur ({names}) dans la voie {', '.join(missing)} : "
                "ajouter le producteur à chaque voie ou passer l'artefact en `required: false` avec `required_on`")
    elif not covering:
        add("consumes-requires", st, at,
            f"`{art}` consommé sans producteur ({names}) dans `requires_stage` ni dans une voie : "
            "ajouter le producteur à une voie ou supprimer l'artefact de `consumes`")


def _check_routes(st: Stage, add) -> None:
    """Forme et cohérence de `requires_stage_any_of` et de `required_on`."""
    raw = st.meta.get("requires_stage_any_of")
    line = st.meta_lines.get("requires_stage_any_of", 1)
    routes = st.routes()
    if raw is not None:
        if not isinstance(raw, dict) or len(routes) != len(raw):
            add("voie-invalide", st, line, "`requires_stage_any_of` attend un mapping {voie: [slug, ...]}")
        elif len(routes) < 2:
            add("voie-invalide", st, line, "moins de deux voies : utiliser `requires_stage`")
        for name, slugs in routes.items():
            if not slugs:
                add("voie-invalide", st, line, f"voie « {name} » vide")
            for other, others in routes.items():
                if name < other and slugs and set(slugs) == set(others):
                    add("voie-invalide", st, line, f"voies « {name} » et « {other} » identiques")
            for slug in slugs:
                if slug in st.requires():
                    add("voie-invalide", st, line,
                        f"« {slug} » dans `requires_stage` et dans la voie « {name} » : garder une seule déclaration")
    entries = {str(i["artifact"]): i for i in _as_list(st.meta.get("consumes"))
               if isinstance(i, dict) and i.get("artifact") and "required_on" in i}
    for art, item in entries.items():
        at = st.meta_lines.get("consumes", 1)
        names = item["required_on"]
        if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
            add("voie-invalide", st, at, f"`{art}` : `required_on` attend une liste non vide de voies")
            continue
        if item.get("required") is True:
            add("voie-invalide", st, at, f"`{art}` : `required_on` avec `required: true` : passer `required` à false")
        for n in names:
            if n not in routes:
                add("voie-invalide", st, at, f"`{art}` : `required_on` nomme la voie inconnue « {n} »")


def _check_scopes(st: Stage, by_slug: dict, producers: dict, route_scopes: dict, add) -> None:
    """Prérequis, artefacts obligatoires et voies actifs sous chaque scope du stage (`scopes` déclaré)."""
    scopes = st.scopes()
    if scopes is None:
        return
    line_req = st.meta_lines.get("requires_stage", 1)
    line_consumes = st.meta_lines.get("consumes", 1)
    line_routes = st.meta_lines.get("requires_stage_any_of", line_req)
    for ref in st.requires():
        prod = by_slug.get(ref)
        lost = [x for x in scopes if prod and not prod.active_under(x)]
        if lost:
            add("scope-prerequis", st, line_req,
                f"« {ref} » requis mais inactif sous {_names(lost)} : ajouter ces scopes aux `scopes` de « {ref} », "
                f"déplacer « {ref} » dans une voie, ou les retirer des `scopes` du stage")
    for art, required in st.consumed():
        prods = [p for p in producers.get(art, []) if p is not st]
        lost = [x for x in scopes if prods and not any(p.active_under(x) for p in prods)]
        if required and lost:
            add("scope-prerequis", st, line_consumes,
                f"`{art}` obligatoire sans producteur actif sous {_names(lost)} ({', '.join(p.slug for p in prods)}) : "
                "ajouter ces scopes aux `scopes` du producteur, ou les retirer des `scopes` du stage")
    required_on = st.required_on()
    for route, slugs in st.routes().items():
        mapped = [x for x in _as_list(route_scopes.get(route)) if isinstance(x, str)]
        absent = [x for x in mapped if x not in scopes]
        if absent:
            add("voie-scope", st, line_routes,
                f"voie « {route} » : {_names(absent)} absent de `scopes` : ajouter ces scopes aux `scopes` "
                f"ou supprimer la voie « {route} »")
        for slug in slugs:
            prod = by_slug.get(slug)
            lost = [x for x in mapped if prod and not prod.active_under(x)]
            if lost:
                add("scope-prerequis", st, line_routes,
                    f"voie « {route} » : « {slug} » inactif sous {_names(lost)} : ajouter ces scopes aux `scopes` "
                    f"de « {slug} » ou supprimer « {slug} » de la voie")
        carried = [a for a, required in st.consumed() if required or route in required_on.get(a, [])]
        if not any(p.slug in slugs for a in carried for p in producers.get(a, [])):
            add("voie-artefact", st, line_consumes,
                f"voie « {route} » sans artefact obligatoire produit par ses stages : ajouter « {route} » au "
                "`required_on` d'un artefact de `consumes` ou supprimer la voie")


def _names(items: list) -> str:
    return ", ".join(f"« {x} »" for x in items)


def _check_gate_par_scope(st: Stage, add) -> None:
    """`gate_par_scope` : mapping {scope: none|conditional}, scopes déclarés par la fiche, gate de la fiche non `none`."""
    if "gate_par_scope" not in st.meta:
        return
    line = st.meta_lines.get("gate_par_scope", 1)
    raw = st.meta["gate_par_scope"]
    if not isinstance(raw, dict) or not raw:
        add("frontmatter", st, line, "`gate_par_scope` attend un mapping non vide {scope: none|conditional}")
        return
    if str(st.meta.get("human_gate", "none")) == "none":
        add("frontmatter", st, line, "`gate_par_scope` sans objet : `human_gate` vaut `none`, retirer le champ")
    scopes = st.scopes()
    for scope, value in raw.items():
        if value not in GATE_SCOPE_VALUES:
            add("frontmatter", st, line,
                f"`gate_par_scope` : valeur « {value} » pour `{scope}` inconnue : remplacer par {', '.join(GATE_SCOPE_VALUES)}")
        if scopes is not None and scope not in scopes:
            add("frontmatter", st, line, f"`gate_par_scope` : scope `{scope}` absent de `scopes` : l'ajouter ou retirer l'entrée")


def _check_scopes_alleges(st: Stage, add) -> None:
    """`scopes_alleges` : liste non vide sans doublon, scopes déclarés par la fiche, chacun cité dans le corps."""
    if "scopes_alleges" not in st.meta:
        return
    line = st.meta_lines.get("scopes_alleges", 1)
    raw = st.meta["scopes_alleges"]
    if not isinstance(raw, list) or not raw or not all(isinstance(x, str) for x in raw):
        add("frontmatter", st, line, "`scopes_alleges` attend une liste non vide de scopes [<scope>, ...]")
        return
    scopes = st.scopes()
    body = "\n".join(text for _, text in st.body)
    for scope in dict.fromkeys(raw):
        if raw.count(scope) > 1:
            add("frontmatter", st, line, f"`scopes_alleges` : scope `{scope}` en double : retirer le doublon")
        if scopes is not None and scope not in scopes:
            add("frontmatter", st, line, f"`scopes_alleges` : scope `{scope}` absent de `scopes` : l'ajouter ou retirer l'entrée")
        if f"`{scope}`" not in body:
            add("frontmatter", st, line,
                f"`scopes_alleges` : scope `{scope}` jamais cité dans le corps : décrire l'allègement "
                "dans les Steps, ou retirer l'entrée")


def _check_gate_ceiling(st: Stage, ceilings: dict, exceptions: dict, add) -> None:
    """`human_gate` au plus égal au plafond de la phase (ou à l'exception déclarée pour le stage)."""
    gate = st.meta.get("human_gate")
    ceiling = exceptions.get(st.slug, ceilings.get(st.folder))
    if gate not in GATES or ceiling not in GATES or GATES.index(gate) <= GATES.index(ceiling):
        return
    add("gate-plafond", st, st.meta_lines.get("human_gate", 1),
        f"human_gate « {gate} » au-dessus du plafond « {ceiling} » ({st.folder}) : abaisser à « {ceiling} » ou moins, "
        "ou déclarer l'exception dans `gate_exceptions`")


def _check_imports(st: Stage, secs: dict, known: set, add) -> None:
    """`Imports:` de `## Sensors` = `sensors:` du front-matter (`none` si vide)."""
    declared = [s for s in _as_list(st.meta.get("sensors")) if isinstance(s, str)]
    line, text = next(((n, m.group(1)) for n, t in secs.get("Sensors", []) if (m := IMPORTS_RE.match(t))), (None, None))
    if text is None:
        if declared:
            add("imports-miroir", st, st.meta_lines.get("sensors", 1),
                f"ligne `Imports:` absente de `## Sensors` : ajouter {', '.join(f'`{d}`' for d in declared)}")
        return
    listed = [t for t in SENSOR_TOKEN_RE.findall(re.sub(r"\([^)]*\)", "", text)) if t in known or t in declared]
    for sid in declared:
        if sid not in listed:
            add("imports-miroir", st, line, f"`{sid}` dans `sensors:` absent de `Imports:` : ajouter à `Imports:`")
    for sid in dict.fromkeys(listed):
        if sid not in declared:
            add("imports-miroir", st, line,
                f"`{sid}` dans `Imports:` absent de `sensors:` : supprimer de `Imports:` ou ajouter à `sensors:`")


def _apply_tolerated(root: Path, wf: str, devs: list) -> list:
    """Retire les écarts listés dans `tolerated` ; signale les entrées mal formées ou sans écart."""
    entries = _config(root, wf, "tolerated")
    if entries is None:
        return devs
    cfg = (root / wf / "common" / "stage-lint.json").relative_to(root).as_posix()
    extra, kept, matched = [], list(devs), set()

    def flag(msg: str) -> None:
        extra.append(Deviation("tolerance", cfg, 1, msg, wf))

    if not isinstance(entries, list):
        flag("`tolerated` attend une liste de {rule, stage, reason} : corriger ou supprimer la clé")
        return devs + extra
    for i, entry in enumerate(entries):
        ok = isinstance(entry, dict) and all(isinstance(entry.get(k), str) and entry[k].strip()
                                             for k in ("rule", "stage", "reason"))
        if not ok:
            flag(f"`tolerated`[{i}] : `rule`, `stage` et `reason` (non vides) attendus : compléter ou supprimer l'entrée")
            continue
        hits = [d for d in devs if d.rule == entry["rule"] and Path(d.file).stem == entry["stage"]]
        if not hits:
            flag(f"`tolerated`[{i}] : aucun écart « {entry['rule']} » sur « {entry['stage']} » : supprimer l'entrée")
        matched.update(id(d) for d in hits)
    return [d for d in kept if id(d) not in matched] + extra


def _ancestors(st: Stage, by_slug: dict) -> set:
    seen, todo = set(), list(st.all_requires())
    while todo:
        slug = todo.pop()
        if slug in seen or slug not in by_slug:
            continue
        seen.add(slug)
        todo.extend(by_slug[slug].all_requires())
    return seen


def _is_before(producer: Stage, consumer: Stage, by_slug: dict, phases: list) -> bool:
    """Le producteur précède le consommateur : phase antérieure, ou même phase sans inversion.

    Dans une même phase, l'ordre vient de `requires_stage` ; un producteur qui dépend (même
    indirectement) du consommateur est une inversion. Un producteur sans lien d'ordre n'est
    pas une inversion : `consumes-requires` le signale.
    """
    pi, ci = _phase_index(producer.phase, phases), _phase_index(consumer.phase, phases)
    if pi != ci:
        return pi < ci
    return consumer.slug not in _ancestors(producer, by_slug)


def _phase_index(phase: str, phases: list) -> int:
    return phases.index(phase) if phase in phases else len(phases)


def _check_observer(st: Stage, secs: dict, add) -> None:
    gate = st.meta.get("human_gate")
    if gate != "none":
        add("observer-gate", st, st.meta_lines.get("human_gate", 1), f"human_gate « {gate} » : attendu `none`")
    for name in ("Steps", "Sensors"):
        for n, text in secs.get(name, []):
            hit = QUESTION_RE.search(text)
            if hit:
                add("observer-question", st, n, f"interrogation de l'humain : « {hit.group(0)} »")
    for n, text in secs.get("Learn", []):
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            if REMONTEE_RE.search(sentence) and not NEGATION_RE.search(sentence):
                add("observer-learn", st, n, "`## Learn` avec remontée : le journal seul est permis")
                break


def _check_guards(st: Stage, steps: list, add) -> None:
    action = None
    for n, title in headings(steps):
        short = re.split(r"\s[—–-]\s", title, maxsplit=1)[-1]
        if GUARD_RE.search(short):
            if action:
                add("garde-fou-ordre", st, n, f"« {short} » placé après l'action « {action} »")
        elif ACTION_RE.match(short):
            action = action or short


def _check_links(st: Stage, cache: dict, root: Path, add) -> None:
    for n, text in _outside_fences(st.body):
        for target in LINK_RE.findall(re.sub(r"`[^`]*`", "x", text)):
            if re.match(r"^(?:[a-z][a-z0-9+.-]*:)", target):
                continue
            path_part, _, frag = target.partition("#")
            dest = (st.path.parent / path_part).resolve() if path_part else st.path
            if not dest.exists():
                add("renvoi-invalide", st, n, f"fichier introuvable : {target}")
            elif frag and dest.suffix == ".md" and frag not in anchors(dest, cache):
                add("renvoi-invalide", st, n, f"ancre introuvable : {target}")


# --------------------------------------------------------------------------- #
# Sortie
# --------------------------------------------------------------------------- #

def report(stages: list, devs: list, unavailable: list, fmt: str) -> str:
    if fmt == "json":
        return json.dumps({
            "stages": len(stages),
            "verdict": "unavailable" if unavailable else ("gap" if devs else "ok"),
            "unavailable": unavailable,
            "deviations": [d.to_dict() for d in devs],
        }, ensure_ascii=False, indent=2)
    out = [f"⛔ indisponible : {m}" for m in unavailable]
    if devs:
        out.append(f"⚠️ écart : {len(devs)} sur {len(stages)} stage(s)")
        for rule in RULES:
            group = [d for d in devs if d.rule == rule]
            if group:
                out.append(f"\n[{rule}] {len(group)}")
                out += [f"  {d.file}:{d.line} — {d.message}" for d in group]
    elif not unavailable:
        out.append(f"✅ conforme : {len(stages)} stage(s), aucun écart")
    return "\n".join(out)


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description="Contrôle de cohérence des fiches de stage des workflows")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="racine du dépôt")
    ap.add_argument("--workflow", action="append", metavar="W", help="workflow à contrôler (répétable ; défaut : tous)")
    ap.add_argument("--phase", help="limite le rapport aux fiches d'une phase")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--strict", action="store_true", help="code 1 en cas d'écart ou de ⛔ (CI, hook)")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    stages, devs, unavailable = lint(root, args.workflow)
    if args.phase:
        stages = [s for s in stages if s.folder == args.phase]
        devs = [d for d in devs if d.phase == args.phase]
    print(report(stages, devs, unavailable, args.format))
    if args.strict:
        return 1 if devs or unavailable else 0
    strict = {wf for wf in (args.workflow or workflows_of(root)) if strict_workflow(root, wf)}
    blocked = any(d.workflow in strict for d in devs) or any(u.split(" :", 1)[0] in strict for u in unavailable)
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
