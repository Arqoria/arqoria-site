"""Accès Supabase via l'API REST (PostgREST) — clé service_role côté backend uniquement."""
import logging
import os
from datetime import datetime, timezone

import requests

log = logging.getLogger("storage")
FIELDS = ["id", "source", "title", "issuer", "territory", "url", "dce_url", "deadline", "published_at",
          "views", "category_badge", "complexity", "matched_criteria", "summary"]


def _conf():
    url, key = os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not key:
        raise RuntimeError("SUPABASE_URL et SUPABASE_SERVICE_KEY sont requis (voir .env.example).")
    return url + "/rest/v1", {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def _existing_ids(base, headers):
    ids, start = set(), 0
    while True:
        r = requests.get(f"{base}/opportunities", params={"select": "id"},
                         headers={**headers, "Range": f"{start}-{start + 999}"}, timeout=60)
        r.raise_for_status()
        rows = r.json()
        ids |= {x["id"] for x in rows}
        if len(rows) < 1000:
            return ids
        start += 1000


def save(opps, rejected_ids=()):
    """Upsert ; retourne la liste des VRAIES nouveautés (ids absents avant l'appel).
    rejected_ids : ids collectés ce jour mais désormais exclus/hors périmètre -> is_active = false."""
    base, headers = _conf()
    known = _existing_ids(base, headers)
    now = datetime.now(timezone.utc).isoformat()
    # first_seen_at est volontairement absent du payload : le défaut SQL ne joue qu'à l'insertion
    # et la valeur des lignes existantes est donc préservée par l'upsert.
    rows = [{**{k: o.get(k) for k in FIELDS}, "is_active": True, "updated_at": now} for o in opps]
    for i in range(0, len(rows), 200):
        r = requests.post(f"{base}/opportunities", params={"on_conflict": "id"}, json=rows[i:i + 200],
                          headers={**headers, "Prefer": "resolution=merge-duplicates,return=minimal"}, timeout=60)
        if not r.ok:
            raise RuntimeError(f"Upsert Supabase refusé ({r.status_code}) : {r.text[:300]}")
    # Lignes de ce passage + lignes déjà connues : expiration
    r = requests.patch(f"{base}/opportunities", params={"deadline": f"lt.{now}", "is_active": "eq.true"},
                       json={"is_active": False, "updated_at": now},
                       headers={**headers, "Prefer": "return=minimal"}, timeout=60)
    r.raise_for_status()
    # Lignes déjà en base mais devenues exclues (règles durcies) : désactivation, sans suppression
    kept_ids = {o["id"] for o in opps}
    to_off = sorted((set(rejected_ids) & known) - kept_ids)
    for i in range(0, len(to_off), 100):
        chunk = ",".join('"' + x.replace('"', "") + '"' for x in to_off[i:i + 100])
        r = requests.patch(f"{base}/opportunities", params={"id": f"in.({chunk})", "is_active": "eq.true"},
                           json={"is_active": False, "updated_at": now},
                           headers={**headers, "Prefer": "return=minimal"}, timeout=60)
        r.raise_for_status()
    if to_off:
        log.info("%d ligne(s) devenue(s) exclue(s) désactivée(s).", len(to_off))
    return [o for o in opps if o["id"] not in known]
