from geonexo_frontend import load_demo_catalog, resolve_model_config


def test_model_config_defaults_to_the_requested_public_repository():
    repo_id, revision, token = resolve_model_config({}, {})
    assert repo_id == "LuisFelipeRC/geonexo-models"
    assert revision == "main"
    assert token is None


def test_model_config_reads_streamlit_secrets_and_environment():
    repo_id, revision, token = resolve_model_config(
        {"GEONEXO_MODEL_REPO_ID": "owner/model", "HF_TOKEN": "secret"},
        {"GEONEXO_MODEL_REVISION": "release-v2"},
    )
    assert (repo_id, revision, token) == ("owner/model", "release-v2", "secret")


def test_catalog_uses_backend_waid_parser_and_isolates_wells(monkeypatch, tmp_path):
    def write_sample(well_id, rows, destination):
        destination.write_text("DEPTH;IMG_AMP[0];IMG_AMP[1]\n10,0;1,5;-9999\n", encoding="utf-8")
        return destination

    monkeypatch.setattr("geonexo_frontend.download_waid_sample", write_sample)
    catalog = load_demo_catalog(tmp_path)
    assert len(catalog) == 5
    assert catalog["tatu22"].values.shape == (1, 2)
    assert catalog["tatu22"].values[0, 0] == 1.5


def test_catalog_only_downloads_selected_well(monkeypatch, tmp_path):
    calls = []
    def write_sample(well_id, rows, destination):
        calls.append(well_id)
        destination.write_text('DEPTH;IMG_AMP[0]\n10;2\n',encoding='utf-8')
    monkeypatch.setattr('geonexo_frontend.download_waid_sample',write_sample)
    assert list(load_demo_catalog(tmp_path, 'botorosa47')) == ['botorosa47']
    assert calls == ['botorosa47']
