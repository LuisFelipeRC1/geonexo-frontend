"""GeoNexo Streamlit entry point: three-tab inspection workspace."""

import streamlit as st

st.set_page_config(
    page_title='GeoNexo · Inspeção acústica',
    page_icon='◈',
    layout='wide',
    initial_sidebar_state='collapsed',
)

from mvp_workspace import run  # noqa: E402

run()
