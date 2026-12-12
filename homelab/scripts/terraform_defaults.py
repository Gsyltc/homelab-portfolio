#!/usr/bin/env python3
"""Défaut du paramètre Terraform `icons`, déduit des `config.tfvars` existants.

  terraform_defaults.py --work-dir D --stack S

Lit `<D>/terraform/swarm/*/config.tfvars` : si, pour la majorité des stacks, `icons` porte le nom de
la stack, la convention est reprise pour la nouvelle stack. `kuma_level` et `main_group` relèvent de
Laya (décisions D7 et D8), `publisher` de la documentation officielle : aucun défaut ici.

Sortie JSON : `{"stack", "base", "defauts": {"icons": {"valeur", "source"}, ...}}`. `valeur` vaut null
quand aucune proposition n'est possible ; `source` en donne alors le motif. Code retour : 0 ;
2 si `terraform/swarm` est illisible (aucun défaut inventé).

Parsing statique : seules les clés `name` et `icons`, en chaîne scalaire, sont lues. Aucune autre
variable n'est lue ni affichée. Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

KEYS = ("name", "icons")
LINE_RE = re.compile(r'^\s*(' + "|".join(KEYS) + r')\s*=\s*"([^"\n]*)"', re.M)
OTHER_SOURCES = {
    "kuma_level": "Laya (décision D7)",
    "main_group": "Laya (décision D8)",
    "publisher": "documentation officielle de l'application",
}


def read_stacks(swarm: Path) -> list[dict[str, str]]:
    """Une entrée par `config.tfvars` : uniquement les clés lisibles de KEYS."""
    stacks = []
    for f in sorted(swarm.glob("*/config.tfvars")):
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            continue
        found = {k: v.strip() for k, v in LINE_RE.findall(text)}
        found.setdefault("name", f.parent.name)
        stacks.append(found)
    return stacks


def propose_icons(stacks: list[dict[str, str]], stack: str) -> dict:
    """Convention observée : `icons` = nom de la stack. L'existence de l'icône n'est pas vérifiée."""
    with_icons = [s for s in stacks if s.get("icons")]
    same = sum(1 for s in with_icons if s["icons"] == s["name"])
    if with_icons and same * 2 > len(with_icons):
        return {"valeur": stack,
                "source": f"icons = nom de la stack pour {same}/{len(with_icons)} stacks ; "
                          "existence dans dashboard-icons à vérifier"}
    return {"valeur": None, "source": "aucune — pas de convention majoritaire pour icons"}


def compute(work_dir: Path, stack: str) -> dict | None:
    swarm = work_dir / "terraform" / "swarm"
    if not swarm.is_dir():
        return None
    stacks = [s for s in read_stacks(swarm) if s["name"] != stack]
    return {
        "stack": stack,
        "base": len(stacks),
        "defauts": {
            "icons": propose_icons(stacks, stack),
            **{key: {"valeur": None, "source": f"aucune — {origin}"} for key, origin in OTHER_SOURCES.items()},
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work-dir", required=True, type=Path, help="${WORK_DIRECTORY}")
    ap.add_argument("--stack", required=True, help="nom de la stack (exclue des statistiques)")
    args = ap.parse_args(argv)
    out = compute(args.work_dir, args.stack)
    if out is None:
        print(f"terraform/swarm illisible sous {args.work_dir} : aucun défaut calculé", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
