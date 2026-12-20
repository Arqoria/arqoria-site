# Arqoria · Veille ESS & Formation

Veille automatisée, 100 % déterministe (aucun LLM, aucun score), des financements publics et marchés de formation / insertion.
Territoire pilote : Alpes-Maritimes (06) & PACA + national FSE+.

Sources : **BOAMP** (marchés de services), **fse.gouv.fr** (appels FSE+), **Aides-territoires** (subventions, clé API requise).

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # puis renseigner les clés
```

## Utilisation

```bash
python main.py --dry-run   # collecte + filtrage, aucune écriture BDD, aucun email
python main.py             # run complet : upsert Supabase + email des nouveautés
```

Sans `AT_API_KEY`, la source Aides-territoires est simplement ignorée (avertissement dans les logs).
Sans `RESEND_API_KEY` / `EMAIL_TO`, aucun email n'est envoyé.

## Réglages

Tout le filtrage est dans `config.json` : départements BOAMP (⚠️ sans zéro initial : `6`, pas `06`), régions FSE+,
mots-clés par vue (`insertion_fse`, `cfa_of`), préfixes CPV (`853*` insertion, `80*` formation) et `exclude_keywords`.

## Base Supabase

Table `public.opportunities` (RLS activée). Le backend écrit avec `SUPABASE_SERVICE_KEY` (secret, jamais dans le front).
`first_seen_at` n'est pas envoyé à l'upsert : sa valeur d'origine est conservée, ce qui permet de repérer les vraies nouveautés.
Les lignes dont l'échéance est passée passent à `is_active = false`.

## Front (`web/`)

HTML/CSS/JS vanilla, sans build : déployable tel quel sur GitHub Pages / Cloudflare Pages (dossier `web`).
Renseigner `SUPABASE_URL` et `SUPABASE_ANON_KEY` (clé **anon** uniquement) en haut de `web/app.js`.
Le front appelle `POST /rest/v1/rpc/get_demo_opportunities` avec `{ "p_view": "insertion_fse" | "cfa_of" }`.
Tant que les clés sont vides, un jeu de démonstration fictif s'affiche.
Vues : `?vue=insertion` ou `?vue=cfa`. Statuts, checklists et exports restent dans le navigateur (`localStorage`).

## Automatisation

`.github/workflows/veille.yml` : exécution quotidienne à 08h00 (heure de Paris) + lancement manuel.
Secrets à créer dans GitHub : `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `AT_API_KEY`, `RESEND_API_KEY`, `EMAIL_FROM`, `EMAIL_TO`.

Licence Ouverte Etalab 2.0 — Sources officielles : BOAMP, fse.gouv.fr & Aides-territoires.
