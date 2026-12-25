"""work_logs へのアクセスをまとめたモジュール。

secret key は RLS を素通りするので、ユーザーごとの分離はここで守る。
すべての関数は user_id を必須の引数に取り、必ずその user_id で絞り込む。
work_logs を触る処理は、ページに直接書かずここに足すこと。
"""

from datetime import datetime
from typing import Any, cast

from utils.supabase_client import get_client

WorkLog = dict[str, Any]


def _rows(data: object) -> list[WorkLog]:
    if not isinstance(data, list):
        return []
    return [cast("WorkLog", row) for row in data if isinstance(row, dict)]


def start(user_id: str) -> WorkLog:
    """作業を開始する。進行中の記録があれば、それを返す。"""
    data = get_client().rpc("start_work_log", {"p_user_id": user_id}).execute().data
    if not isinstance(data, dict) or not data.get("id"):
        msg = "作業開始の記録を取得できませんでした。"
        raise RuntimeError(msg)
    return cast("WorkLog", data)


def complete(user_id: str, log_id: str, *, client: str, task_detail: str) -> bool:
    """作業を終了する。対象が無い（終了済み、削除済みなど）なら False。"""
    params = {"p_user_id": user_id, "p_log_id": log_id, "p_client": client, "p_task_detail": task_detail}
    return get_client().rpc("complete_work_log", params).execute().data is True


def fetch_active(user_id: str) -> WorkLog | None:
    """進行中の記録を返す。"""
    resp = (
        get_client()
        .table("work_logs")
        .select("id, start_time")
        .eq("user_id", user_id)
        .is_("end_time", "null")
        .limit(1)
        .execute()
    )
    return next(iter(_rows(resp.data)), None)


def fetch_history(user_id: str) -> list[WorkLog]:
    """全記録を新しい順に返す。"""
    resp = get_client().table("work_logs").select("*").eq("user_id", user_id).order("start_time", desc=True).execute()
    return _rows(resp.data)


def fetch_completed_between(user_id: str, start: datetime, end: datetime) -> list[WorkLog]:
    """開始時刻が start 以上 end 未満の、完了済みの記録を古い順に返す。"""
    resp = (
        get_client()
        .table("work_logs")
        .select("*")
        .eq("user_id", user_id)
        .not_.is_("end_time", "null")
        .gte("start_time", start.isoformat())
        .lt("start_time", end.isoformat())
        .order("start_time")
        .execute()
    )
    return _rows(resp.data)


def fetch_past_inputs(user_id: str) -> list[WorkLog]:
    """完了済みの記録の相手先と作業内容を、新しい順に返す。"""
    resp = (
        get_client()
        .table("work_logs")
        .select("client, task_detail")
        .eq("user_id", user_id)
        .not_.is_("end_time", "null")
        .order("end_time", desc=True)
        .execute()
    )
    return _rows(resp.data)


def delete(user_id: str, log_id: str) -> None:
    """記録を削除する。他人の記録は対象にならない。"""
    get_client().table("work_logs").delete().eq("id", log_id).eq("user_id", user_id).execute()
