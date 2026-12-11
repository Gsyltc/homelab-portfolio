"""Documentation : pages, empreintes, cache, extrait déterministe autour des mots-clés."""

from __future__ import annotations

import hashlib
import re
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from config import DECISIONS
from laya_extract import build_extract, excerpt_groups


class _TextParser(HTMLParser):
    """HTML vers texte : ignore scripts, styles et navigation."""

    SKIP = {"script", "style", "nav", "header", "footer", "noscript", "svg"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag in self.SKIP:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        if tag in {"p", "li", "h1", "h2", "h3", "h4", "tr", "pre", "div", "br"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def html_to_text(content: str) -> str:
    """Texte normalisé (espaces compactés) d'une page HTML ou d'un texte brut."""
    if "<html" in content[:2000].lower() or "<body" in content[:4000].lower():
        parser = _TextParser()
        parser.feed(content)
        content = "".join(parser.parts)
    lines = (re.sub(r"[ \t\xa0]+", " ", line).strip() for line in content.splitlines())
    return "\n".join(line for line in lines if line)


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def get_page(url: str, cache: Path, refresh: bool = False) -> tuple[str | None, str | None]:
    """`(texte, erreur)` : lit le cache, sinon télécharge. Aucune clé, aucun cookie."""
    path = cache / "pages" / (hashlib.sha1(url.encode()).hexdigest() + ".txt")
    if path.exists() and not refresh:
        return path.read_text(encoding="utf-8"), None
    request = urllib.request.Request(url, headers={"User-Agent": "laya-offline-evaluation/1"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read(3_000_000).decode(response.headers.get_content_charset() or "utf-8", "replace")
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return None, f"{type(exc).__name__}: {getattr(exc, 'reason', exc)}"
    text = html_to_text(raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text, None


def decision_excerpt(text: str, decision: str, contract: dict | None = None, targeted: bool = False) -> str:
    """Extrait large (mots-clés de la décision) ou ciblé (termes de preuve du contrat, comme en production)."""
    if targeted and contract is not None:
        return build_extract(contract, text)
    return excerpt_groups(text, [DECISIONS[decision]["keywords"]])
