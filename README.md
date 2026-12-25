# Work Timer App

[English](#english) | [日本語](#日本語)

---

## English

A mobile-friendly work logging app built with Streamlit + Supabase.

This repository is public under the MIT License.
You can reproduce the same setup with your own Supabase project.

### Features

| Page | Description |
| --- | --- |
| Timer | Start/stop work with server-side timestamps |
| Dashboard | Monthly charts (client/task/day breakdown) |
| History | Read-only log list and delete |
| PDF Report | Monthly PDF export with day-overflow handling |

### Local Development (Supabase CLI + Docker)

#### Prerequisites

- Docker
- mise
- uv

#### 1. Install the Supabase CLI

The version is pinned in `mise.toml`.

```bash
mise install
```

#### 2. Start local Supabase

This also applies the schema in `supabase/migrations/`.

```bash
supabase start
```

#### 3. Create a Google OAuth client

In [Google Cloud Console](https://console.cloud.google.com/auth/clients), create an OAuth client of type
"Web application" and add `http://localhost:8501/oauth2callback` to the authorized redirect URIs.

#### 4. Configure secrets

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

| Key | Value |
| --- | --- |
| `SUPABASE_URL` | `API_URL` from `supabase status` |
| `SUPABASE_SECRET_KEY` | `SECRET_KEY` from `supabase status` |
| `ALLOWED_EMAILS` | Google accounts allowed to use the app (empty denies everyone) |
| `[auth]` | OAuth client ID and secret, redirect URI, and a random `cookie_secret` |

#### 5. Run app

```bash
uv run streamlit run app.py
```

Open <http://localhost:8501> and sign in with an allowed Google account.

#### 6. Run tests

```bash
uv run pytest -m "not db"   # no database needed
uv run pytest -m db         # needs supabase start
```

### Cloud Reproduction (Supabase + Streamlit Community Cloud)

1. Create a project at <https://supabase.com>.
2. Apply the schema:

   ```bash
   supabase login
   supabase link --project-ref <your-project-ref>
   supabase db push
   ```

3. Create a secret key (`sb_secret_...`) in Settings > API Keys.
4. Add `https://<your-app>.streamlit.app/oauth2callback` to the redirect URIs of the Google OAuth client.
5. Paste the contents of `.streamlit/secrets.toml.example` with your values into the app's Settings > Secrets.

### Security Notes

- Authentication: Google OIDC via `st.login()`. Streamlit manages the login cookie (30 days).
- Authorization: only verified emails in `ALLOWED_EMAILS` can use the app.
- Database access: only the Streamlit server, with the secret key. `anon` and `authenticated` have no privileges.
- Data isolation: the secret key bypasses RLS, so `utils/work_logs.py` filters every query by user ID. Tests cover this.
- Timestamp tamper resistance: timestamps are set in DB functions via `now()`.

### Tech Stack

- Streamlit
- Supabase (PostgreSQL)
- Plotly
- ReportLab
- uv + mise

---

## 日本語

Streamlit + Supabase を使用した、スマートフォン対応の作業記録 Web アプリです。

このリポジトリは MIT License で公開されています。
自分の Supabase プロジェクトで同じ構成を再現できます。

### 機能

| ページ | 機能 |
| --- | --- |
| タイマー | ワンタップで作業開始・終了（時刻はサーバー側で記録） |
| ダッシュボード | 月別グラフ（相手先・作業内容・日別） |
| 履歴 | 過去記録の閲覧・削除 |
| PDFレポート | 月次PDF出力（+24h表記対応） |

### ローカル開発（Supabase CLI + Docker）

#### 前提

- Docker
- mise
- uv

#### 1. Supabase CLI を導入

版は `mise.toml` で固定しています。

```bash
mise install
```

#### 2. ローカル Supabase 起動

`supabase/migrations/` のスキーマも適用されます。

```bash
supabase start
```

#### 3. Google の OAuth クライアントを作成

[Google Cloud Console](https://console.cloud.google.com/auth/clients) で「ウェブ アプリケーション」の
OAuth クライアントを作り、承認済みのリダイレクト URI に `http://localhost:8501/oauth2callback` を追加します。

#### 4. Secrets 設定

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

| キー | 値 |
| --- | --- |
| `SUPABASE_URL` | `supabase status` の `API_URL` |
| `SUPABASE_SECRET_KEY` | `supabase status` の `SECRET_KEY` |
| `ALLOWED_EMAILS` | 利用を許可する Google アカウント（空なら全員を拒否） |
| `[auth]` | OAuth クライアントの ID とシークレット、リダイレクト URI、ランダムな `cookie_secret` |

#### 5. アプリ起動

```bash
uv run streamlit run app.py
```

<http://localhost:8501> を開き、許可した Google アカウントでログインします。

#### 6. テスト

```bash
uv run pytest -m "not db"   # DB 不要
uv run pytest -m db         # supabase start が必要
```

### クラウド再現（Supabase + Streamlit Community Cloud）

1. <https://supabase.com> でプロジェクトを作成します。
2. スキーマを適用します。

   ```bash
   supabase login
   supabase link --project-ref <your-project-ref>
   supabase db push
   ```

3. Settings > API Keys で secret key（`sb_secret_...`）を作成します。
4. Google の OAuth クライアントのリダイレクト URI に `https://<your-app>.streamlit.app/oauth2callback` を追加します。
5. `.streamlit/secrets.toml.example` の内容に値を入れ、アプリの Settings > Secrets に貼り付けます。

### セキュリティ設計

- 認証: `st.login()` による Google OIDC。ログイン状態の Cookie（30日）は Streamlit が管理
- 認可: `ALLOWED_EMAILS` にある、確認済みのメールアドレスだけが利用可能
- DB アクセス: secret key を持つ Streamlit サーバーだけ。`anon` と `authenticated` には権限なし
- データ分離: secret key は RLS を素通りするため、`utils/work_logs.py` が全クエリを user ID で絞り込む（テストで確認）
- 時刻改ざん防止: 時刻は DB 関数内の `now()` で設定

### 技術スタック

- Streamlit
- Supabase（PostgreSQL）
- Plotly
- ReportLab
- uv + mise
