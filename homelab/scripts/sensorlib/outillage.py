"""Formatage, lint et preuve d'exécution par type de livrable (`compose`, `terraform`, `ansible`).

Partagé par `format_livrable.py`, `lint_livrable.py` et les sensors `lint-<type>`.
Les outils externes sont lancés sans shell, avec des chemins absolus. Seul le formatage écrit.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

TYPES = ("compose", "terraform", "ansible")
PRETTIER_VERSION = "3.10.3"
TIMEOUT = 300


class Indisponible(Exception):
    """Outil ou configuration manquant : jamais lu comme conforme."""


def kind_of(rel: str) -> str | None:
    """Type d'un livrable d'après son chemin relatif à la racine du projet."""
    path = Path(rel)
    if path.suffix in (".tf", ".tfvars"):
        return "terraform"
    if path.suffix in (".yml", ".yaml"):
        folders = path.parts[:-1]
        if ".a-valider" in folders:  # `.a-valider/<id-tâche>/<stack>/` : ces noms ne disent rien du type
            folders = folders[folders.index(".a-valider") + 3:]
        return "ansible" if "ansible" in folders else "compose"
    return None


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(root: Path, value: str, type_: str) -> Path:
    """Chemin absolu d'un livrable du type demandé, sous `root` ; lève ValueError sinon."""
    root = root.resolve()
    path = Path(value)
    path = (path if path.is_absolute() else root / path).resolve()
    if not path.is_file() or not path.is_relative_to(root):
        raise ValueError(f"{value} : fichier introuvable ou hors du projet")
    if kind_of(path.relative_to(root).as_posix()) != type_:
        raise ValueError(f"{value} : n'est pas un livrable de type {type_}")
    return path


def _binary(name: str) -> str:
    found = os.environ.get("PRETTIER_BIN") if name == "prettier" else None
    found = found or shutil.which(name)
    if not found:
        hint = f" (npm install -g prettier@{PRETTIER_VERSION})" if name == "prettier" else ""
        raise Indisponible(f"{name} introuvable{hint}")
    return found


def _run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Indisponible(f"{Path(args[0]).name} : {type(exc).__name__}")


def _prettier() -> str:
    binary = _binary("prettier")
    version = _run([binary, "--version"], Path.cwd()).stdout.strip()
    if version != PRETTIER_VERSION:
        raise Indisponible(f"prettier {version or '?'} : version attendue {PRETTIER_VERSION}")
    return binary


def _findings(proc: subprocess.CompletedProcess) -> list[str]:
    # La sortie d'erreur (avertissements de l'outil) n'est lue que si la sortie standard est vide.
    lines = [ln.strip() for ln in (proc.stdout.strip() or proc.stderr).splitlines() if ln.strip()]
    return lines[:20] or [f"code retour {proc.returncode}"]


def _prettier_args(mode: str, path: Path) -> list[str]:
    # Aucune configuration du dépôt vérifié (un `.prettierrc.js` serait exécuté) ; `.a-valider/`
    # est ignoré par git, donc par Prettier sans `--ignore-path`.
    return [_prettier(), "--no-config", "--no-editorconfig", "--ignore-path", os.devnull,
            "--print-width", "10000", mode, str(path)]


def check_format(type_: str, root: Path, path: Path) -> list[str]:
    """Preuve que le formateur est passé, pour le compose (Terraform et Ansible : leur lint la porte)."""
    if type_ != "compose":
        return []
    proc = _run(_prettier_args("--check", path), root)
    if proc.returncode not in (0, 1):
        raise Indisponible(f"vérification impossible : code retour {proc.returncode}")
    return ["formatage à refaire (Prettier)"] if proc.returncode else []


def format_file(type_: str, root: Path, path: Path) -> None:
    """Formate `path` sur place."""
    if type_ == "compose":
        args = _prettier_args("--write", path)
        accepted = (0,)
    elif type_ == "terraform":
        args, accepted = [_binary("terraform"), "fmt", str(path)], (0,)
    else:
        # 2 : violations restantes après correction, jugées par le lint.
        args, accepted = [_binary("ansible-lint"), "--fix", "--profile", "production", str(path)], (0, 2)
    proc = _run(args, root)
    if proc.returncode not in accepted:
        raise Indisponible(f"formatage impossible : {_findings(proc)[0]}")


def lint_file(type_: str, root: Path, path: Path) -> list[str]:
    """Écarts de `path` (liste vide = conforme). Lecture seule."""
    if type_ == "compose":
        config = root / ".yamllint"
        if not config.is_file():
            raise Indisponible(".yamllint absent de la racine du projet")
        args, gap = [_binary("yamllint"), "-c", str(config), "-f", "parsable", str(path)], (1,)
    elif type_ == "terraform":
        args, gap = [_binary("terraform"), "fmt", "-check", "-diff", str(path)], (2, 3)
    else:
        args = [_binary("ansible-lint"), "--profile", "production", "--strict", "--offline", "--nocolor", "-q", str(path)]
        gap = (2,)
    proc = _run(args, root)
    if proc.returncode == 0:
        return []
    if proc.returncode not in gap:
        raise Indisponible(f"lint impossible : {_findings(proc)[0]}")
    # `terraform fmt -diff` recopierait des valeurs : seul le fait est remonté.
    return ["formatage à refaire (terraform fmt)"] if type_ == "terraform" else _findings(proc)


def record_path(path: Path, type_: str) -> Path:
    return path.parent / f"outillage-{type_}.json"


def read_record(path: Path, type_: str) -> dict:
    try:
        data = json.loads(record_path(path, type_).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def record(path: Path, type_: str, step: str) -> None:
    """Note que l'étape (`format` ou `lint`) a été exécutée sur la version courante de `path`."""
    data = read_record(path, type_)
    entry = data.get(path.name) if isinstance(data.get(path.name), dict) else {}
    entry[step] = sha256(path)
    data[path.name] = entry
    record_path(path, type_).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


_SAFE = re.compile(r"[\x00-\x08\x0b-\x1f]")


def clean(text: str) -> str:
    return _SAFE.sub("", text)
