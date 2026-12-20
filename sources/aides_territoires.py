"""Collecteur Aides-territoires (subventions pour établissements publics de formation)."""
import logging
import os
from datetime import date, datetime

import requests

from . import clean_text

log = logging.getLogger("aides_territoires")
BASE = "https://aides-territoires.beta.gouv.fr"


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()
    except ValueError:
        return None


def collect(config):
    api_key = os.environ.get("AT_API_KEY", "").strip()
    if not api_key:
        log.warning("AT_API_KEY absente : source Aides-territoires ignorée.")
        return []
    cfg = config["aides_territoires"]

    auth = requests.post(f"{BASE}/api/connexion/", headers={"X-AUTH-TOKEN": api_key}, json={}, timeout=30)
    auth.raise_for_status()
    token = auth.json().get("token")
    if not token:
        log.warning("Aides-territoires : pas de token reçu, source ignorée.")
        return []
    headers = {"Authorization": f"Bearer {token}"}

    seen, out, today = set(), [], date.today()
    for kw in cfg["keywords"]:
        url, params = f"{BASE}/api/aids/", {
            "perimeter_id": cfg["perimeter_id"], "aid_type_slugs": "grant",
            "organization_type_slugs": "public-org", "keyword": kw,
        }
        while url:
            resp = requests.get(url, headers=headers, params=params, timeout=60)
            resp.raise_for_status()
            data = resp.json()
            for a in data.get("results", []):
                aid = f"at_{a.get('id')}"
                if aid in seen:
                    continue
                title = clean_text(a.get("name") or "")
                deadline = _parse_date(a.get("submission_deadline"))
                if deadline is not None:
                    if deadline < today:
                        continue
                elif not any(k in title.lower() for k in cfg["permanent_title_must_contain"]):
                    continue
                seen.add(aid)
                link = a.get("origin_url") or a.get("url") or ""
                if link.startswith("/"):
                    link = BASE + link
                issuers = a.get("financers") or []
                if isinstance(issuers, list):
                    issuers = [i.get("name") if isinstance(i, dict) else str(i) for i in issuers]
                out.append({
                    "id": aid, "source": "aides_territoires", "title": title,
                    "issuer": clean_text(", ".join(i for i in issuers if i)) or "Aides-territoires",
                    "territory": "PACA / National", "url": link, "dce_url": None,
                    "deadline": deadline.isoformat() if deadline else None,
                    "published_at": a.get("date_created") or a.get("date_published"),
                    "cpv": [], "text": clean_text(" ".join(filter(None, [a.get("description"), a.get("eligibility")]))),
                    "extra": {"keyword": kw},
                })
            url, params = data.get("next"), None   # `next` est une URL complète
    log.info("Aides-territoires : %d aides retenues", len(out))
    return out
