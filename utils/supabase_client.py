"""Supabase クライアント。

secret key（service_role 権限）を使うので RLS は効かない。
ページから直接使わず、必ず utils.work_logs を通すこと。
"""

import streamlit as st

from supabase import Client, ClientOptions, create_client


def _require_secret(key: str) -> str:
    value = str(st.secrets.get(key, "")).strip()
    if not value:
        msg = f"{key} が未設定です。.streamlit/secrets.toml（Cloud では Secrets）を確認してください。"
        raise ValueError(msg)
    return value


@st.cache_resource(scope="session", show_spinner=False)
def get_client() -> Client:
    """セッションごとに1つのクライアントを返す（HTTP 接続をスレッド間で共有しない）。"""
    return create_client(
        _require_secret("SUPABASE_URL"),
        _require_secret("SUPABASE_SECRET_KEY"),
        # Supabase Auth は使わないので、セッションの保存と更新を止める
        options=ClientOptions(auto_refresh_token=False, persist_session=False),
    )
