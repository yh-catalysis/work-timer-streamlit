"""認証と認可のヘルパー。

認証は st.login()（Google OIDC）に任せる。ログイン状態の Cookie は Streamlit が管理する。
認可は Secrets の ALLOWED_EMAILS で行う。未設定や空なら全員を拒否する。
"""

import streamlit as st


def _allowed_emails() -> set[str]:
    raw = st.secrets.get("ALLOWED_EMAILS", [])
    # 文字列を1文字ずつの許可リストと取り違えないよう、リスト以外は1件として扱う
    values = [raw] if isinstance(raw, str) else raw
    return {email for value in values if (email := str(value).strip().lower())}


def get_user_email() -> str:
    """ログイン中のユーザーのメールアドレスを返す。無ければ空文字。"""
    return str(st.user.get("email") or "").strip()


def get_user_id() -> str | None:
    """利用を許可されたユーザーの ID（Google の sub クレーム）を返す。

    未ログイン、メール未確認、許可リストに無い場合は None。
    """
    if not st.user.is_logged_in or st.user.get("email_verified") is not True:
        return None
    if get_user_email().lower() not in _allowed_emails():
        return None
    return str(st.user.get("sub") or "") or None


def require_user_id() -> str:
    """get_user_id() と同じ。許可されていなければページの実行を止める。"""
    user_id = get_user_id()
    if not user_id:
        st.error("ログインが必要です。")
        st.stop()
    return user_id
