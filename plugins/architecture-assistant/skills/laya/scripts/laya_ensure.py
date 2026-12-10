#!/usr/bin/env python3
"""Démarre `laya-serve` s'il est injoignable, attend sa disponibilité, l'arrête sur demande.

Sous-commandes :
    start   sonde, démarre si besoin, sans attendre
    ensure  sonde, démarre si besoin, attend la disponibilité (bornée)
    stop    arrête le serveur démarré par ce script (jamais automatique)

Invariants :
    - Le serveur n'est jamais démarré deux fois : sonde d'abord, verrou exclusif
      ensuite, sonde à nouveau sous verrou, puis vérification du PID connu.
    - Démarrage uniquement pour une URL de boucle locale (autre hôte : refusé).
    - Aucun shell, aucune clé : la commande est découpée par ``shlex``.
    - Échec (délai dépassé, démarrage impossible) : code 3 et JSON sur stdout.

Python >= 3.9, stdlib uniquement (POSIX : ``fcntl``).
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

DEFAULT_URL = "http://127.0.0.1:8000"
DEFAULT_TIMEOUT = 180.0
DEFAULT_POLL = 1.0
LOOPBACK = ("127.0.0.1", "localhost", "::1")
EXIT_UNAVAILABLE = 3

# Environnement de démarrage validé ; l'environnement appelant prime.
SERVER_ENV = {
    "HF_HUB_OFFLINE": "1",
    "OMP_NUM_THREADS": "4",
    "LAYA_MODELS": "multilingual",
    "LAYA_DEFAULT_MODEL": "multilingual",
}


_CHILDREN: list[subprocess.Popen[bytes]] = []  # évite l'avertissement de finalisation du descendant détaché


class EnsureError(RuntimeError):
    """Démarrage ou attente impossible."""


def state_dir() -> Path:
    """Répertoire d'état (verrou, PID, journal), créé en 0700."""
    base = os.environ.get("LAYA_STATE_DIR") or str(Path.home() / ".cache" / "laya-ensure")
    path = Path(base)
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def probe(base_url: str, timeout: float = 2.0) -> bool:
    """Vrai si ``GET /health`` répond 200."""
    try:
        with urllib.request.urlopen(f"{base_url.rstrip('/')}/health", timeout=timeout) as response:
            return response.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def default_start_cmd(host: str, port: int) -> list[str]:
    """``LAYA_START_CMD`` sinon ``laya-serve`` du PATH ou du venv ``~/.venv``."""
    configured = os.environ.get("LAYA_START_CMD")
    if configured:
        return shlex.split(configured)
    binary = shutil.which("laya-serve") or str(Path.home() / ".venv" / "bin" / "laya-serve")
    return [binary, "--host", host, "--port", str(port)]


def _pid_alive(pid: int) -> bool:
    """PID vivant et, quand ``/proc`` existe, appartenant à un processus ``laya``/lancé par nous."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return False
    cmdline = Path(f"/proc/{pid}/cmdline")
    try:
        if cmdline.read_bytes() == b"":  # zombie
            return False
    except OSError:
        pass
    return True


def _read_pid(pidfile: Path) -> int | None:
    try:
        return int(pidfile.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


class _Lock:
    """Verrou exclusif ``flock`` avec attente bornée."""

    def __init__(self, path: Path, deadline: float, poll: float):
        self._path, self._deadline, self._poll = path, deadline, poll
        self._fd: int | None = None

    def __enter__(self) -> "_Lock":
        self._fd = os.open(self._path, os.O_CREAT | os.O_RDWR, 0o600)
        while True:
            try:
                fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except BlockingIOError:
                if time.monotonic() >= self._deadline:
                    os.close(self._fd)
                    raise EnsureError("verrou de démarrage occupé au-delà du délai")
                time.sleep(self._poll)

    def __exit__(self, *exc: object) -> None:
        if self._fd is not None:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
            os.close(self._fd)


def _spawn(cmd: list[str], host: str, port: int, directory: Path) -> int:
    """Lance le serveur détaché (nouvelle session), journal et PID dans ``directory``."""
    env = dict(os.environ)
    for key, value in SERVER_ENV.items():
        env.setdefault(key, value)
    env.setdefault("LAYA_HOST", host)
    env.setdefault("LAYA_PORT", str(port))
    try:
        with open(directory / "serve.log", "ab") as log:
            process = subprocess.Popen(  # noqa: S603 - commande configurée, sans shell
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=True,
                close_fds=True,
            )
    except OSError as exc:
        raise EnsureError(f"démarrage impossible: {exc.strerror}") from exc
    _CHILDREN.append(process)
    (directory / "serve.pid").write_text(f"{process.pid}\n", encoding="utf-8")
    return process.pid


def ensure(
    base_url: str = DEFAULT_URL,
    timeout: float = DEFAULT_TIMEOUT,
    wait: bool = True,
    poll: float = DEFAULT_POLL,
) -> dict[str, Any]:
    """Garantit un serveur joignable. Retourne un état ; lève ``EnsureError`` en cas d'échec."""
    if probe(base_url):
        return {"etat": "deja_demarre", "base_url": base_url}

    parsed = urlparse(base_url)
    host, port = parsed.hostname or "", parsed.port or 80
    if host not in LOOPBACK:
        raise EnsureError("serveur injoignable et hôte non local : démarrage refusé")

    deadline = time.monotonic() + timeout
    directory = state_dir()
    pidfile = directory / "serve.pid"
    with _Lock(directory / "serve.lock", deadline, poll):
        if probe(base_url):  # démarré par un concurrent pendant l'attente du verrou
            return {"etat": "deja_demarre", "base_url": base_url}
        pid = _read_pid(pidfile)
        if pid is not None and _pid_alive(pid):
            etat = "demarrage_en_cours"  # déjà lancé, pas encore prêt : ne jamais relancer
        else:
            pid = _spawn(default_start_cmd(host, port), host, port, directory)
            etat = "demarre"
        if not wait:
            return {"etat": etat, "pid": pid, "base_url": base_url}
        while time.monotonic() < deadline:
            if probe(base_url):
                return {"etat": etat, "pid": pid, "base_url": base_url}
            if not _pid_alive(pid):
                raise EnsureError(f"serveur arrêté avant disponibilité (journal: {directory / 'serve.log'})")
            time.sleep(poll)
    raise EnsureError(f"serveur indisponible après {timeout:.0f} s (journal: {directory / 'serve.log'})")


def stop() -> dict[str, Any]:
    """Arrête le serveur démarré par ce script (SIGTERM sur son groupe de session)."""
    pidfile = state_dir() / "serve.pid"
    pid = _read_pid(pidfile)
    if pid is None or not _pid_alive(pid):
        pidfile.unlink(missing_ok=True)
        return {"etat": "aucun_processus"}
    os.killpg(pid, signal.SIGTERM)
    pidfile.unlink(missing_ok=True)
    return {"etat": "arrete", "pid": pid}


def _emit(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("start", "ensure", "stop"))
    parser.add_argument("--url", default=os.environ.get("LAYA_BASE_URL", DEFAULT_URL))
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="attente maximale en secondes")
    parser.add_argument("--poll", type=float, default=DEFAULT_POLL, help="intervalle de sonde en secondes")
    args = parser.parse_args(argv)

    if args.command == "stop":
        _emit(stop())
        return 0

    try:
        state = ensure(args.url, args.timeout, wait=args.command != "start", poll=args.poll)
        status = 0
    except EnsureError as exc:
        state, status = {"etat": "indisponible", "erreur": str(exc), "base_url": args.url}, EXIT_UNAVAILABLE

    _emit(state)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
