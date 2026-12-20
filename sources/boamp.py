"""Collecteur BOAMP (Opendatasoft, dataset `boamp`)."""
import json
import logging
import re

import requests

from . import clean_text

log = logging.getLogger("boamp")
ENDPOINT = "https://boamp-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/boamp/records"


def _walk(node):
    """Parcours récursif de toutes les paires (clé, valeur) d'une structure JSON."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield k, v
            yield from _walk(v)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)


def _first_str(value):
    """Extrait une chaîne d'une valeur eForms (str, {'#text':..}, liste...)."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return _first_str(value.get("#text") or value.get("value") or next(iter(value.values()), ""))
    if isinstance(value, list):
        for v in value:
            s = _first_str(v)
            if s:
                return s
    return ""


def parse_donnees(raw):
    """Retourne (cpv, description, url_profil_acheteur, format) depuis le champ `donnees`."""
    data = raw
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except ValueError:
            return "", "", "", "inconnu"
    if not isinstance(data, dict):
        return "", "", "", "inconnu"

    # --- FNSimple
    initial = data.get("initial") if isinstance(data.get("initial"), dict) else None
    if initial is not None:
        nature = initial.get("natureMarche") or {}
        cpv = (((nature.get("codeCPV") or {}).get("objetPrincipal") or {}).get("classPrincipale")) or ""
        desc = nature.get("description") or ""
        url = (initial.get("communication") or {}).get("urlProfilAch") or ""
        return str(cpv), clean_text(desc), url, "FNSimple"

    # --- EFORMS
    cpv, desc, url = "", "", ""
    for key, val in _walk(data):
        key = str(key).split(":")[-1]   # tolère avec ou sans préfixe cbc:/cac:
        if not cpv and key == "ItemClassificationCode":
            cpv = _first_str(val)
        elif not url and key == "URI":
            u = _first_str(val)
            if u.startswith("http") and "boamp.fr" not in u:
                url = u
        elif not desc and key == "Description":
            desc = _first_str(val)
    return str(cpv), clean_text(desc), url, "EFORMS"


def _as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def _where(deps):
    lst = ", ".join(f"'{d}'" for d in deps)
    return (
        f"(code_departement IN ({lst}) OR code_departement_prestation IN ({lst})) "
        "AND type_marche = 'SERVICES' AND datelimitereponse >= now()"
    )


def collect(config):
    cfg = config["boamp"]
    deps = cfg["departements"]
    pilote = cfg.get("departement_pilote", "6")
    out, offset, total = [], 0, None
    while True:
        params = {"where": _where(deps), "limit": 100, "offset": offset, "order_by": "datelimitereponse"}
        resp = requests.get(ENDPOINT, params=params, timeout=60)
        resp.raise_for_status()
        payload = resp.json()
        total = payload.get("total_count", 0)
        rows = payload.get("results", [])
        for r in rows:
            nature = (r.get("nature_libelle") or "").lower()
            if "résultat" in nature or "attribution" in nature:
                continue
            cpv, desc, profil, fmt = parse_donnees(r.get("donnees"))
            cpv_list = [str(c) for c in _as_list(r.get("code_cpv")) if c] or ([cpv] if cpv else [])
            r_deps = {str(d) for d in _as_list(r.get("code_departement")) + _as_list(r.get("code_departement_prestation"))}
            if pilote in r_deps:
                territory = "Alpes-Maritimes (06)"
            else:
                shown = ", ".join(sorted(r_deps & set(deps), key=lambda d: int(d))) or "?"
                territory = f"PACA ({shown})"
            idweb = r.get("idweb") or r.get("id") or ""
            out.append({
                "id": f"boamp_{idweb}",
                "source": "boamp",
                "title": clean_text(r.get("objet") or ""),
                "issuer": clean_text(r.get("nomacheteur") or ""),
                "territory": territory,
                "url": r.get("url_avis") or f"https://www.boamp.fr/pages/avis/?q=idweb:{idweb}",
                "dce_url": profil or None,
                "deadline": r.get("datelimitereponse"),
                "published_at": r.get("dateparution"),
                "cpv": cpv_list,
                "text": clean_text(desc),
                "extra": {"format": fmt, "procedure": r.get("procedure_libelle") or "", "nature": r.get("nature_libelle") or ""},
            })
        offset += len(rows)
        log.info("BOAMP : %d/%s lus", offset, total)
        if not rows or offset >= (total or 0):
            break
    return out
