import json
import subprocess
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from supabase import Client, create_client
from utils import work_logs

ROOT = Path(__file__).parent.parent
EMAIL = "alice@example.com"


def google_user(sub: str = "sub-alice", **overrides: Any) -> dict[str, Any]:
    return {"is_logged_in": True, "sub": sub, "email": EMAIL, "email_verified": True, **overrides}


@pytest.fixture
def make_app() -> Callable[..., AppTest]:
    """app.py を描画する AppTest を作る。"""

    def _make(user: dict[str, Any], **secrets: Any) -> AppTest:
        st.cache_data.clear()
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
        at.user = user
        # 開発者の手元の secrets.toml を読まないよう、使うキーはすべて上書きする
        values = {
            "SUPABASE_URL": "http://127.0.0.1:1",
            "SUPABASE_SECRET_KEY": "sb_secret_dummy",
            "ALLOWED_EMAILS": [EMAIL],
            **secrets,
        }
        for key, value in values.items():
            at.secrets[key] = value
        return at

    return _make


@pytest.fixture(scope="session")
def local_supabase() -> dict[str, str]:
    """`supabase start` で起動したローカルの接続情報。クラウドには決してつながない。"""
    result = subprocess.run(["supabase", "status", "-o", "json"], cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        pytest.fail("ローカルの Supabase が動いていません。`supabase start` を実行してください。")
    status: dict[str, str] = json.loads(result.stdout)
    assert status["API_URL"].startswith("http://127.0.0.1:")
    return status


@pytest.fixture
def admin(local_supabase: dict[str, str], monkeypatch: pytest.MonkeyPatch) -> Client:
    client = create_client(local_supabase["API_URL"], local_supabase["SECRET_KEY"])
    monkeypatch.setattr(work_logs, "get_client", lambda: client)
    return client


@pytest.fixture
def users(admin: Client) -> Iterator[tuple[str, str]]:
    """テストごとに新しい2人のユーザー ID。終わったら記録を消す。"""
    pair = (f"test-{uuid.uuid4()}", f"test-{uuid.uuid4()}")
    yield pair
    admin.table("work_logs").delete().in_("user_id", list(pair)).execute()
