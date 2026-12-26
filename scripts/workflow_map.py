#!/usr/bin/env python3
"""Carte structurelle d'un workflow, générée à la demande (stdout, rien n'est stocké).

  workflow_map.py <workflow> [--root R]

Lit les front-matters de `<workflow>/common/stages/<phase>/<stage>.md` (via `stage_lint`), les agents
de `<workflow>/agents/` et `common/agents/` (agents communs), les scopes de `<workflow>/scopes/` et les frontières de
`<workflow>/sensors/gates.md`. Restitue en un coup d'œil : phases, stages (gate, exécution, agents et
tier, dépendances `requires_stage` / voies, artefacts consommés `!` = obligatoire / produits, scopes, scopes allégés),
frontières de gates, sensors, interventions humaines par scope (stages actifs dont `human_gate` n'est pas
`none`). Un workflow à la fois : aucun lien entre workflows.

La carte ne porte pas l'intention : elle vient des ADR actives (présélection : `adr_index.py`). Le détail
d'un stage se lit dans sa fiche (lazy loading).

Parsing statique, aucune exécution, aucun réseau. Python >= 3.9, bibliothèque standard seule.
Code retour : 0, 2 si le workflow est inconnu ou sans fiche de stage.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import stage_lint  # noqa: E402

CONDITION_MAX = 50
FRONTIERE_MAX = 60
SKIP_SCOPES = ("readme",)


def _tiers_in(folder: Path) -> dict:
    out: dict = {}
    for path in sorted(folder.glob("*-agent.md")):
        head = path.read_text(encoding="utf-8").split("\n---", 1)[0]
        name = re.search(r'^display_name:\s*"?([^"\n]+?)"?\s*$', head, re.MULTILINE)
        tier = re.search(r"^tier:\s*(\S+)", head, re.MULTILINE)
        out[name.group(1) if name else path.stem] = tier.group(1) if tier else "?"
    return out


def agents_of(root: Path, wf: str) -> dict:
    """{display_name: tier} lu dans le front-matter de `<wf>/agents/*-agent.md`."""
    return _tiers_in(root / wf / "agents")


def common_agents_of(root: Path) -> dict:
    """{display_name: tier} des agents communs `common/agents/*-agent.md`."""
    return _tiers_in(root / "common" / "agents")


def cited_agents(stages: list) -> set:
    """Noms d'agents cités par un stage (lead, support, reviewer)."""
    cited: set = set()
    for st in stages:
        meta = st.meta
        for key in ("lead_agent", "reviewer"):
            if meta.get(key):
                cited.add(str(meta[key]))
        cited.update(a.strip() for item in stage_lint._as_list(meta.get("support_agents"))
                     for a in str(item).split(",") if a.strip())
    return cited


def interventions(stages: list, scope: str) -> tuple:
    """(total, {gate: n}, [stages conditionnels]) des stages actifs sous `scope` dont le gate n'est pas `none`.

    Le gate lit `gate_par_scope` : `none` retire le gate sous ce scope, `conditional` le compte comme conditionnel.
    """
    gated = [s for s in stages if not s.errors and s.active_under(scope) and s.gate_under(scope) != "none"]
    counts: dict = {}
    for st in gated:
        gate = str(st.meta["human_gate"])
        counts[gate] = counts.get(gate, 0) + 1
    order = [g for g in stage_lint.GATES if g in counts] + sorted(g for g in counts if g not in stage_lint.GATES)
    conditional = [s.slug for s in gated if s.meta.get("execution") == "CONDITIONAL" or s.gate_under(scope) == "conditional"]
    return len(gated), {g: counts[g] for g in order}, conditional


def scopes_of(root: Path, wf: str) -> list:
    folder = root / wf / "scopes"
    return sorted(p.stem for p in folder.glob("*.md") if p.stem.lower() not in SKIP_SCOPES) if folder.is_dir() else []


