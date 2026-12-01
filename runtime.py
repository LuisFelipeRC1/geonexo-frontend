"""Resource lifecycle; never loads weights for complete image inspection."""
import os
import threading
from pathlib import Path
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from geonexo_frontend import load_demo_catalog, resolve_model_config

APP_CACHE=Path(__file__).resolve().parent/'.cache'
os.environ.setdefault('HF_HOME',str(APP_CACHE/'huggingface'))

@st.cache_resource(show_spinner=False)
def cached_well(well_id,natural=False):
    cache=os.getenv('GEONEXO_DATA_CACHE',str(APP_CACHE/'waid'))
    if natural:
        from geonexo.data import load_natural_gap_example
        return load_natural_gap_example(cache)
    return load_demo_catalog(cache,well_id)[well_id]

@st.cache_resource(ttl=1800,show_spinner=False)
def cached_model(repo,revision,token):
    import torch
    from geonexo.model import load_model
    from geonexo.model_hub import download_model_bundle
    torch.set_num_threads(1)
    bundle=download_model_bundle(repo,revision=revision,token=token,cache_dir=os.getenv('HF_HOME'))
    model=load_model(bundle.weights_path,architecture=bundle.metadata.get('architecture','unknown'))
    return model,bundle.metadata,bundle.commit_sha,threading.Lock()


def model_config():
    try:secrets=dict(st.secrets)
    except StreamlitSecretNotFoundError:secrets={}
    repo,rev,token=resolve_model_config(secrets)
    return repo,st.session_state.get('model_revision',rev),token


def active_model():
    return cached_model(*model_config())

@st.cache_data(ttl=1800,max_entries=8,show_spinner=False)
def cached_raw(sha,well_id,natural,start,count,_well,_model,_lock):
    from geonexo.service import analyze_interval
    with _lock:
        return analyze_interval(_well,_model,_well.depth[start:start+count],_well.values[start:start+count],start,1e9)

@st.cache_data(ttl=1800,max_entries=8,show_spinner=False)
def cached_lab(sha,well_id,start,count,kind,fraction,seed,_well,_model,_lock):
    from geonexo.service import evaluate_interval
    with _lock:
        return evaluate_interval(_well,_model,_well.depth[start:start+count],_well.values[start:start+count],start,kind,fraction,seed)
