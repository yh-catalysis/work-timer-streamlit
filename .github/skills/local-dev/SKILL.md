---
name: local-dev
description: "Local Supabase development workflow for this project. Use when: starting or stopping local Supabase, applying schema changes, resetting the database, running tests, or checking local connection info."
---

# Local Development Workflow

## Prerequisites

- Docker running
- `mise install` (installs the Supabase CLI version pinned in `mise.toml`)

## Start Local Supabase

```bash
supabase start    # first run pulls Docker images
supabase status   # show URLs and keys
```

## Set Up Secrets

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

- `SUPABASE_URL`: `http://127.0.0.1:54321`
- `SUPABASE_SECRET_KEY`: `sb_secret_...` from `supabase status`
- `ALLOWED_EMAILS` and `[auth]`: see README

## Change the Schema

```bash
supabase migration new <name>   # then edit the new file
supabase db reset
```

`supabase db reset` drops and recreates the local DB, then re-applies all migrations.
⚠️ All local data is lost.

## Test and Run

```bash
uv run pytest -m "not db"   # no database needed
uv run pytest -m db         # needs supabase start
uv run streamlit run app.py # http://localhost:8501
```

## Stop Local Supabase

```bash
supabase stop
```
