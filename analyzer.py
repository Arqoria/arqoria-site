"""Filtrage et classement 100 % déterministes, pilotés par config.json."""
import re

from sources import clean_text

SUMMARY_MAX = 240


_APOS = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'", "\u2032": "'", "`": "'", "\u00b4": "'",
                       "\u00a0": " ", "\u202f": " "})


def norm(text):
    """Minuscules, apostrophes typographiques (’ ‘ ʼ ′ ´ `) ramenées à ', espaces insécables ramenés à un espace."""
    return re.sub(r"\s+", " ", str(text or "").translate(_APOS).lower()).strip()


def _find(haystack, keywords):
    """Mots-clés présents (mot entier pour les sigles courts, sous-chaîne sinon). Comparaison normalisée."""
    haystack = norm(haystack)
    hits = []
    for kw in keywords:
        k = norm(kw)
        pattern = rf"(?<!\w){re.escape(k)}(?!\w)" if len(k) <= 4 else re.escape(k)
        if re.search(pattern, haystack):
            hits.append(kw)
    return hits


def make_summary(text, title=""):
    text = clean_text(text)
    if not text or text.lower() == title.lower():
        return ""
    if len(text) <= SUMMARY_MAX:
        return text
    cut = text[:SUMMARY_MAX - 1].rsplit(" ", 1)[0].rstrip(" ,;:.-")
    return cut + "…"


def _badge_complexity(o):
    src = o["source"]
    if src == "fse":
        return "FSE+", "Lourd"
    if src == "aides_territoires":
        return "SUBVENTION CFA / PUBLIC", "Léger"
    extra = o.get("extra", {})
    hay = norm(f"{o['title']} {o['text']} {extra.get('procedure', '')}")
    if re.search(r"(?<!\w)mapa(?!\w)", hay) or "procédure adaptée" in hay or "procedure adaptee" in hay:
        return None, "Moyen"          # MAPA / procédure adaptée : prioritaire sur tout le reste
    if extra.get("format") == "EFORMS" or re.search(r"accords?[- ]cadres?", hay):
        return None, "Lourd"          # gros marchés européens, accords-cadres
    return None, "Moyen"


def analyze(opps, config):
    """Retourne (retenues, rejetées) ; chaque retenue reçoit views/badge/complexity/matched_criteria/summary."""
    excl = list(config["exclude_keywords"])
    views_cfg = config["views"]
    kept, rejected = [], []
    for o in opps:
        hay = norm(f"{o['title']} {o['text']}")
        bad = _find(hay, excl)   # exclusions : priorité absolue, avant tout autre test
        if bad:
            rejected.append((o, f"exclu: {', '.join(bad)}"))
            continue
        views, matched = [], []
        cpvs = [c for c in o.get("cpv", []) if c]
        for view, vc in views_cfg.items():
            cpv_hit = [c for c in cpvs if any(c.startswith(p) for p in vc["cpv_prefixes"])]
            kw_hit = _find(hay, vc["keywords"])
            ok = False
            if o["source"] == "boamp":
                ok = bool(cpv_hit)                      # BOAMP : le CPV fait foi...
                if not ok:                              # ...sauf CPV absent/hors vue : mots-clés forts dans le titre
                    title_hit = _find(o["title"], vc.get("title_keywords_boamp", []))
                    if title_hit:
                        ok, kw_hit = True, title_hit
            elif o["source"] == "fse":
                ok = view == "insertion_fse"            # FSE+ non exclus -> insertion
            elif o["source"] == "aides_territoires":
                ok = view == "cfa_of" or bool(kw_hit and view == "insertion_fse")
            if ok:
                views.append(view)
                matched += [f"CPV {c}" for c in cpv_hit] + kw_hit
        if not views:
            rejected.append((o, "hors périmètre (CPV/vue)"))
            continue
        badge, complexity = _badge_complexity(o)
        if badge is None:
            badge = "MARCHÉ INSERTION" if views == ["insertion_fse"] else "MARCHÉ FORMATION"
        o.update(views=views, category_badge=badge, complexity=complexity,
                 matched_criteria=list(dict.fromkeys(matched)), summary=make_summary(o["text"], o["title"]))
        kept.append(o)
    return kept, rejected
