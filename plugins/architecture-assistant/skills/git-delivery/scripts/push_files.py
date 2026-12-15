#!/usr/bin/env python3
"""Mode 2 de git-delivery : pousse des fichiers sur une NOUVELLE branche d'un
dépôt externe, depuis un clone isolé et jetable. Ne touche à aucun checkout
existant et ne crée aucune PR/MR (voir references/<forge>.md).

Usage :
    push_files.py --url URL --base BASE --branch BRANCHE \\
        --name NOM --email COURRIEL --message MESSAGE \\
        --file SOURCE:CHEMIN_RELATIF [--file ...] \\
        [--workdir DIR] [--expected-fingerprint SHA256:...] [--dry-run]

Sortie (stdout) : un objet JSON {url, base, branch, commit, pushed, files:[{path, sha256}]}.
Codes de sortie : 0 succès ; 2 usage ou entrée invalide ; 3 branche de base absente ;
4 branche cible déjà présente ; 5 fichier de destination existant ; 6 empreinte SSH
différente ; 7 index inattendu ; 1 autre erreur.
Toute erreur s'affiche sur stderr ; aucune clé d'hôte n'est écrite dans ~/.ssh/known_hosts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath


class Stop(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def run(args: list[str], cwd: Path | None = None, env: dict | None = None,
        check: bool = True) -> subprocess.CompletedProcess:
    res = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
    if check and res.returncode != 0:
        raise Stop(1, f"{' '.join(args[:3])} a échoué : {res.stderr.strip()}")
    return res


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_file_arg(value: str) -> tuple[Path, str]:
    if ":" not in value:
        raise Stop(2, f"--file attend SOURCE:CHEMIN_RELATIF, reçu : {value}")
    src, dest = value.rsplit(":", 1)
    pure = PurePosixPath(dest)
    if not dest or pure.is_absolute() or ".." in pure.parts or pure.parts[0] == ".git":
        raise Stop(2, f"chemin de destination invalide : {dest}")
    source = Path(src)
    if not source.is_file():
        raise Stop(2, f"fichier source introuvable : {src}")
    return source, str(pure)


def is_ssh(url: str) -> bool:
    return url.startswith("ssh://") or ("@" in url.split(":")[0] and "://" not in url)


def ssh_host(url: str) -> str:
    if url.startswith("ssh://"):
        rest = url[len("ssh://"):].split("/", 1)[0]
        return rest.split("@")[-1].split(":")[0]
    return url.split("@", 1)[-1].split(":", 1)[0]


def fingerprint_of(known_hosts_line_file: Path) -> str | None:
    res = run(["ssh-keygen", "-lf", str(known_hosts_line_file)], check=False)
    parts = res.stdout.split()
    return parts[1] if res.returncode == 0 and len(parts) >= 2 else None


def checked_ssh_env(url: str, expected: str, tmp: Path) -> dict:
    """Contrôle la clé d'hôte contre l'empreinte publiée, dans un known_hosts temporaire."""
    host = ssh_host(url)
    scan = run(["ssh-keyscan", "-t", "ed25519", host], check=False)
    known = tmp / "known_hosts"
    known.write_text(scan.stdout)
    found = fingerprint_of(known)
    if found != expected:
        raise Stop(6, f"empreinte SSH de {host} différente : attendue {expected}, reçue {found}")
    env = dict(os.environ)
    env["GIT_SSH_COMMAND"] = f"ssh -o UserKnownHostsFile={known} -o StrictHostKeyChecking=yes"
    return env


def deliver(opts: argparse.Namespace) -> dict:
    pairs = [parse_file_arg(f) for f in opts.file]
    dests = [d for _, d in pairs]
    if len(set(dests)) != len(dests):
        raise Stop(2, "deux fichiers visent le même chemin de destination")

    base_dir = Path(opts.workdir or ".").resolve()
    base_dir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="git-delivery.", dir=base_dir))
    try:
        env = dict(os.environ)
        if opts.expected_fingerprint:
            if not is_ssh(opts.url):
                raise Stop(2, "--expected-fingerprint ne vaut que pour une URL SSH")
            env = checked_ssh_env(opts.url, opts.expected_fingerprint, tmp)

        if run(["git", "ls-remote", "--exit-code", "--heads", opts.url, opts.base],
               env=env, check=False).returncode != 0:
            raise Stop(3, f"branche de base absente sur le remote : {opts.base} (arrêt, pas de remplacement)")
        if run(["git", "ls-remote", "--exit-code", "--heads", opts.url, opts.branch],
               env=env, check=False).returncode == 0:
            raise Stop(4, f"la branche existe déjà sur le remote : {opts.branch} (pas d'écrasement)")

        repo = tmp / "repo"
        run(["git", "clone", "-q", "--single-branch", "--branch", opts.base, "--depth", "1",
             opts.url, str(repo)], env=env)
        run(["git", "checkout", "-q", "-b", opts.branch], cwd=repo)

        for (source, dest) in pairs:
            target = repo / dest
            if target.exists():
                raise Stop(5, f"le fichier existe déjà dans le dépôt : {dest} (pas d'écrasement)")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            if sha256_of(source) != sha256_of(target):
                raise Stop(1, f"copie différente de la source : {dest}")

        run(["git", "add", "--"] + dests, cwd=repo)
        staged = run(["git", "diff", "--cached", "--name-only"], cwd=repo).stdout.split()
        if sorted(staged) != sorted(dests):
            raise Stop(7, f"index inattendu : {staged} au lieu de {dests}")

        run(["git", "-c", f"user.name={opts.name}", "-c", f"user.email={opts.email}",
             "commit", "-q", "-m", opts.message], cwd=repo)
        commit = run(["git", "rev-parse", "HEAD"], cwd=repo).stdout.strip()

        pushed = False
        if not opts.dry_run:
            run(["git", "push", "-q", "-u", "origin", opts.branch], cwd=repo, env=env)
            pushed = True
        return {
            "url": opts.url, "base": opts.base, "branch": opts.branch,
            "commit": commit, "pushed": pushed,
            "files": [{"path": d, "sha256": sha256_of(repo / d)} for d in dests],
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--url", required=True)
    p.add_argument("--base", required=True)
    p.add_argument("--branch", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--email", required=True)
    p.add_argument("--message", required=True)
    p.add_argument("--file", action="append", required=True, metavar="SOURCE:CHEMIN")
    p.add_argument("--workdir")
    p.add_argument("--expected-fingerprint")
    p.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str]) -> int:
    try:
        opts = build_parser().parse_args(argv[1:])
    except SystemExit as exc:
        return 2 if exc.code else 0
    if opts.branch == opts.base:
        print("la branche cible doit différer de la base", file=sys.stderr)
        return 2
    try:
        print(json.dumps(deliver(opts), ensure_ascii=False, indent=2))
        return 0
    except Stop as stop:
        print(f"ERREUR : {stop}", file=sys.stderr)
        return stop.code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
