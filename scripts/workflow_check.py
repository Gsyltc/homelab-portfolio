#!/usr/bin/env python3
"""Contrôle final d'un workflow : couche 1 (script). Un workflow à la fois.

  workflow_check.py <workflow> [--root R] [--base REF] [--format text|json] [--reference RAPPORT]

Enchaîne les contrôles existants (`stage_lint`, `validate_agents`, `adr_index.py check`, `adr_links`) et ajoute : liens relatifs, fichiers non référencés, cloisonnement entre workflows, sécurité
heuristique, règles de rédaction mécanisables (dont, pour `core`, les commandes d'outil hors `plateforme.md`
et hors de ses exemptions : harnais `python3`, Git local), ADR actives qui touchent les fichiers modifiés.

Verdicts par contrôle : ✅ conforme, ⚠️ avis (signalé, ne bloque pas), ⛔ bloquant, `indisponible`
(contrôle non exécutable : jamais compté ✅). Code retour : 0 sans ⛔ ni indisponible, 1 si ⛔,
2 si indisponible sans ⛔, 3 si le workflow est inconnu.

Affiche aussi le verdict (`conforme` ou `bloque`) et un indice de conformité indicatif (0 à 100, poids
`DOMAINES`), qui ne change jamais le verdict ni le code retour. `--reference` compare l'indice à celui
d'un rapport `--format json` précédent du même workflow. Skills et plugins sont hors périmètre.
Seuls les scripts de contrôle sont lancés : aucune suite de tests n'est exécutée.

Ce script ne remplace pas les revues indépendantes de cohérence et de sécurité (couche 2) : il ne
porte, ne remplace ni ne conditionne la revue de sécurité. Seule écriture : l'index local des ADR quand il
est absent (`decisions/index/`, ignoré par git). Aucun réseau. Un fichier illisible rend le contrôle
concerné `indisponible`.
Python >= 3.9, bibliothèque standard seule.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

# Les scripts d'ADR appartiennent à la skill de rédaction d'ADR.
ADR_SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/architecture-assistant/skills/create-architecture-decision-record/scripts"
ADR_INDEX = str(ADR_SCRIPTS / "adr_index.py")
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(str(ADR_SCRIPTS))

import adr_index  # noqa: E402
import adr_links  # noqa: E402
import stage_lint  # noqa: E402

WORKFLOWS = ("core", "homelab", "matching-cv-ao")
SUFFIXES = (".md", ".json", ".py")
SKIP_DIRS = {"__pycache__", "tests", "node_modules", ".git"}
OK, AVIS, BLOQUANT, INDISPONIBLE = "ok", "avis", "bloquant", "indisponible"
ICON = {OK: "✅", AVIS: "⚠️", BLOQUANT: "⛔", INDISPONIBLE: "⛔ indisponible"}
MAX_LINES = 500
MAX_DETAILS = 12
TIMEOUT = 600
MAX_REFERENCE_BYTES = 2_000_000
# Indice : poids par domaine (total 100) et contrôles du domaine. `adr-actives-concernees` n'en fait pas partie.
DOMAINES = {
    "graphe": (35, ("stage-lint", "liens", "fichiers-non-references", "cloisonnement")),
    "adr": (25, ("adr-index", "adr-liens")),
    "agents": (20, ("agents",)),
    "redaction": (10, ("redaction",)),
    "securite": (10, ("securite",)),
}
VALEURS = {OK: 1.0, AVIS: 0.5}  # bloquant et indisponible : 0

LINK = re.compile(r"\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`\n]*`")
SECRETS = (
    re.compile(r"(?i)(api[_-]?key|secret|token|passw(?:or)?d)\s*[:=]\s*['\"]?[A-Za-z0-9/+_\-]{16,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
)
PLACEHOLDER = re.compile(r"(?i)exemple|example|placeholder|<[^>]+>|\$\{|xxxx")
UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
DESTRUCTIVE = re.compile(
    r"(?i)\brm\s+-[a-z]*r[a-z]*f|\bgit\s+reset\s+--hard|\bgit\s+push\s+(?:\S+\s+)*(?:--force|-f)\b"
    r"|\bdrop\s+(?:table|database)\b|\bterraform\s+destroy\b|\bdocker\s+system\s+prune"
)
GUARD = re.compile(r"(?i)interdit|jamais|never|ne\s+pas|sans\s+accord|accord|autoris|confirm|validation|valid[ée]|humain|refus|bloqu")
GENERATION = re.compile(r"(?i)\b(?:généré|generated)\s+(?:par|by|automatiquement|automatically)\b|co-authored-by")
PLATFORM = re.compile(r"(?i)\bmultica\b(?!\.\w)|mention://|\b(?:in_progress|in_review|trigger_outcomes)\b"
                      r"|`(?:blocked|cancelled|todo|done|backlog|coalesced|deferred)`")
ADR_REF = re.compile(r"(?i)\bADR[- ]?\d{2,4}\b|decisions/\d{4}")
# Commandes d'outil hors `plateforme.md` (liste fermée, casse exacte : « Git » en prose n'est pas une commande).
# Exemptions de `plateforme.md` (§ Règle) : harnais local `python3` (scripts de `core/scripts/`, `core/sensors/`,
# skill `laya`, racine `$CORE_HOME`) et Git local de mise à disposition (sans publication, suppression ni réécriture).
COMMAND = re.compile(
    r"(?<![\w/.$-])(?:/(?:[\w.-]+/)*)?(?P<tool>python3?|git|gh|curl|wget|npm|npx|pip3?|docker|kubectl|helm|terraform|aws|az|ssh|scp"
    r"|rsync|node|bash|sh|make|lark-cli)[ \t]+(?P<rest>[-\"'$<{\w./].*)")
HARNESS_SCRIPT = re.compile(
    r"""^["']?(?:\$\{?CORE_HOME[^/"'\s]*/)?core/(?:scripts|sensors)/[\w./-]+\.py\b"""
    r"|^<scripts/ de la skill laya>/[\w.-]+\.py\b")
