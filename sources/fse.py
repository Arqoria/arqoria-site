"""Collecteur FSE+ (fse.gouv.fr, appels à projets ouverts)."""
import hashlib
import logging
import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from . import clean_text

log = logging.getLogger("fse")
ENDPOINT = "https://fse.gouv.fr/les-appels-a-projets"
HEADERS = {"User-Agent": "Arqoria-Veille/1.0 (veille publique)"}
TERRITORY = {"35": "PACA", "53": "National (France entière)", "24": "National (volet national)"}
# Blocs parasites à retirer avant d'extraire le texte d'une fiche
NOISE_SELECTORS = ["nav", "header", "footer", "script", "style", "dialog", ".fr-modal", ".fr-alert",
                   ".fr-breadcrumb", ".fr-follow", ".fr-newsletter", "form"]
NOISE_PHRASES = ("abonnez-vous", "être alerté", "etre alerte", "fil d'ariane", "fil d’ariane")


def _dt(value):
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (ValueError, AttributeError):
        return None


REGION_PREFIX = re.compile(r"^\s*(PACA|Provence-Alpes-Côte d['’]Azur|Volet national|National|France entière)\s*_+\s*", re.I)
HEADER_STARTS = ("publié", "clôturé", "clôture", "informations générales", "éligibilité", "objectifs", "date limite",
                 "ouvert", "en cours", "territoire", "porteurs", "public", "financement", "contact")
DATE_RANGE = re.compile(r"^\s*(du\s+)?\d.*\bau\b\s*\d.*$", re.I)


def clean_title(title):
    """« PACA_ Accompagnement… » -> « PACA — Accompagnement… » ; idem « Volet national_ … »."""
    t = clean_text(title)
    m = REGION_PREFIX.match(t)
    if m:
        t = f"{m.group(1)} — " + t[m.end():]
    else:   # repli : premier « _ » suivi d'une espace dans les 50 premiers caractères
        t = re.sub(r"^(.{2,50}?)\s*_\s+", r"\1 — ", t, count=1)
    return re.sub(r"\s*_\s+", " — ", t).strip()


def _is_header(text):
    """Intitulés de rubrique, mentions de statut et plages « Du … au … » : pas du contenu de description."""
    t = text.strip()
    low = t.lower()
    if len(t) < 60 and (low.startswith(HEADER_STARTS) or DATE_RANGE.match(t)):
        return True
    return bool(DATE_RANGE.match(t) and len(t) < 90)


def _extract_detail(html):
    """Texte de description de l'appel : paragraphes de contenu uniquement (hors en-têtes, dates, modales)."""
    soup = BeautifulSoup(html, "html.parser")
    for sel in NOISE_SELECTORS:
        for el in soup.select(sel):
            el.decompose()
    root = soup.find("main") or soup
    parts, size = [], 0
    for el in root.find_all("p"):
        t = clean_text(el.get_text(" "))
        if len(t) < 60 or _is_header(t) or any(p in t.lower() for p in NOISE_PHRASES):
            continue
        if t in parts:
            continue
        parts.append(t)
        size += len(t)
        if size >= 1500:
            break
    return " ".join(parts)


def _detail_text(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
    except requests.RequestException as exc:
        log.warning("FSE+ : détail indisponible (%s) : %s", url, exc)
        return ""
    return _extract_detail(r.text)


def collect(config):
    cfg = config["fse"]
    now = datetime.now(timezone.utc)
    found = {}
    for region in cfg["regions"]:
        for page in range(cfg["pages"]):
            params = {f"regions[{region}]": region, "page": page}
            try:
                resp = requests.get(ENDPOINT, params=params, headers=HEADERS, timeout=30)
                resp.raise_for_status()
            except requests.RequestException as exc:
                log.warning("FSE+ : région %s page %d en échec : %s", region, page, exc)
                continue
            cards = BeautifulSoup(resp.text, "html.parser").select(".fr-card")
            if not cards:
                break
            for card in cards:
                a = card.select_one(".fr-card__title a")
                if not a or not a.get("href"):
                    continue
                url = urljoin(ENDPOINT, a["href"])
                if url in found:
                    continue
                dates = [_dt(t.get("datetime")) for t in card.select("time[datetime]")]
                dates = [d for d in dates if d]
                published = dates[0] if dates else None
                deadline = dates[1] if len(dates) > 1 else None
                if deadline is None or deadline < now:
                    continue   # sans échéance lisible ou échue : écarté
                found[url] = {
                    "title": clean_title(a.get_text(" ")), "url": url, "published": published,
                    "deadline": deadline, "territory": TERRITORY.get(region, "National"),
                    "desc": "" if _is_header(clean_text((card.select_one(".fr-card__desc") or card).get_text(" ")))
                            else clean_text((card.select_one(".fr-card__desc") or card).get_text(" ")),
                }
            time.sleep(0.5)
    out = []
    for url, f in found.items():
        detail = _detail_text(url)
        out.append({
            "id": "fse_" + (re.sub(r"[^a-z0-9]+", "-", url.rstrip("/").rsplit("/", 1)[-1].lower()).strip("-")
                            or hashlib.md5(url.encode()).hexdigest()[:12]),
            "source": "fse", "title": f["title"], "issuer": "FSE+ — Autorité de gestion",
            "territory": f["territory"], "url": url, "dce_url": None,
            "deadline": f["deadline"].isoformat(),
            "published_at": f["published"].isoformat() if f["published"] else None,
            "cpv": [], "text": clean_text(f["desc"] + " " + detail), "extra": {},
        })
        time.sleep(0.3)
    log.info("FSE+ : %d appels ouverts", len(out))
    return out
