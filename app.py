import streamlit as st

from utils.auth import get_user_email, get_user_id

st.set_page_config(
    page_title="作業記録",
    page_icon="⏱️",
    layout="centered",
    initial_sidebar_state="auto",
)

# モバイル最適化 CSS
st.markdown(
    """
<style>
    /* ボタン大きく */
    .stButton > button {
        width: 100%;
        min-height: 3.2rem;
        font-size: 1.05rem;
        font-weight: 600;
        border-radius: 10px;
        margin-top: 4px;
    }
    /* フォーム入力 */
    .stTextInput > div > input,
    .stSelectbox > div > div {
        min-height: 3rem;
        font-size: 1rem;
    }
    /* メトリクスを中央寄せ */
    [data-testid="metric-container"] {
        text-align: center;
    }
    /* タイマー表示 */
    .elapsed {
        font-size: 2.8rem;
        font-weight: 800;
        color: #2563EB;
        text-align: center;
        letter-spacing: 0.05em;
        padding: 12px 0;
    }
    /* カード風コンテナに余白 */
    [data-testid="stVerticalBlock"] > div:has(> [data-testid="stVerticalBlockBorderWrapper"]) {
        margin-bottom: 8px;
    }
</style>
""",
    unsafe_allow_html=True,
)

if st.user.is_logged_in:
    user_email = get_user_email()

    # サイドバーにユーザー情報・ログアウト
    with st.sidebar:
        st.markdown(f"**👤** {user_email or '(unknown user)'}")
        st.button("ログアウト", on_click=st.logout, key="sidebar_logout")
        st.divider()

    if not get_user_id():
        st.error("このアカウントには利用権限がありません。別のアカウントを使う場合はログアウトしてください。")
        st.button("ログアウト", on_click=st.logout, key="denied_logout")
        st.stop()

    pages = [
        st.Page("pages/timer.py", title="タイマー", icon="⏱️", default=True),
        st.Page("pages/dashboard.py", title="ダッシュボード", icon="📊"),
        st.Page("pages/history.py", title="履歴", icon="📋"),
        st.Page("pages/report.py", title="PDFレポート", icon="📄"),
    ]
else:
    pages = [
        st.Page("pages/login.py", title="ログイン", icon="🔑", default=True),
    ]

pg = st.navigation(pages)
pg.run()
