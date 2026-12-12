"""Accès à Laya : chargement des scripts de décision, service, appel avec cache."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from config import ENSURE
import laya_measure  # noqa: E402  (skill `laya`, chemin ajouté par config)
import laya_rules  # noqa: E402


class RuleDecision:
    """Décision portée par un contrat (bloc `regle`) : même interface qu'un script de décision, moteur de la skill `laya`."""

    def __init__(self, path: Path):
        self.CONTRACT = path
        self._contract = laya_measure.load_contract(path)
        self._rule = laya_rules.check_rule(self._contract)
        self.MODEL = self._contract.get("model", "")
        self.QUESTION_ORDER = tuple(self._contract["questions"])
        self.VALUES = dict(self._rule["valeurs"])

    def load_contract(self, path: Path) -> dict[str, Any]:
        return laya_measure.load_contract(path)

    def build_result(self, doc: str, contract: dict[str, Any], base_url: str) -> dict[str, Any]:
        return laya_measure.build_result(doc, contract, base_url)

    def decide(self, answers: dict[str, Any], evidence: dict[str, bool] | None, min_confidence: float | None) -> dict[str, Any]:
        return laya_rules.decide(self._rule, answers, evidence, min_confidence)


def load_module(path: Path) -> Any:
    """Contrat JSON (moteur de la skill) ou script de décision Python."""
    if path.suffix == ".json":
        return RuleDecision(path)
    spec = importlib.util.spec_from_file_location(path.parent.name.replace("-", "_"), path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ensure_laya(base_url: str) -> dict[str, Any]:
    """Démarre Laya si absent et attend sa disponibilité (`laya_ensure.py ensure`)."""
    env = {**os.environ, "LAYA_BASE_URL": base_url}
    done = subprocess.run([sys.executable, str(ENSURE), "ensure"], capture_output=True, text=True, env=env)
    try:
        state = json.loads(done.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        state = {"etat": "indisponible"}
    if done.returncode != 0 or state.get("etat") == "indisponible":
        raise SystemExit(f"Laya indisponible : {done.stdout.strip() or done.stderr.strip()}")
    return state


def call(modules: dict[str, Any], contracts: dict[str, Any], decision: str, doc: str, args: argparse.Namespace) -> dict[str, Any]:
    """Appel de la décision avec cache des résultats ; redémarre Laya une fois s'il a disparu."""
    contract = contracts[decision]
    contract_hash = json.dumps(contract, sort_keys=True, ensure_ascii=False)  # le libellé des questions fait partie de la clé
    key = hashlib.sha256(f"{decision}|{getattr(modules[decision], 'MODEL', '')}|{contract_hash}|{doc}".encode()).hexdigest()
    path = args.cache / "resultats" / f"{key}.json"
    if path.exists() and not args.frais:
        return json.loads(path.read_text(encoding="utf-8"))
    result = modules[decision].build_result(doc, contract, args.laya_url)
    if result.get("erreur") and "indisponible" in result["erreur"]:
        ensure_laya(args.laya_url)  # arrêt par manque de mémoire ou redémarrage de l'hôte
        result = modules[decision].build_result(doc, contract, args.laya_url)
    if not result.get("erreur"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result


def stop_laya(state: dict[str, Any], base_url: str, keep: bool) -> None:
    """Arrête Laya seulement s'il a été démarré ici (jamais un service déjà joignable)."""
    if state.get("etat") == "demarre" and not keep:
        subprocess.run([sys.executable, str(ENSURE), "stop"], capture_output=True, text=True,
                       env={**os.environ, "LAYA_BASE_URL": base_url})
