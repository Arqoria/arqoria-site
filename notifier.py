"""Email HTML sobre via Resend (optionnel)."""
import logging
import os
from html import escape

import requests

log = logging.getLogger("notifier")
VIEW_LABELS = {"insertion_fse": "Insertion & FSE+", "cfa_of": "CFA / Organismes de formation"}


def build_html(new_opps):
    parts = ["<div style='font-family:Arial,sans-serif;color:#0F172A;max-width:640px'>",
             f"<h2 style='color:#0F4C5C'>Arqoria · Veille ESS &amp; Formation — {len(new_opps)} nouveauté(s)</h2>"]
    for view, label in VIEW_LABELS.items():
        items = [o for o in new_opps if view in o["views"]]
        if not items:
            continue
        parts.append(f"<h3 style='border-bottom:1px solid #E2E8F0;padding-bottom:4px'>{label} ({len(items)})</h3><ul>")
        for o in sorted(items, key=lambda x: x.get("deadline") or "9"):
            dl = (o.get("deadline") or "")[:10] or "non précisée"
            parts.append(f"<li style='margin-bottom:10px'><a href='{escape(o['url'])}'><b>{escape(o['title'])}</b></a><br>"
                         f"<span style='color:#475569'>{escape(o['category_badge'])} · {escape(o['territory'])} · "
                         f"échéance {dl}</span></li>")
        parts.append("</ul>")
    parts.append("</div>")
    return "".join(parts)


def notify(new_opps):
    key, to = os.environ.get("RESEND_API_KEY", ""), os.environ.get("EMAIL_TO", "")
    if not new_opps:
        log.info("Aucune nouveauté : pas d'email.")
        return False
    if not key or not to:
        log.info("RESEND_API_KEY / EMAIL_TO absents : email non envoyé (%d nouveautés).", len(new_opps))
        return False
    sender = os.environ.get("EMAIL_FROM", "onboarding@resend.dev")
    try:
        r = requests.post("https://api.resend.com/emails", headers={"Authorization": f"Bearer {key}"}, timeout=30,
                          json={"from": sender, "to": [t.strip() for t in to.split(",") if t.strip()],
                                "subject": f"Veille ESS & Formation : {len(new_opps)} nouveauté(s)",
                                "html": build_html(new_opps)})
        r.raise_for_status()
        log.info("Email envoyé.")
        return True
    except requests.RequestException as exc:
        log.warning("Envoi email échoué : %s", exc)
        return False
