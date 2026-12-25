"""ローカルの Supabase に対する、ユーザーごとの分離と権限のテスト。"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from postgrest.exceptions import APIError
from streamlit.testing.v1 import AppTest

from supabase import Client, create_client
from tests.conftest import google_user
from utils import work_logs

pytestmark = pytest.mark.db


def test_start_is_idempotent_and_complete_sets_end(users: tuple[str, str]) -> None:
    alice, _ = users
    log = work_logs.start(alice)
    assert work_logs.start(alice)["id"] == log["id"]
    active = work_logs.fetch_active(alice)
    assert active is not None
    assert active["id"] == log["id"]

    assert work_logs.complete(alice, log["id"], client="A", task_detail="設計") is True
    assert work_logs.complete(alice, log["id"], client="B", task_detail="上書き") is False
    assert work_logs.fetch_active(alice) is None
    assert work_logs.fetch_past_inputs(alice) == [{"client": "A", "task_detail": "設計"}]


def test_other_users_logs_are_unreachable(users: tuple[str, str]) -> None:
    alice, bob = users
    log = work_logs.start(alice)
    now = datetime.now(UTC)
    period = (now - timedelta(days=1), now + timedelta(days=1))

    assert work_logs.complete(bob, log["id"], client="x", task_detail="x") is False
    assert work_logs.fetch_active(bob) is None
    assert work_logs.complete(alice, log["id"], client="A", task_detail="設計") is True

    assert work_logs.fetch_history(bob) == []
    assert work_logs.fetch_completed_between(bob, *period) == []
    assert work_logs.fetch_past_inputs(bob) == []
    work_logs.delete(bob, log["id"])
    assert [row["id"] for row in work_logs.fetch_completed_between(alice, *period)] == [log["id"]]

    work_logs.delete(alice, log["id"])
    assert work_logs.fetch_history(alice) == []


def test_concurrent_start_creates_one_log(
    users: tuple[str, str], local_supabase: dict[str, str], admin: Client
) -> None:
    alice, _ = users

    def start(_: int) -> str:
        client = create_client(local_supabase["API_URL"], local_supabase["SECRET_KEY"])
        return client.rpc("start_work_log", {"p_user_id": alice}).execute().data["id"]

    with ThreadPoolExecutor(8) as pool:
        ids = set(pool.map(start, range(8)))
    assert len(ids) == 1
    assert len(admin.table("work_logs").select("id").eq("user_id", alice).execute().data) == 1


@pytest.mark.parametrize("role", ["anon", "authenticated"])
def test_public_roles_have_no_access(local_supabase: dict[str, str], users: tuple[str, str], role: str) -> None:
    alice, _ = users
    log = work_logs.start(alice)
    client = create_client(local_supabase["API_URL"], local_supabase["PUBLISHABLE_KEY"])
    if role == "authenticated":
        # Supabase Auth に自分で登録しても、何も読めない
        session = client.auth.sign_up({"email": f"{alice}@example.com", "password": "test-password-123"}).session
        assert session is not None

    table = client.table("work_logs")
    attempts: list[Callable[[], object]] = [
        lambda: table.select("*").execute(),
        lambda: table.insert({"user_id": alice}).execute(),
        lambda: table.update({"client": "x"}).eq("id", log["id"]).execute(),
        lambda: table.delete().eq("id", log["id"]).execute(),
        lambda: client.rpc("start_work_log", {"p_user_id": alice}).execute(),
        lambda: client.rpc(
            "complete_work_log", {"p_user_id": alice, "p_log_id": log["id"], "p_client": "x", "p_task_detail": "x"}
        ).execute(),
    ]
    for attempt in attempts:
        with pytest.raises(APIError) as error:
            attempt()
        assert error.value.code == "42501"


def test_timer_page_records_a_log(
    make_app: Callable[..., AppTest], local_supabase: dict[str, str], users: tuple[str, str]
) -> None:
    alice, _ = users
    at = make_app(
        google_user(sub=alice),
        SUPABASE_URL=local_supabase["API_URL"],
        SUPABASE_SECRET_KEY=local_supabase["SECRET_KEY"],
    ).run()
    at.button(key="start_btn").click().run()
    assert not at.exception
    at.text_input(key="client_new").input("相手先A")
    at.text_area(key="task_new").input("設計").run()
    at.button(key="finish_btn").click().run()
    assert not at.exception

    (row,) = work_logs.fetch_history(alice)
    assert (row["client"], row["task_detail"]) == ("相手先A", "設計")
    assert row["end_time"] is not None