COMMAND_WORKFLOWS = ("core",)  # workflows dont `plateforme.md` porte la règle et ces exemptions (neutralité de `core`)
GIT_LOCAL = ("add", "apply", "commit", "branch", "switch", "checkout", "status", "diff", "log", "show")
GIT_FORBIDDEN = re.compile(r"(?:^|\s)(?:--amend|--force|-f|-d|-D|--delete|--hard|--no-verify)\b")
CHAIN = re.compile(r";|&|\||\$\(|<\(|`")  # chaque commande d'une chaîne est contrôlée seule


@dataclass
class Check:
    name: str
    verdict: str = OK
    summary: str = ""
    details: list = field(default_factory=list)

    def add(self, level: str, text: str) -> None:
        self.details.append((level, text))
        if level == BLOQUANT:
            self.verdict = BLOQUANT
        elif level == INDISPONIBLE and self.verdict != BLOQUANT:
            self.verdict = INDISPONIBLE
        elif level == AVIS and self.verdict == OK:
            self.verdict = AVIS

    def unavailable(self, why: str) -> "Check":
        if self.verdict != BLOQUANT:
            self.verdict = INDISPONIBLE
        self.summary = why
        return self

    def to_dict(self) -> dict:
        return {"check": self.name, "verdict": self.verdict, "summary": self.summary,
                "details": [{"level": lv, "text": t} for lv, t in self.details]}


def files_of(root: Path, wf: str, suffixes=SUFFIXES) -> list:
    base = root / wf
    out = []
    for p in sorted(base.rglob("*")):
        if not p.is_file() or p.suffix not in suffixes:
            continue
        if SKIP_DIRS & set(p.relative_to(base).parts):
            continue
        out.append(p)
    return out


def rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def read(p: Path):
    """Texte du fichier, ou None s'il est illisible (le contrôle appelant doit alors devenir indisponible)."""
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def read_for(c: "Check", root: Path, p: Path) -> str:
    """Lit un fichier pour un contrôle ; illisible : `indisponible` pour ce contrôle, texte vide."""
    text = read(p)
    if text is None:
        c.add(INDISPONIBLE, f"{rel(root, p)} : fichier illisible (UTF-8 attendu), contrôle impossible")
        return ""
    return text


def is_readme(p: Path) -> bool:
    return p.name.lower() == "readme.md"


def run(cmd: list, cwd: Path, timeout: int = TIMEOUT):
    """(code, sortie) ou (None, raison) si la commande ne peut pas s'exécuter."""
    try:
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
    except FileNotFoundError as exc:
        return None, f"commande introuvable : {exc.filename}"
    except subprocess.TimeoutExpired:
        return None, f"délai dépassé ({timeout} s)"
    return r.returncode, (r.stdout + r.stderr).strip()


def tail(text: str, n: int = 6) -> list:
    return [ln for ln in text.splitlines() if ln.strip()][-n:]


# --- contrôles existants ---------------------------------------------------------------------------

def check_stage_lint(root: Path, wf: str) -> Check:
    c = Check("stage-lint")
    if not (root / wf / "common" / "stages").is_dir():
        return c.unavailable(f"aucun `{wf}/common/stages/`")
    stages, devs, unavailable = stage_lint.lint_workflow(root, wf)
    level = BLOQUANT if stage_lint.strict_workflow(root, wf) else AVIS
    for d in devs:
        c.add(level, f"{d.file}:{d.line} [{d.rule}] {d.message}")
    for u in unavailable:
        c.add(INDISPONIBLE, u)
    c.summary = f"{len(stages)} stage(s), {len(devs)} écart(s)" + ("" if level == BLOQUANT else " (workflow non strict)")
    return c


def check_agents(root: Path, wf: str) -> Check:
    c = Check("agents")
    files = sorted(p for p in (root / wf / "agents").glob("*.md") if not is_readme(p))
    shared = sorted((root / "common" / "agents").glob("*.md")) if (root / "common" / "agents").is_dir() else []
    files = [rel(root, p) for p in files + [p for p in shared if not is_readme(p)]]
    if not files:
        return c.unavailable(f"aucun agent sous `{wf}/agents/`")
    code, out = run([sys.executable, "scripts/validate_agents.py", *files], root)
    if code is None or "PyYAML requis" in out:
        return c.unavailable(out if code is None else "PyYAML requis (pip install pyyaml)")
    c.summary = (tail(out, 1) or [""])[0]
    if code != 0:
        for ln in out.splitlines():
            if ln.strip() and not ln.startswith("-" * 10):
                c.add(BLOQUANT, ln.strip())
    return c


def ensure_adr_index(root: Path) -> str:
    """Seule écriture du script : crée l'index local absent. Renvoie la mention à afficher."""
    index = root / "decisions" / "index"
    if index.exists() or not (root / "decisions").is_dir():
        return ""
    code, _ = run([sys.executable, ADR_INDEX, "reconstituer", "--root", "."], root)
    return "index reconstitué" if code == 0 else ""


def check_adr_index(root: Path, wf: str) -> Check:
    c = Check("adr-index")
    if not (root / "decisions" / "index").is_dir():
        return c.unavailable("index local des ADR absent (`decisions/index/`) : le reconstituer")
    code, out = run([sys.executable, ADR_INDEX, "check", "--root", ".", "--portee", wf], root)
    if code is None:
        return c.unavailable(out)
    c.summary = (tail(out, 1) or [""])[0]
    for ln in out.splitlines():
        if ln.strip() and code != 0:
            c.add(BLOQUANT, ln.strip())
        elif ln.lower().startswith(("avertissement", "⚠")):
            c.add(AVIS, ln.strip())
    return c


