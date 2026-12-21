"""Arqoria · Veille ESS & Formation — point d'entrée."""
import argparse
import json
import logging
import sys
from collections import Counter
from pathlib import Path

try:
    from dotenv import load_dotenv  # facultatif
    load_dotenv()
except ImportError:
    import os
    env = Path(__file__).with_name(".env")
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

from sources import aides_territoires, boamp, fse
import analyzer

log = logging.getLogger("veille")
COLLECTORS = [("boamp", boamp), ("fse", fse), ("aides_territoires", aides_territoires)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="collecte + filtrage, sans BDD ni email")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = json.loads(Path(__file__).with_name("config.json").read_text(encoding="utf-8"))

    raw, failures = [], []
    for name, mod in COLLECTORS:
        try:
            items = mod.collect(config)
            log.info("%s : %d brutes", name, len(items))
            raw += items
        except Exception as exc:  # une source en panne ne bloque pas les autres
            log.error("Source %s en échec : %s", name, exc)
            failures.append(name)
    kept, rejected = analyzer.analyze(raw, config)

    if args.dry_run:
        print(f"\n=== DRY-RUN : {len(raw)} brutes -> {len(kept)} retenues, {len(rejected)} rejetées ===")
        print("Par source :", dict(Counter(o["source"] for o in kept)))
        print("Par vue    :", dict(Counter(v for o in kept for v in o["views"])))
        for src in dict.fromkeys(o["source"] for o in kept):
            for view in ("insertion_fse", "cfa_of"):
                rows = [o for o in kept if o["source"] == src and view in o["views"]]
                if not rows:
                    continue
                print(f"\n--- {src} / {view} ({len(rows)}) ---")
                for o in rows:
                    print(f"* [{o['category_badge']}|{o['complexity']}] {o['title'][:110]}\n"
                          f"    {o['issuer'][:50]} · {o['territory']} · éch. {(o.get('deadline') or '—')[:10]}"
                          f" · critères: {', '.join(o['matched_criteria'][:5])}\n    {o['url']}")
        if failures:
            print("\nSources en échec :", ", ".join(failures))
        return 1 if failures and not kept else 0

    if failures and not kept:
        log.error("Toutes les sources ont échoué : aucune écriture.")
        return 1
    import storage, notifier
    new = storage.save(kept, [o["id"] for o, _ in rejected])
    log.info("%d retenues, %d nouveautés.", len(kept), len(new))
    notifier.notify(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
