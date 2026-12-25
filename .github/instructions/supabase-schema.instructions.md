---
description: "Use when modifying supabase/migrations/ or any PostgreSQL grant/RPC code. Covers security patterns and the migration workflow."
applyTo: "supabase/migrations/**"
---
# Supabase Schema Conventions

Only the Streamlit server accesses the database, using the secret key (`service_role`).
`service_role` bypasses RLS, so RLS is a closed door for everyone else, not the per-user filter.

## Table Pattern

```sql
CREATE TABLE public.my_table (
  user_id text NOT NULL CHECK (user_id <> ''),  -- Google `sub` claim
  ...
);
ALTER TABLE public.my_table ENABLE ROW LEVEL SECURITY;  -- no policies
REVOKE ALL ON public.my_table FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.my_table TO service_role;
```

New tables are not exposed to the Data API automatically, so the `GRANT` is required.

## RPC Function Pattern

```sql
CREATE FUNCTION public.my_function(p_user_id text, ...)
RETURNS ...
LANGUAGE plpgsql
SECURITY INVOKER          -- not SECURITY DEFINER
SET search_path = ''      -- prevent schema injection
AS $$ ... $$;

REVOKE EXECUTE ON FUNCTION public.my_function(...) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.my_function(...) TO service_role;
```

- Take `p_user_id` and filter every statement by it. `auth.uid()` is always NULL here
- Set timestamps with `now()`; never accept them as arguments
- Revoke from `PUBLIC` too, because Postgres grants `EXECUTE` to it by default

## Migration Workflow

```bash
supabase migration new <name>
supabase db reset
uv run pytest -m db
```

Never edit a migration that has already been applied.