def check_adr_links(root: Path, wf: str) -> Check:
    c = Check("adr-liens")
    if not (root / "decisions" / "index").is_dir():
        return c.unavailable("index local des ADR absent : ADR du workflow inconnues")
    try:
        only = controlled_adrs(root, wf)
    except (OSError, UnicodeDecodeError):
        return c.unavailable("`decisions/` illisible")
    count, broken, unavailable = adr_links.check(root, only=only)
    for text in broken:
        c.add(BLOQUANT, text)
    for text in unavailable:
        c.add(INDISPONIBLE, text)
    c.summary = f"{len(only)} ADR `{wf}`, {count} lien(s) relatif(s) vérifié(s)"
    return c


def controlled_adrs(root: Path, wf: str) -> set:
    """Noms des fichiers de `decisions/` à contrôler : ADR du workflow et communes, plus tout `.md` non
    reconnu comme ADR (sans `## Status`, mal nommé) : il ne doit pas échapper au contrôle."""
    source = adr_index.Source(root)
    known = {a.name for a in source.adrs()}
    other = {p.name for p in (root / "decisions").glob("*.md") if p.name.lower() != "readme.md"} - known
    return {a.name for a in adr_index.workflow_adrs(source, wf)} | other


# --- contrôles propres au script -------------------------------------------------------------------

def _prose_lines(text: str):
    """(numéro, ligne) hors blocs de code délimités, code en ligne retiré."""
    fenced = False
    for i, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            yield i, INLINE_CODE.sub("", line)


def check_links(root: Path, wf: str) -> Check:
    c = Check("liens")
    n = 0
    for p in files_of(root, wf, (".md",)):
        for i, line in _prose_lines(read_for(c, root, p)):
            for target in LINK.findall(line):
                if re.match(r"(?i)(https?:|mailto:|#|<|\$)", target):
                    continue
                path = target.split("#", 1)[0].split("?", 1)[0]
                if not path or "/" not in path and "." not in path:
                    continue
                n += 1
                try:
                    exists = (p.parent / path).resolve().exists()
                except (ValueError, OSError):
                    c.add(INDISPONIBLE, f"{rel(root, p)}:{i} lien non vérifiable : {target!r}")
                    continue
                if not exists:
                    c.add(BLOQUANT, f"{rel(root, p)}:{i} lien cassé : {target}")
    c.summary = f"{n} lien(s) relatif(s) vérifié(s)"
    return c


def check_orphans(root: Path, wf: str) -> Check:
    c = Check("fichiers-non-references")
    corpus = {p: read_for(c, root, p) for p in files_of(root, wf) if not is_readme(p)}
    groups = (("agents", "agent"), ("scopes", "scope"), ("common/protocols", "protocole"), ("sensors/sensors", "sensor"))
    n = 0
    for sub, label in groups:
        for p in sorted((root / wf / sub).glob("*.md")) if (root / wf / sub).is_dir() else []:
            if is_readme(p) or p.stem.startswith("_"):
                continue
            names = [p.stem]
            m = re.search(r'^display_name:\s*"?([^"\n]+?)"?\s*$', corpus.get(p) or read_for(c, root, p), re.M)
            if m:
                names.append(m.group(1))
            n += 1
            pat = re.compile("|".join(r"(?<![\w-])" + re.escape(x) + r"(?![\w-])" for x in names))
            if not any(pat.search(t) for q, t in corpus.items() if q != p):
                c.add(AVIS, f"{rel(root, p)} : {label} non référencé par un autre fichier du workflow")
    c.summary = f"{n} fichier(s) examiné(s)"
    return c


def check_partition(root: Path, wf: str) -> Check:
    c = Check("cloisonnement")
    others = [w for w in WORKFLOWS if w != wf]
    alt = "|".join(re.escape(w) for w in others)
    path_re = re.compile(rf"(?<![\w.\-])(?:\.\./)*(?:{alt})/(?:common|agents|rules|scopes|sensors|scripts|decisions|README)")
    for p in files_of(root, wf):
        if is_readme(p):
            continue
        for i, line in enumerate(read_for(c, root, p).splitlines(), 1):
            m = path_re.search(line)
            if m:
                c.add(BLOQUANT, f"{rel(root, p)}:{i} renvoi vers un autre workflow : {m.group(0)}…")
            for target in LINK.findall(line):
                if re.match(r"(?i)(https?:|mailto:|#)", target):
                    continue
                try:
                    dest = (p.parent / target.split("#", 1)[0]).resolve().relative_to(root.resolve())
                except ValueError:
                    continue
                if dest.parts and dest.parts[0] in others and not m:
                    c.add(BLOQUANT, f"{rel(root, p)}:{i} lien vers un autre workflow : {target}")
    c.summary = f"autres workflows : {', '.join(others)}"
    return c


