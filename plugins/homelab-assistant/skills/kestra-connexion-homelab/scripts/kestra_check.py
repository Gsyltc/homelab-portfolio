#!/usr/bin/env python3
"""Vérifie en lecture seule l'accès à Kestra à travers Authentik.

Les identifiants sont transmis à curl par l'entrée standard. La sortie ne
contient ni identifiant, ni domaine, ni en-tête, ni corps de réponse brut.
Codes : 0 accès conforme, 1 deploy_stack absent, 2 Kestra non joint.
"""
import json
import os
import re
import subprocess
import sys

# Ordre fixe : la première paire complète est la seule essayée.
CREDENTIALS = (("AUTHENTIK_APP_USER", "AUTHENTIK_APP_PASSWORD"),
               ("AGENT_OIDC_USERNAME", "AGENT_OIDC_APP_PASSWORD"))
MCP_PATH = "/api/v1/main/mcp/default"
TOOL = "deploy_stack"


class Failure(Exception):
    pass


def settings(env):
    domain = env.get("HOMELAB_DOMAIN")
    pair = next((p for p in CREDENTIALS if all(env.get(name) for name in p)), None)
    missing = [] if domain else ["HOMELAB_DOMAIN"]
    if not pair:
        missing.append(" ou ".join(" + ".join(p) for p in CREDENTIALS))
    if missing:
        raise Failure("variables absentes : " + ", ".join(missing))
    user, password = (env[name] for name in pair)
    if not re.fullmatch(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", domain):
        raise Failure("HOMELAB_DOMAIN n'est pas un nom de domaine")
    if ":" in user or any(c in user + password for c in "\r\n"):
        raise Failure("identifiant mal formé")
    escaped = f"{user}:{password}".replace("\\", "\\\\").replace('"', '\\"')
    return f"https://kestra.{domain}", f'user = "{escaped}"\n'


def request(base, config, path, payload=None, session=None):
    command = ["curl", "-q", "-sS", "--max-time", "30", "-D", "-", "-K", "-"]
    if payload is not None:
        command += ["-H", "Content-Type: application/json",
                    "-H", "Accept: application/json, text/event-stream",
                    "--data", json.dumps(payload)]
    if session:
        command += ["-H", f"mcp-session-id: {session}"]
    done = subprocess.run(command + [base + path], input=config.encode(),
                          capture_output=True, check=False)
    if done.returncode:
        # stderr de curl peut nommer le domaine : seul le code est rapporté.
        raise Failure(f"curl a échoué (code {done.returncode}) sur {path}")
    text = done.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    status, headers = 0, {}
    while text.startswith("HTTP/"):
        head, _, text = text.partition("\n\n")
        lines = head.split("\n")
        status = int(lines[0].split()[1])
        headers = {k.strip().lower(): v.strip()
                   for k, _, v in (line.partition(":") for line in lines[1:])}
    if not 200 <= status < 300:
        hint = " (redirection Authentik)" if status in (301, 302, 303, 307) else ""
        raise Failure(f"HTTP {status}{hint} sur {path}")
    return status, headers, text


def decode(text, request_id=None):
    """Lit un objet JSON, ou la réponse JSON-RPC attendue dans un flux SSE."""
    chunks = [line[5:] for line in text.split("\n") if line.startswith("data:")]
    for chunk in chunks or [text]:
        try:
            data = json.loads(chunk)
        except ValueError:
            continue
        if isinstance(data, dict) and (request_id is None or data.get("id") == request_id):
            return data
    raise Failure("réponse illisible")


def rpc(method, request_id=None, params=None):
    message = {"jsonrpc": "2.0", "method": method}
    if request_id is not None:
        message["id"] = request_id
    if params is not None:
        message["params"] = params
    return message


def check(env):
    base, config = settings(env)
    status, _, body = request(base, config, "/api/v1/configs")
    report = {"configs_status": status, "version": decode(body).get("version")}
    _, headers, body = request(base, config, MCP_PATH, rpc("initialize", 1, {
        "protocolVersion": "2025-03-26", "capabilities": {},
        "clientInfo": {"name": "kestra-check", "version": "1.0"}}))
    if "result" not in decode(body, 1):
        raise Failure("initialize refusé par le serveur MCP")
    session = headers.get("mcp-session-id")
    request(base, config, MCP_PATH, rpc("notifications/initialized"), session)
    _, _, body = request(base, config, MCP_PATH, rpc("tools/list", 2, {}), session)
    try:
        report["tools"] = [
            {"name": tool["name"],
             "inputs": sorted(tool.get("inputSchema", {}).get("properties", {}))}
            for tool in decode(body, 2)["result"]["tools"]]
    except (KeyError, TypeError, AttributeError):
        raise Failure("tools/list illisible") from None
    return report


def main():
    try:
        report = check(os.environ)
    except (Failure, OSError, ValueError, IndexError) as error:
        print(f"Kestra non joint : {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if any(t["name"] == TOOL for t in report["tools"]) else 1


if __name__ == "__main__":
    sys.exit(main())
