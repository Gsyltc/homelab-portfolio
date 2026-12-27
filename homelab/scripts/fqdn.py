#!/usr/bin/env python3
"""FQDN d'une stack : `<stack_name>.<domaine>` ou, après correction, `<sous-domaine>.<domaine>`.

  fqdn.py --stack S [--sous-domaine X]

Le domaine vient de `HOMELAB_DOMAIN`. Sortie : le FQDN. Code retour : 0 ; 2 si domaine absent ou entrée
invalide (aucune valeur). Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sensorlib.environnement import DOMAIN_VAR, homelab_domain  # noqa: E402
from sensorlib.parametres import HOST_RE  # noqa: E402

LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
SUBDOMAIN_RE = re.compile(rf"^{LABEL}(?:\.{LABEL})*$")


def derive(prefix: str) -> str:
    """Lève `ValueError` avec le motif."""
    domain = homelab_domain()
    if domain is None:
        raise ValueError(f"domaine du homelab absent (variable {DOMAIN_VAR} non définie)")
    if not SUBDOMAIN_RE.fullmatch(prefix) or prefix == domain or prefix.endswith("." + domain):
        raise ValueError("sous-domaine invalide : libellés en minuscules, chiffres et tirets, sans le domaine")
    fqdn = f"{prefix}.{domain}"
    if not HOST_RE.fullmatch(fqdn):
        raise ValueError("FQDN invalide")
    return fqdn


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stack", required=True, help="nom de la stack")
    ap.add_argument("--sous-domaine", help="sous-domaine corrigé ou convention différente")
    args = ap.parse_args(argv)
    try:
        print(derive(args.stack if args.sous_domaine is None else args.sous_domaine))
    except ValueError as exc:
        print(f"fqdn : {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
