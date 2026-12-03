"""Resource lifecycle; never loads weights for complete image inspection."""
import os
import threading
from pathlib import Path
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from geonexo_frontend import load_demo_catalog, resolve_model_config

APP_CACHE=Path(__file__).resolve().parent/'.cache'
os.environ.setdefault('HF_HOME',str(APP_CACHE/'huggingface'))
V2_REVISION='d6bc009d92e2ecd4c0bc56b7123838268954cfc1'

@st.cache_resource(show_spinner=False)
def cached_well(well_id,natural=False):
    cache=os.getenv('GEONEXO_DATA_CACHE',str(APP_CACHE/'waid'))
    if natural:
        from geonexo.data import load_natural_gap_example
        return load_natural_gap_example(cache)
    return load_demo_catalog(cache,well_id)[well_id]

@st.cache_resource(ttl=1800,show_spinner=False)
def cached_model(repo,revision,token,weights_filename='geonexo_cnn_v1.pt',model_path=None):
    import torch
    from geonexo.model import load_model
    from geonexo.model_hub import download_model_bundle
    torch.set_num_threads(1)
    if model_path:
        import json
        path=Path(model_path)
        if path.name!=weights_filename:
            raise ValueError('Nome dos pesos locais não corresponde ao modelo configurado')
        metadata=json.loads(path.with_suffix('.metadata.json').read_text(encoding='utf-8'))
        import hashlib
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        weights_path=path
    else:
        bundle=download_model_bundle(repo,weights_filename=weights_filename,revision=revision,token=token,cache_dir=os.getenv('HF_HOME'))
        metadata=bundle.metadata;sha=bundle.commit_sha;weights_path=bundle.weights_path
    expected='geonexo-unet-v2' if weights_filename=='geonexo_unet_v2.pt' else 'geonexo-cnn-v1'
    actual=metadata.get('model_id') or str(metadata.get('artifact_version','')).removesuffix('.0.0')
    if actual!=expected:
        raise ValueError('Metadados incompatíveis com o arquivo de pesos selecionado')
    model=load_model(weights_path,architecture=metadata.get('architecture','unknown'))
    return model,metadata,sha,threading.Lock()


def model_config():
    try:secrets=dict(st.secrets)
    except StreamlitSecretNotFoundError:secrets={}
    repo,rev,token=resolve_model_config(secrets)
    profile=str(secrets.get('GEONEXO_MODEL_PROFILE') or os.getenv('GEONEXO_MODEL_PROFILE','v2')).casefold()
    # The deployed app had legacy v1 filename/revision settings. An explicit
    # release profile prevents those settings from silently selecting v1.
    if profile=='v2':
        filename='geonexo_unet_v2.pt';rev=V2_REVISION
    elif profile=='v1':
        filename='geonexo_cnn_v1.pt';rev='main'
    elif profile=='custom':
        filename=secrets.get('GEONEXO_MODEL_FILENAME') or os.getenv('GEONEXO_MODEL_FILENAME','geonexo_unet_v2.pt')
        if filename not in ('geonexo_cnn_v1.pt','geonexo_unet_v2.pt'):
            raise ValueError('GEONEXO_MODEL_FILENAME inválido')
    else:
        raise ValueError('GEONEXO_MODEL_PROFILE inválido')
    model_path=secrets.get('GEONEXO_MODEL_PATH') or os.getenv('GEONEXO_MODEL_PATH')
    return repo,rev,token,filename,model_path


def active_model():
    return cached_model(*model_config())

@st.cache_data(ttl=1800,max_entries=8,show_spinner=False)
def cached_raw(sha,weights_filename,well_id,natural,start,count,_well,_model,_lock):
    from geonexo.service import analyze_interval
    with _lock:
        return analyze_interval(_well,_model,_well.depth[start:start+count],_well.values[start:start+count],start,1e9)

@st.cache_data(ttl=1800,max_entries=8,show_spinner=False)
def cached_lab(sha,weights_filename,well_id,start,count,kind,fraction,seed,_well,_model,_lock):
    from geonexo.service import evaluate_interval
    with _lock:
        return evaluate_interval(_well,_model,_well.depth[start:start+count],_well.values[start:start+count],start,kind,fraction,seed)