def check_security(root: Path, wf: str) -> Check:
    c = Check("securite")
    gov = root / wf / "common" / "protocols" / "governance-security.md"
    if not gov.is_file():
        c.add(INDISPONIBLE, f"`{rel(root, gov)}` absent, clauses de sécurité non vérifiables")
    else:
        text = read_for(c, root, gov)
        missing = [f"SG-{k}" for k in range(1, 7) if f"SG-{k}" not in text]
        if missing:
            c.add(BLOQUANT, f"{rel(root, gov)} : clause(s) absente(s) : {', '.join(missing)}")
        if not re.search(r"(?i)validation humaine", text):
            c.add(BLOQUANT, f"{rel(root, gov)} : garde-fou de validation humaine absent")
    for p in files_of(root, wf):
        lines = read_for(c, root, p).splitlines()
        for i, line in enumerate(lines, 1):
            where = f"{rel(root, p)}:{i}"
            if not PLACEHOLDER.search(line) and any(r.search(line) for r in SECRETS):
                c.add(AVIS, f"{where} motif de secret possible")
            if UUID.search(line):
                c.add(AVIS, f"{where} UUID figé (résoudre l'identifiant au moment de l'usage)")
            if DESTRUCTIVE.search(line):
                window = " ".join(lines[max(0, i - 4):i + 3])
                if not GUARD.search(window):
                    c.add(AVIS, f"{where} commande destructrice sans garde à proximité")
    c.summary = "contrôles heuristiques en avis ; ne remplace pas la revue de sécurité"
    return c


CODE_SPAN = re.compile(r"`([^`]+)`")
COMMAND_KEY = re.compile(r"""^\s*command:\s*["']?(.*?)["']?\s*$""")
CODE_FENCE = re.compile(r"^\s*(?:>\s*)*(```|~~~)")  # bloc de code, y compris dans une citation


def code_parts(line: str, in_fence: bool) -> list:
    """Code de la ligne : ligne entière dans un bloc de code ou valeur `command:`, sinon contenus `...`."""
    if in_fence:
        return [line]
    key = COMMAND_KEY.match(line)
    return [key.group(1)] if key else CODE_SPAN.findall(line)


def out_of_harness(code: str) -> list:
    """Commandes d'un fragment de code hors exemptions de `plateforme.md` : [texte de la commande]."""
    hits = []
    for m in (m for piece in CHAIN.split(code) for m in COMMAND.finditer(piece)):
        tool, rest = m.group("tool"), m.group("rest").strip()
        if tool.startswith("python"):
            script = HARNESS_SCRIPT.match(rest)
            allowed = bool(script) and "../" not in script.group(0)  # pas de sortie du harnais par `..`
        elif tool == "git":
            sub = rest.split(None, 1)[0] if rest else ""
            allowed = sub in GIT_LOCAL and not GIT_FORBIDDEN.search(rest)
        else:
            allowed = False
        if not allowed:
            hits.append(f"{tool} {rest}"[:60].rstrip())
    return hits


