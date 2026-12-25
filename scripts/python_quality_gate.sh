#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "[1/3] Ruff"
uv run ruff check --fix .
uv run ruff format .

echo "[2/3] Pytest（DB のテストには supabase start が要る）"
uv run pytest

echo "[3/3] Pylance confirm"
echo "Open VS Code Problems and confirm no Pylance errors for app.py/pages/utils."
echo "Done"
