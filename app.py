"""GeoNexo Streamlit entry point: three-tab inspection workspace."""

import streamlit as st
import os

st.set_page_config(
    page_title='GeoNexo · Inspeção acústica',
    page_icon='◈',
    layout='wide',
    initial_sidebar_state='collapsed',
)

if os.getenv('GEONEXO_PREMIUM','1')!='0':
    from premium_workspace import run  # noqa: E402
else:
    from mvp_workspace import run  # noqa: E402

run()
