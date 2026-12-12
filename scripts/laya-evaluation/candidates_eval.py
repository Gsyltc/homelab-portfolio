"""Évaluation des décisions D9 (Valkey) et D10 (impact de version) : sous-commande `candidats`, pour relire les seuils.

Deux contrats de `homelab/scripts/decisions/` : `valkey` et `version`.
Même moteur et même extrait que le workflow (skill `laya`). Références, par décision :
- `valkey` : déploiement (compose de `${WORK_DIRECTORY}`), indicatif ; `etiquettes-<décision>.json` (privé) prime ;
- `version` : notes de version GitHub des dépôts du corpus, plus la section du `CHANGELOG.md` de la version visée quand elle existe ; sans référence (le rapport compare Laya au terme de preuve seul) ;
Sortie : `resultats.json` et `rapport.md` dans un répertoire privé.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from config import AMBIGUOUS_MIN, DECISIONS_DIR, NEUTRAL_CONTROL, load_corpus, private_default
from documentation import get_page
from kuma_eval import yes_at
from laya_extract import build_extract
from laya_private import private_output
from layaio import call, ensure_laya, load_module, stop_laya
import ground_truth

STEPS = (0.50, 0.80, 0.90, 0.95)
RELEASES_PER_REPO = 3
CANDIDATES: dict[str, dict[str, str]] = {
    "valkey": {"dir": "valkey-need-preselection", "source": "pages"},
    "version": {"dir": "version-impact", "source": "releases"},
}
_CACHE_TERMS = re.compile(r"valkey|redis", re.IGNORECASE)
_GITHUB = re.compile(r"^/([^/]+)/([^/]+)/")


def contract_path(decision: str) -> Path:
    directory = CANDIDATES[decision]["dir"]
    return DECISIONS_DIR / directory / f"{directory}.questions.json"


def valkey_reference(compose: str) -> str:
    """`true` si le compose (hors commentaires) mentionne Valkey ou Redis, sinon `false`."""
    return "true" if _CACHE_TERMS.search(ground_truth._strip_comments(compose)) else "false"


def github_repos(urls: list[str]) -> list[str]:
    """Dépôts `propriétaire/nom` des pages `raw.githubusercontent.com`."""
    repos: list[str] = []
    for url in urls:
        parts = urlparse(url)
        match = _GITHUB.match(parts.path) if parts.netloc == "raw.githubusercontent.com" else None
        if match and f"{match[1]}/{match[2]}" not in repos:
            repos.append(f"{match[1]}/{match[2]}")
    return repos


def releases(repo: str, cache: Path) -> tuple[list[dict[str, str]], str | None]:
    """Dernières notes de version publiées (lecture anonyme, mises en cache hors dépôt)."""
    path = cache / "releases" / (hashlib.sha1(repo.encode()).hexdigest() + ".json")
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8")), None
    url = f"https://api.github.com/repos/{repo}/releases?per_page={RELEASES_PER_REPO}"
    request = urllib.request.Request(url, headers={"User-Agent": "laya-offline-evaluation/1", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = json.loads(response.read(2_000_000).decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return [], f"{repo} : {type(exc).__name__}"
    items = [{"tag": str(r.get("tag_name", "")), "texte": f"{r.get('name') or ''}\n{r.get('body') or ''}",
              "pre_version": str(bool(r.get("prerelease")))} for r in raw if isinstance(r, dict)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return items, None


def changelog_section(text: str, tag: str) -> str:
    """Section du CHANGELOG dont le titre (ligne `#`) contient la version `tag` ; vide si elle est absente."""
    version = re.escape(tag.lstrip("vV"))
    heading = re.compile(rf"^#{{1,4}}\s.*(?<![\w.]){version}(?![\w.])", re.MULTILINE)
    match = heading.search(text)
    if not match:
        return ""
    level = len(match.group(0)) - len(match.group(0).lstrip("#"))
    following = re.compile(rf"^#{{1,{level}}}\s", re.MULTILINE).search(text, match.end())
    return text[match.start(): following.start() if following else len(text)][:20_000]


def changelog(repo: str, cache: Path) -> str:
    """`CHANGELOG.md` brut de la branche par défaut (cache hors dépôt) ; vide s'il n'existe pas."""
    path = cache / "changelogs" / (hashlib.sha1(repo.encode()).hexdigest() + ".md")
    if path.exists():
        return path.read_text(encoding="utf-8")
    request = urllib.request.Request(f"https://raw.githubusercontent.com/{repo}/HEAD/CHANGELOG.md", headers={"User-Agent": "laya-offline-evaluation/1"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            text = response.read(3_000_000).decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, ValueError):
        text = ""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text


def load_labels(decision: str) -> dict[str, str]:
    path = private_default(f"etiquettes-{decision}.json")
    if not path.exists():
        return {}
    return {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items() if v}


def build_cases(decision: str, args: argparse.Namespace) -> tuple[list[dict[str, Any]], list[str]]:
    """Cas à évaluer : `{id, texte, reference}` et erreurs de lecture des pages."""
    source, errors, cases = CANDIDATES[decision]["source"], [], []
    corpus = load_corpus()
    labels = load_labels(decision)
    compose = ground_truth.compose_files(args.work_dir) if args.work_dir else {}
    tools = set(corpus.get("outils_de_cache", []))
    for stack, info in sorted(corpus["stacks"].items()):
        if source == "releases":
            for repo in github_repos(info["urls"]):
                items, error = releases(repo, args.cache)
                errors += [error] if error else []
                log = changelog(repo, args.cache)
                cases += [{"id": f"{stack}@{r['tag']}", "texte": "\n\n".join(t for t in (r["texte"], changelog_section(log, r["tag"])) if t),
                           "reference": None} for r in items]
            continue
        pages = []
        for url in info["urls"]:
            text, error = get_page(url, args.cache)
            if text is not None:
                pages.append(text)
            else:
                errors.append(f"{stack} : {url} : {error}")
        text = compose[stack].read_text(encoding="utf-8", errors="replace") if stack in compose else ""
        reference = labels.get(stack)
        if reference is None and text and stack not in tools:
            reference = valkey_reference(text) if decision == "valkey" else None
        cases.append({"id": stack, "texte": "\n\n".join(pages), "reference": reference})
    return cases, errors


def evaluate(decision: str, args: argparse.Namespace) -> dict[str, Any]:
    module = load_module(contract_path(decision))
    contract = module.load_contract(module.CONTRACT)
    key = contract["regle"]["cle"]
    modules, contracts = {decision: module}, {decision: contract}
    cases, errors = build_cases(decision, args)
    rows = []
    for case in cases:
        doc = build_extract(contract, case["texte"])
        result = call(modules, contracts, decision, doc, args)
        outcome = result["decision"]
        rows.append({"cas": case["id"], "laya": outcome[key] if outcome["route"] == "auto" else "humain", "motif": outcome["motif"],
                     "signaux": outcome.get("signaux", []), "reference": case["reference"], "erreur": result.get("erreur"),
                     "extrait": len(doc), "doc_ambigue": len(doc) < AMBIGUOUS_MIN,
                     "reponses": (result.get("preuve") or {}).get("reponses", {})})
    controls = []
    for name, doc in (("vide", ""), ("neutre", NEUTRAL_CONTROL)):
        outcome = call(modules, contracts, decision, doc, args)["decision"]
        controls.append({"temoin": name, "laya": outcome[key], "motif": outcome["motif"]})
    return {"decision": decision, "lignes": rows, "temoins": controls, "pages_en_erreur": errors,
            "questions": list(contract["questions"]),
            "contrat": {"id": contract["id"], "version": contract["version"], "min_confidence": contract["min_confidence"]}}


def report(data: dict[str, Any]) -> str:
    rows, questions = data["lignes"], data["questions"]
    auto = [r for r in rows if r["laya"] != "humain"]
    out = [f"# Évaluation de la décision candidate `{data['decision']}`", "",
           f"- Contrat `{data['contrat']['id']}` v{data['contrat']['version']}, `min_confidence` {data['contrat']['min_confidence']}.",
           f"- {len(rows)} cas. Décisions `auto` : {len(auto)}, renvois à l'humain : {len(rows) - len(auto)}.", "",
           "## Motifs", ""] + [f"- `{m}` : {n}" for m, n in sorted(Counter(r["motif"] for r in rows).items())]
    ref = [r for r in rows if r["reference"]]
    wrong = [r for r in ref if r["laya"] not in (r["reference"], "humain")]
    lost = [r for r in ref if r["laya"] == "humain"]
    out += ["", "## Accord avec la référence", "",
            f"- Cas de référence : {len(ref)}. Accord : {sum(r['laya'] == r['reference'] for r in ref)}. "
            f"Valeur différente (faux positifs) : {len(wrong)}. Renvoi humain : {len(lost)}."]
    if wrong or lost:
        out += ["", "| Cas | Référence | Laya | Motif |", "| --- | --- | --- | --- |"]
        out += [f"| {r['cas']} | {r['reference']} | {r['laya']} | {r['motif']} |" for r in wrong + lost]
    out += ["", "## Réponses par question et par seuil", "",
            "| Question | Terme de preuve présent | " + " | ".join(f"« oui » ≥ {s:.2f}" for s in STEPS) + " |",
            "| --- | --- | " + " | ".join("---" for _ in STEPS) + " |"]
    for q in questions:
        found = sum(1 for r in rows if (r["reponses"].get(q) or {}).get("preuve_trouvee"))
        cells = [str(sum(1 for r in rows if q in r["reponses"] and yes_at(r["reponses"][q], s, True))) for s in STEPS]
        out.append(f"| `{q}` | {found} | " + " | ".join(cells) + " |")
    abst = Counter(q for r in rows for q in questions if (r["reponses"].get(q) or {}).get("abstention") in ("abstained", "unevaluated"))
    out += ["", "## Abstentions Laya par question", ""] + [f"- `{q}` : {abst.get(q, 0)}" for q in questions]
    out += ["", "## Témoins", "", "| Témoin | Laya | Motif |", "| --- | --- | --- |"]
    out += [f"| {c['temoin']} | {c['laya']} | {c['motif']} |" for c in data["temoins"]]
    ambiguous = [r["cas"] for r in auto if r["doc_ambigue"]]
    out += ["", f"## `auto` sur texte ambigu (< {AMBIGUOUS_MIN} caractères) : {len(ambiguous)}", ""] + [f"- {c}" for c in ambiguous]
    if data["pages_en_erreur"]:
        out += ["", "## Lectures en erreur", ""] + [f"- {e}" for e in sorted(set(data["pages_en_erreur"]))]
    return "\n".join(out) + "\n"


def cmd_candidats(args: argparse.Namespace) -> int:
    names = [args.decision] if args.decision else list(CANDIDATES)
    state = ensure_laya(args.laya_url)
    try:
        results = [evaluate(name, args) for name in names]
    finally:
        stop_laya(state, args.laya_url, args.garder)
    for data in results:
        out = args.out / data["decision"]
        private_output(out).mkdir(mode=0o700, parents=True, exist_ok=True)
        (out / "resultats.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        text = report(data)
        (out / "rapport.md").write_text(text, encoding="utf-8")
        print(text)
    return 0
