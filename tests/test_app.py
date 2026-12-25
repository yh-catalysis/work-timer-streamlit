"""ログイン前後の描画と、利用権限の判定。DB にはつながない。"""

from collections.abc import Callable
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from tests.conftest import EMAIL, google_user
from utils import work_logs

MakeApp = Callable[..., AppTest]
LOG = {
    "id": "log-1",
    "start_time": "2026-01-05T14:00:00+00:00",
    "end_time": "2026-01-05T16:30:00+00:00",
    "client": "相手先A",
    "task_detail": "設計",
}


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """DB アクセスを差し替え、渡された user_id を記録する。"""
    seen: list[str] = []

    def fake(result: Any) -> Callable[..., Any]:
        def _call(user_id: str, *_args: Any, **_kwargs: Any) -> Any:
            seen.append(user_id)
            return result

        return _call

    monkeypatch.setattr(work_logs, "fetch_active", fake(None))
    monkeypatch.setattr(work_logs, "fetch_history", fake([dict(LOG)]))
    monkeypatch.setattr(work_logs, "fetch_completed_between", fake([dict(LOG)]))
    return seen


def titles(at: AppTest) -> list[str]:
    return [title.value for title in at.title]


def test_logged_out_shows_login_only(make_app: MakeApp, calls: list[str]) -> None:
    at = make_app({"is_logged_in": False}).run()
    assert not at.exception
    assert [button.label for button in at.button] == ["Google でログイン"]
    assert calls == []


@pytest.mark.parametrize(
    ("user", "allowed"),
    [
        (google_user(), []),
        (google_user(), ""),
        (google_user(), ["bob@example.com"]),
        (google_user(email_verified=False), [EMAIL]),
        (google_user(email_verified="false"), [EMAIL]),
        (google_user(email=None), [EMAIL, ""]),
        (google_user(sub=""), [EMAIL]),
    ],
    ids=["empty-list", "empty-string", "not-listed", "unverified", "unverified-string", "no-email", "no-sub"],
)
def test_denied(make_app: MakeApp, calls: list[str], user: dict[str, Any], allowed: Any) -> None:
    at = make_app(user, ALLOWED_EMAILS=allowed).run()
    assert not at.exception
    assert "利用権限がありません" in at.error[0].value
    assert titles(at) == []
    assert calls == []


def test_allowed_ignores_case_and_spaces(make_app: MakeApp, calls: list[str]) -> None:
    at = make_app(google_user(email="Alice@Example.com"), ALLOWED_EMAILS=[" ALICE@example.com "]).run()
    assert not at.exception
    assert titles(at) == ["⏱️ 作業タイマー"]
    assert calls == ["sub-alice"]


@pytest.mark.parametrize(
    ("page", "title"),
    [
        ("pages/dashboard.py", "📊 ダッシュボード"),
        ("pages/history.py", "📋 作業履歴"),
        ("pages/report.py", "📄 PDFレポート出力"),
    ],
)
def test_pages_render(make_app: MakeApp, calls: list[str], page: str, title: str) -> None:
    at = make_app(google_user()).run()
    at.switch_page(page).run()
    assert not at.exception
    assert titles(at) == [title]
    assert set(calls) == {"sub-alice"}
