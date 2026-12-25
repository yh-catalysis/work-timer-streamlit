import streamlit as st

st.title("⏱️ 作業記録アプリ")
st.subheader("ログイン")

st.button("Google でログイン", on_click=st.login, type="primary", width="stretch")

st.caption("※ 利用できるのは、管理者が許可したアカウントだけです。")
