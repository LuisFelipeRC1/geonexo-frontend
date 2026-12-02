from types import SimpleNamespace

import numpy as np
from streamlit.testing.v1 import AppTest

from premium_workspace import _intervals


def test_interval_options_include_short_and_full_well_ranges():
    intervals=_intervals({'well':SimpleNamespace(depth=np.arange(240,dtype=float))})

    lengths={round(interval['to']-interval['from'])+1 for interval in intervals}

    assert lengths=={32,64,240}


def test_custom_interval_does_not_raise_keyerror():
    app=AppTest.from_string("""
import streamlit as st
from mvp_workspace import toolbar

st.session_state['mvp_well']='coala88'
st.session_state['mvp_count']=64
st.session_state['mvp_interval']='Personalizado'
st.session_state['mvp_start']=100
toolbar()
""").run()

    assert not app.exception
    assert app.number_input(key='mvp_start').value==100
