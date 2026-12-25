# Work Timer App — Project Guidelines

## Architecture

Streamlit multipage app (`st.navigation`) backed by Supabase (PostgreSQL only; Supabase Auth is not used).

```text
app.py                  # Auth gate + navigation router + global mobile CSS
pages/
  login.py              # st.login() button (Google OIDC)
  timer.py              # Work start/stop + resume
  dashboard.py          # Monthly charts (Plotly)
  history.py            # Read-only log list + delete
  report.py             # PDF export
utils/
  auth.py               # Allowlist check: get_user_id(), require_user_id()
  work_logs.py          # The only module that queries work_logs
  supabase_client.py    # Supabase client using the secret key
  pdf_generator.py      # ReportLab PDF (HeiseiKakuGo-W5 CIDFont)
supabase/migrations/    # Source of truth for DB schema
tests/                  # pytest (AppTest + local Supabase)
```

## Security Model

- The Streamlit server is the only DB client. It uses the secret key,
  which **bypasses RLS**.
- Per-user isolation is enforced in `utils/work_logs.py`.
  Every function there takes `user_id` as a required argument and filters by it.
  Never query `work_logs` from pages. Add a function and an isolation test instead.
- `user_id` is Google's `sub` claim (text), not the email address.
- Access is limited to `ALLOWED_EMAILS`. An empty list denies everyone.

## Environment & Tooling

- **Python**: 3.14, managed by `uv` (mise → uv → .venv)
- **Run app**: `uv run streamlit run app.py`
- **Supabase CLI**: pinned in `mise.toml` (`mise install`)
- **Node / npm packages**: mise for Node version, pnpm for package management
  - ⚠️ Never use `npm install -g` or `pnpm add -g` for Supabase
    or other CLI tools. Use mise instead.
- **File creation on this system**: UNC paths (`\\wsl.localhost\...`) are blocked.
  Always write files via WSL:
  `echo '...' | wsl -e bash -ic "python3"`
  or PowerShell here-string piped to `wsl`.

## Key Commands

```bash
uv run streamlit run app.py          # Start app
uv run pytest -m "not db"            # Tests without a database
uv run pytest -m db                  # Tests against local Supabase
supabase start                       # Start local Supabase (Docker required)
supabase stop                        # Stop local Supabase
supabase db reset                    # Re-apply all migrations from scratch
supabase status                      # Show local URLs and keys
```

## Supabase / Database Rules

- **Timestamps are tamper-proof**: `start_time` and `end_time` are set only
  inside RPC functions using `now()`.
  Never accept timestamps from the client.
- **RPC functions must use**:
  - `SECURITY INVOKER` (not DEFINER)
  - `SET search_path = ''` to prevent schema injection
  - `REVOKE EXECUTE ... FROM PUBLIC, anon, authenticated`
    and `GRANT EXECUTE ... TO service_role`
- **Tables**: enable RLS without policies, revoke everything from
  `anon` / `authenticated`, and grant explicitly to `service_role`.
- **Schema change workflow**:
  `supabase migration new <name>` → edit the new file → `supabase db reset`.
  Never edit a migration that has already been applied.

## Streamlit Conventions

- All pages call `require_user_id()` from `utils.auth` as the first meaningful line.
- Session state key for in-progress log ID: `st.session_state["active_log_id"]`
- Mobile-first CSS is injected globally in `app.py`.
  Pages should not re-inject it.
- `st.rerun()` after any DB mutation that changes displayed state.

## Python Validation Routine (app.py / pages)

When editing `app.py` or any file under `pages/`,
run both checks below before finishing:

1. **Pylance / Problems check** (type and optional handling)

- In Copilot coding sessions, use `get_errors` for `app.py` and `pages/`.
- Fix all reported `reportOptional*`, `reportArgumentType`,
  and attribute-access issues.

1. **Ruff lint check** (style and static rules)

- Run: `uv run ruff check .`
- Apply fixes and rerun until clean.

Important: `ruff check` alone is not sufficient.
Ruff mainly catches lint/style rules,
while Pylance catches type-flow issues
(for example optional `None` access and JSON/dict typing mismatches).

## Git

- `.streamlit/secrets.toml` is gitignored — never commit it.
- Commit only after the user has completed local testing.
- Never include `Co-authored-by` trailers in commits.