def check_writing(root: Path, wf: str) -> Check:
    c = Check("redaction")
    skip_adr = "adr-dans-workflow" in _enabled_rules(root, wf)
    platform_hits: dict = {}
    for p in files_of(root, wf):
        if is_readme(p):
            continue
        text = read_for(c, root, p)
        lines = text.splitlines()
        r = rel(root, p)
        in_fence = False
        if p.suffix == ".md" and len(lines) > MAX_LINES:
            c.add(AVIS, f"{r} : {len(lines)} lignes (maximum {MAX_LINES})")
        for i, line in enumerate(lines, 1):
            if GENERATION.search(line):
                c.add(AVIS, f"{r}:{i} mention de génération")
            if not skip_adr and p.suffix in (".md", ".json") and ADR_REF.search(line):
                c.add(AVIS, f"{r}:{i} référence d'ADR dans un fichier de workflow")
            if p.suffix == ".md" and p.name != "plateforme.md" and PLATFORM.search(line):
                platform_hits[r] = platform_hits.get(r, 0) + 1
            if CODE_FENCE.match(line):
                in_fence = not in_fence
                continue
            if wf in COMMAND_WORKFLOWS and p.suffix == ".md" and p.name != "plateforme.md":
                for cmd in (h for part in code_parts(line, in_fence) for h in out_of_harness(part)):
                    c.add(AVIS, f"{r}:{i} commande hors protocole de plateforme et hors exemptions : `{cmd}`")
    for r, n in sorted(platform_hits.items()):
        c.add(AVIS, f"{r} : {n} mention(s) d'une plateforme hors protocole de plateforme")
    c.summary = f"maximum {MAX_LINES} lignes, mentions de génération, ADR, plateforme, commandes"
    return c


def _enabled_rules(root: Path, wf: str) -> list:
    try:
        cfg = json.loads((root / wf / "common" / "stage-lint.json").read_text(encoding="utf-8"))
        return list(cfg.get("enabled_rules", []))
    except (OSError, ValueError, AttributeError):
        return []


def modified_files(root: Path, wf: str, base: str):
    if base.startswith("-"):
        return None, f"référence `{base}` invalide (ne doit pas commencer par `-`)"
    code, out = run(["git", "rev-parse", "--verify", "--quiet", base], root, 60)
    if code != 0:
        return None, f"référence `{base}` introuvable (--base)"
    code, diff = run(["git", "diff", "--name-only", base, "--", wf], root, 60)
    code2, new = run(["git", "ls-files", "--others", "--exclude-standard", "--", wf], root, 60)
    if code != 0 or code2 != 0:
        return None, "git indisponible"
    return sorted({x for x in (diff + "\n" + new).splitlines() if x.strip()}), ""


def check_adrs(root: Path, wf: str, base: str) -> Check:
    c = Check("adr-actives-concernees")
    files, why = modified_files(root, wf, base)
    if files is None:
        return c.unavailable(why)
    if not files:
        c.summary = f"aucun fichier modifié sous `{wf}/` par rapport à `{base}` : sans objet"
        return c
    if not (root / "decisions" / "index").is_dir():
        return c.unavailable("index local des ADR absent (`decisions/index/`)")
    cmd = [sys.executable, ADR_INDEX, "--root", ".", "--portee", f"{wf},hors-workflow", "--actives", "--max", "10"]
    for f in files:
        cmd += ["--composant", f]
    code, out = run(cmd, root)
    if code is None or code != 0:
        return c.unavailable(out if code is None else f"adr_index.py : {tail(out, 1)}")
    c.summary = f"{len(files)} fichier(s) modifié(s) ; ADR actives à faire relire par les reviewers"
    c.details.extend(("info", ln) for ln in out.splitlines() if ln.strip())
    return c


# --- rapport ---------------------------------------------------------------------------------------

def run_all(root: Path, wf: str, base: str) -> list:
    built = ensure_adr_index(root)
    index = check_adr_index(root, wf)
    if built:
        index.summary = f"{built} ; {index.summary}"
    checks = [check_stage_lint(root, wf), check_agents(root, wf), index, check_adr_links(root, wf)]
    checks += [check_links(root, wf), check_orphans(root, wf), check_partition(root, wf),
               check_security(root, wf), check_writing(root, wf), check_adrs(root, wf, base)]
    return checks


def exit_code(checks: list) -> int:
    if any(c.verdict == BLOQUANT for c in checks):
        return 1
    return 2 if any(c.verdict == INDISPONIBLE for c in checks) else 0


