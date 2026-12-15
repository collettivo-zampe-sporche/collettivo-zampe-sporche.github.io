"""Controlli statici essenziali del sito CZS (solo libreria standard)."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
errors = []
ids = []
fragments = []
resources = 0


class SiteParser(HTMLParser):
    def handle_starttag(self, tag, attrs):
        global resources
        a = dict(attrs)
        line = self.getpos()[0]

        def check(condition, message):
            if not condition:
                errors.append(f"index.html:{line}: {message}")

        if "id" in a:
            ids.append(a["id"])
        if tag == "img":
            check(bool(a.get("alt", "").strip()), "Immagine senza testo alternativo")
            check(bool(a.get("src")), "Immagine senza src")
        if tag == "article" and a.get("data-status") == "wip":
            check("hidden" in a, "Scheda WIP non nascosta")
        if tag == "a" and a.get("target") == "_blank":
            rel = set((a.get("rel") or "").lower().split())
            check({"noopener", "noreferrer"} <= rel, "Link esterno senza protezioni")
        if tag == "a" and not a.get("href"):
            check(a.get("aria-disabled") == "true", "Link senza destinazione")
        for key in ("src", "href"):
            value = a.get(key)
            if not value:
                continue
            url = urlsplit(value)
            if url.scheme or url.netloc:
                continue
            if not url.path and url.fragment:
                fragments.append((line, unquote(url.fragment)))
            if url.path:
                path = ROOT / unquote(url.path).lstrip("/")
                resources += 1
                check(path.is_file(), f"Risorsa mancante: {value}")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)


for filename in ("index.html", "style.css", "script.js"):
    if not (ROOT / filename).is_file():
        errors.append(f"File mancante: {filename}")

if (ROOT / "index.html").is_file():
    SiteParser().feed((ROOT / "index.html").read_text(encoding="utf-8"))

for id_, count in Counter(ids).items():
    if count > 1:
        errors.append(f"ID duplicato: {id_}")
for line, fragment in fragments:
    if fragment not in ids:
        errors.append(f"index.html:{line}: Destinazione interna assente: #{fragment}")

if errors:
    for error in errors:
        print(error)
    raise SystemExit(1)

print(f"OK: {resources} riferimenti locali, {len(fragments)} collegamenti interni, "
      f"{len(ids)} ID; controlli immagini, link e WIP superati.")