def boundaries_of(root: Path, wf: str) -> list:
    """Frontières de `<wf>/sensors/gates.md` : [{id, frontiere, artefacts, checks}]."""
    path = root / wf / "sensors" / "gates.md"
    out: list = []
    cur: dict | None = None
    in_required = False
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        m = re.match(r"^\s*-\s+id:\s*(\S+)", line)
        if m:
            cur = {"id": m.group(1), "frontiere": "", "artefacts": 0, "checks": []}
            out.append(cur)
            in_required = False
            continue
        if cur is None:
            continue
        text = line.strip()
        if text.startswith("frontiere:"):
            cur["frontiere"] = text.split(":", 1)[1].strip().strip("\"'")
        elif text.startswith("checks:"):
            cur["checks"] = [c.strip() for c in text.split(":", 1)[1].split("#")[0].strip(" []").split(",") if c.strip()]
        elif text.startswith("artefacts_requis:"):
            in_required = True
        elif in_required and re.match(r"^-\s+[A-Za-z0-9_-]+\s*(#.*)?$", text):
            cur["artefacts"] += 1
        elif text and not text.startswith("#"):
            in_required = False
    return out


def ordered(stages: list) -> list:
    """Stages d'une phase : prérequis internes d'abord, puis ordre alphabétique."""
    slugs = {s.slug for s in stages}
    done: list = []
    pending = sorted(stages, key=lambda s: s.slug)
    while pending:
        ready = [s for s in pending if all(r in {d.slug for d in done} or r not in slugs for r in s.all_requires())]
        pick = ready[0] if ready else pending[0]  # cycle : repli sur l'ordre alphabétique
        done.append(pick)
        pending.remove(pick)
    return done


def scope_text(st, all_scopes: list) -> str:
    scopes = st.scopes()
    if scopes is None or not all_scopes or set(all_scopes) <= set(scopes):
        return ""
    missing = [s for s in all_scopes if s not in scopes]
    return f"hors {','.join(missing)}" if len(missing) < len(scopes) else ",".join(scopes)


def stage_lines(st, tiers: dict, all_scopes: list) -> list:
    if st.errors:
        return [f"- {st.slug} | fiche illisible : {st.errors[0][1]}"]
    meta = st.meta
    execution = str(meta.get("execution") or "?")
    if execution == "CONDITIONAL" and meta.get("condition"):
        execution += f" ({str(meta['condition'])[:CONDITION_MAX]})"
    gate = f"gate={meta.get('human_gate', '?')}"
    if st.gate_par_scope():
        gate += " (" + ", ".join(f"{sc}: {v}" for sc, v in st.gate_par_scope().items()) + ")"
    head = [f"- {st.slug}", gate, f"{execution} {meta.get('mode', '?')}"]
    lead = meta.get("lead_agent")
    head.append(f"lead: {lead} ({tiers.get(str(lead), '?')})" if lead else "lead: -")
    # `_split_top` traite l'apostrophe comme un guillemet : une liste peut revenir en un seul élément.
    support = [a.strip() for item in stage_lint._as_list(meta.get("support_agents")) for a in str(item).split(",")
               if a.strip()]
    if support:
        head.append("support: " + ", ".join(f"{a} ({tiers.get(a, '?')})" for a in support))
    if meta.get("reviewer"):
        head.append(f"rev: {meta['reviewer']} ({meta.get('review_class', '?')})")
    deps: list = []
    if st.requires():
        deps.append("<- " + ", ".join(st.requires()))
    for route, slugs in st.routes().items():
        deps.append(f"voie {route}: {', '.join(slugs)}")
    required_on = st.required_on()
    consumed = ", ".join(a + ("!" if req else (f"[{','.join(required_on[a])}]" if a in required_on else ""))
                         for a, req in st.consumed())
    if consumed:
        deps.append(f"consomme: {consumed}")
    if st.produced():
        deps.append("produit: " + ", ".join(st.produced()))
    scopes = scope_text(st, all_scopes)
    if scopes:
        deps.append(f"scopes: {scopes}")
    if st.scopes_alleges():
        deps.append("allégé: " + ",".join(st.scopes_alleges()))
    lines = [" | ".join(head)]
    if deps:
        lines.append("    " + " | ".join(deps))
    return lines