def score(checks: list) -> tuple:
    """(indice, note par domaine sur 100) ; un contrôle attendu et absent vaut 0."""
    values = {c.name: VALEURS.get(c.verdict, 0.0) for c in checks}
    domains = {name: sum(values.get(n, 0.0) for n in names) / len(names) for name, (_, names) in DOMAINES.items()}
    total = sum(DOMAINES[name][0] * value for name, value in domains.items())
    return round(total, 1), {name: round(100 * value, 1) for name, value in domains.items()}


def evolution(path: Path, wf: str, current: float) -> tuple:
    """(écart avec l'indice du rapport de référence, "") ou (None, raison)."""
    try:
        if not path.is_file():
            return None, "rapport de référence absent ou non régulier"
        with path.open("rb") as handle:
            raw = handle.read(MAX_REFERENCE_BYTES + 1)
        if len(raw) > MAX_REFERENCE_BYTES:
            return None, "rapport de référence trop volumineux"
        data = json.loads(raw.decode("utf-8"))
        if data["workflow"] != wf:
            return None, "rapport de référence d'un autre workflow"
        previous = data["indice"]
        if type(previous) not in (int, float) or not 0 <= previous <= 100 or not math.isfinite(previous):
            return None, "indice de référence invalide"
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None, "rapport de référence illisible"
    return round(current - previous, 1), ""


def verdict_global(checks: list) -> str:
    return "conforme" if exit_code(checks) == 0 else "bloque"


def render(wf: str, checks: list, reference: Path | None = None) -> str:
    out = [f"Contrôle final du workflow `{wf}` (couche 1, script)"]
    for c in checks:
        out.append(f"{ICON[c.verdict]} {c.name}" + (f" : {c.summary}" if c.summary else ""))
        shown = [d for d in c.details if d[0] != OK]
        for _, text in shown[:MAX_DETAILS]:
            out.append(f"    - {text}")
        if len(shown) > MAX_DETAILS:
            out.append(f"    - … {len(shown) - MAX_DETAILS} autre(s)")
    n = {v: sum(c.verdict == v for c in checks) for v in (BLOQUANT, AVIS, INDISPONIBLE)}
    out.append(f"Bilan : {n[BLOQUANT]} bloquant(s), {n[AVIS]} avis, {n[INDISPONIBLE]} indisponible(s) → code {exit_code(checks)}")
    total, domains = score(checks)
    out.append(f"Verdict : {verdict_global(checks)}")
    out.append(f"Indice de conformité (indicatif) : {total}/100 ("
               + ", ".join(f"{name} {value}" for name, value in domains.items()) + ")")
    if reference is not None:
        delta, why = evolution(reference, wf, total)
        out.append(f"Évolution : {why}" if delta is None else f"Évolution depuis la référence : {delta:+}")
    out.append("Ce rapport ne remplace pas les revues indépendantes de cohérence et de sécurité (couche 2).")
    return "\n".join(out)


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description="Contrôle final d'un workflow (couche 1)")
    ap.add_argument("workflow", choices=WORKFLOWS)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="racine du dépôt")
    ap.add_argument("--base", default="origin/main", help="référence git pour les fichiers modifiés (défaut : origin/main)")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--reference", type=Path, help="rapport JSON précédent, pour l'évolution de l'indice")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    if not (root / args.workflow).is_dir():
        print(f"workflow inconnu : {root / args.workflow}", file=sys.stderr)
        return 3
    checks = run_all(root, args.workflow, args.base)
    if args.format == "json":
        total, domains = score(checks)
        report = {"workflow": args.workflow, "code": exit_code(checks), "verdict": verdict_global(checks),
                  "indice": total, "domaines": domains, "checks": [c.to_dict() for c in checks]}
        if args.reference is not None:
            delta, why = evolution(args.reference, args.workflow, total)
            report["evolution"], report["evolution_indisponible"] = delta, why
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render(args.workflow, checks, args.reference))
    return exit_code(checks)


if __name__ == "__main__":
    sys.exit(main())
