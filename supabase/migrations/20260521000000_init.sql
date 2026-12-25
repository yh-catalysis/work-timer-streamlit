-- =============================================================
-- アクセス制御の方針
-- このスキーマに触るのは、secret key（service_role）を持つ Streamlit サーバーだけ。
--   - anon / authenticated には権限もポリシーも与えない（publishable key では何も読めない）
--   - service_role は RLS を素通りするので、ユーザーごとの分離はアプリ側の
--     utils/work_logs.py が user_id の絞り込みで行う
--   - 新しいテーブルは Data API に自動で公開されないので、GRANT を明示する
-- =============================================================

CREATE TABLE public.work_logs (
  id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  -- Google の ID トークンの sub クレーム。メールアドレスと違って変わらず、再利用もされない
  user_id     text        NOT NULL CHECK (user_id <> ''),
  start_time  timestamptz NOT NULL DEFAULT now(),
  end_time    timestamptz,
  client      text,
  task_detail text,
  created_at  timestamptz NOT NULL DEFAULT now(),
  CHECK (end_time >= start_time)
);

CREATE INDEX idx_work_logs_user_start ON public.work_logs (user_id, start_time DESC);

-- 進行中の記録は1人1件まで（複数のタブから同時に開始しても重複しない）
CREATE UNIQUE INDEX uq_work_logs_active ON public.work_logs (user_id) WHERE end_time IS NULL;

ALTER TABLE public.work_logs ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.work_logs FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.work_logs TO service_role;

-- =============================================================
-- RPC: 作業開始 -- start_time は DB の now() で設定する
-- 進行中の記録があれば、新しく作らずにそれを返す
-- =============================================================
CREATE FUNCTION public.start_work_log(p_user_id text)
RETURNS public.work_logs
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $$
DECLARE
  v_log public.work_logs;
BEGIN
  INSERT INTO public.work_logs (user_id)
  VALUES (p_user_id)
  ON CONFLICT (user_id) WHERE end_time IS NULL DO NOTHING
  RETURNING * INTO v_log;

  IF v_log.id IS NULL THEN
    SELECT * INTO v_log
      FROM public.work_logs
     WHERE user_id = p_user_id
       AND end_time IS NULL;
  END IF;

  RETURN v_log;
END;
$$;

-- =============================================================
-- RPC: 作業終了 -- end_time は DB の now() で設定する
-- 終了できたら true。対象が無い（他人の記録、終了済み、削除済み）なら false
-- =============================================================
CREATE FUNCTION public.complete_work_log(
  p_user_id     text,
  p_log_id      uuid,
  p_client      text,
  p_task_detail text
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $$
BEGIN
  UPDATE public.work_logs
     SET end_time    = now(),
         client      = p_client,
         task_detail = p_task_detail
   WHERE id      = p_log_id
     AND user_id = p_user_id
     AND end_time IS NULL;
  RETURN FOUND;
END;
$$;

-- 関数の EXECUTE は既定で PUBLIC に付くので、PUBLIC からも外す
REVOKE EXECUTE ON FUNCTION public.start_work_log(text) FROM PUBLIC, anon, authenticated;
REVOKE EXECUTE ON FUNCTION public.complete_work_log(text, uuid, text, text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.start_work_log(text) TO service_role;
GRANT EXECUTE ON FUNCTION public.complete_work_log(text, uuid, text, text) TO service_role;