def build(root: Path, wf: str) -> list:
    stages = [stage_lint.load_stage(p, root, wf)
              for p in sorted((root / wf / "common" / "stages").glob("*/*.md"))]
    phases = stage_lint.declared_phases(root, wf)
    folders = sorted({s.folder for s in stages})
    phases = phases + [f for f in folders if f not in phases]
    own = agents_of(root, wf)
    common = common_agents_of(root)
    cited = cited_agents(stages)
    tiers = {**common, **own}
    listed = {**own, **{n: t for n, t in common.items() if n in cited}}
    all_scopes = scopes_of(root, wf)

    out = [f"# Carte {wf} : {len(stages)} stages, {len([p for p in phases if p in folders])} phases "
           "(structure seule ; l'intention vient des ADR actives)",
           "Phases : " + " > ".join(phases),
           "Légende : `consomme: a!` obligatoire, `a[voie]` obligatoire sur la voie ; `<-` = requires_stage", ""]
    out.append("## Stages")
    for phase in phases:
        in_phase = [s for s in stages if s.folder == phase]
        if not in_phase:
            continue
        out.append(f"[{phase}]")
        for st in ordered(in_phase):
            out += stage_lines(st, tiers, all_scopes)
    out += ["", "## Agents (tier, stages en lead)"]
    lead_count: dict = {}
    for st in stages:
        lead = st.meta.get("lead_agent")
        if lead:
            lead_count[str(lead)] = lead_count.get(str(lead), 0) + 1
    names = sorted(set(listed) | set(lead_count))
    out.append(", ".join(f"{n} ({tiers.get(n, 'hors agents/')}) x{lead_count.get(n, 0)}" for n in names) or "aucun")
    if all_scopes:
        out += ["", "## Scopes (stages actifs)"]
        out.append(", ".join(f"{sc} x{sum(1 for s in stages if s.active_under(sc))}" for sc in all_scopes))
    if all_scopes:
        out += ["", "## Interventions humaines (gates des stages actifs, par scope)"]
        for sc in all_scopes:
            total, counts, cond = interventions(stages, sc)
            detail = ", ".join(f"{g} {n}" for g, n in counts.items()) or "aucune"
            tail = f", dont {len(cond)} conditionnel(s) : {', '.join(cond)}" if cond else ""
            out.append(f"- {sc} : {total} ({detail}){tail}")
    bounds = boundaries_of(root, wf)
    if bounds:
        out += ["", "## Gates (frontières)"]
        for b in bounds:
            label = b["frontiere"][:FRONTIERE_MAX] + ("…" if len(b["frontiere"]) > FRONTIERE_MAX else "")
            out.append(f"- {b['id']} | {b['artefacts']} artefacts requis | checks: {', '.join(b['checks']) or '-'} | {label}")
    uses: dict = {}
    for st in stages:
        for sid in stage_lint._as_list(st.meta.get("sensors")):
            uses[str(sid)] = uses.get(str(sid), 0) + 1
    if uses:
        out += ["", "## Sensors (stages utilisateurs)"]
        out.append(", ".join(f"{k} x{v}" for k, v in sorted(uses.items())))
    return out


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description="Carte structurelle d'un workflow (générée, non stockée)",
                                 epilog="La carte ne porte pas l'intention : elle vient des ADR actives (adr_index.py).")
    ap.add_argument("workflow", help="core, homelab, matching-cv-ao…")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="racine du dépôt")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    known = stage_lint.workflows_of(root)
    if args.workflow not in known:
        print(f"workflow inconnu : {args.workflow} (disponibles : {', '.join(known) or 'aucun'})", file=sys.stderr)
        return 2
    print("\n".join(build(root, args.workflow)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
