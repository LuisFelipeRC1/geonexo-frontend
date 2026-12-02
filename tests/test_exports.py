import csv
import io
import json
import numpy as np
from PIL import Image
from pypdf import PdfReader
from geonexo.data import WellImage
from analysis_record import create_snapshot,metadata_json,candidates_csv,matrix_csv,matrix_npz,store_snapshot
from reporting import report_pdf,image_png
from ui_common import category_label


def sample():
    original=np.tile(np.arange(20,dtype=float),(16,1));original[6:8,3:5]=np.nan
    depth=np.arange(16,dtype=float)+100
    well=WellImage('tatu22','TATU-22',depth,original,tuple(map(str,range(20))))
    raw=original.copy();raw[~np.isfinite(raw)]=2
    out=raw.copy();out[7,4]=np.nan
    review={'reconstruction':out,'abstained_mask':~np.isfinite(out),'estimated_mask':~np.isfinite(original)&np.isfinite(out)}
    return create_snapshot(well,original,depth,0,'tatu22_AMP00.csv',{'reconstruction':raw,'uncertainty_score':np.zeros_like(raw)},review,
        {'version':'v1','sha':'test-sha'},{'threshold':.08},(0.,19.))


def test_exports_roundtrip_preserve_states_values_and_identity():
    snap=sample();before=snap['original'].copy()
    rows=list(csv.DictReader(io.StringIO(matrix_csv(snap).decode()),delimiter=';'))
    assert len(rows)==320
    assert sum(r['state']=='measured' for r in rows)==316
    assert sum(r['state']=='estimated' for r in rows)==3
    assert sum(r['state']=='missing' for r in rows)==1
    data=np.load(io.BytesIO(matrix_npz(snap)))
    np.testing.assert_array_equal(data['original'],before)
    np.testing.assert_array_equal(data['reconstruction'],snap['reconstruction'])
    assert data['estimated_mask'].sum()==3 and data['abstained_mask'].sum()==1
    meta=json.loads(metadata_json(snap,{}))
    assert meta['analysis_id']==snap['analysis_id'] and meta['model']['sha']=='test-sha'
    assert meta['shape']==[16,20] and meta['integrity']['coverage_gap_percent']==75
    assert 'original' not in meta
    assert image_png(snap).startswith(b'\x89PNG')
    assert Image.open(io.BytesIO(image_png(snap))).size==(960,360)
    assert Image.open(io.BytesIO(image_png(snap,preserve_aspect=True))).size==(960,720)
    np.testing.assert_array_equal(snap['original'],before)


def test_pdf_identifies_analysis_and_contains_notes_and_limitations():
    snap=sample();rid=snap['candidates'][0]['region_id']
    notes={rid:{'status':'Revisado','observation':'Observação <especial> & óleo', 'decision':'Manter pendente para checagem'}}
    payload=report_pdf(snap,notes)
    reader=PdfReader(io.BytesIO(payload));text='\n'.join(p.extract_text() for p in reader.pages)
    assert len(reader.pages)>=3
    for phrase in ['Relatório de inspeção assistida',snap['analysis_id'],'TATU-22','test-sha','Observação <especial> & óleo','Não há superioridade geral']:
        assert phrase in text
    assert len(reader.pages[1].images)==2


def test_csv_formula_escape_and_missing_notes():
    snap=sample();rid=snap['candidates'][0]['region_id']
    rows=list(csv.DictReader(io.StringIO(candidates_csv(snap,{rid:{'observation':'=SUM(1,2)'}}).decode('utf-8-sig')),delimiter=';'))
    assert rows[0]['observacao'].startswith("'=")
    assert rows[0]['situacao']=='Pendente'


def test_session_capacity_never_silently_evicts_saved_observations():
    records={'a':{'analysis_id':'a'},'b':{'analysis_id':'b'}}
    notes={'a':{'region':{'observation':'Preservar trabalho'}}}
    assert store_snapshot(records,notes,{'analysis_id':'c'},limit=2)
    assert list(records)==['a','c'] and notes['a']['region']['observation']=='Preservar trabalho'
    notes['c']={'region':{'status':'Revisado'}}
    assert not store_snapshot(records,notes,{'analysis_id':'d'},limit=2)
    assert list(records)==['a','c']

def test_unprocessed_report_identifies_inspection_and_does_not_duplicate_image():
    original=np.ones((16,20));depth=np.arange(16,dtype=float)
    well=WellImage('tatu22','TATU-22',depth,original,tuple(map(str,range(20))))
    snap=create_snapshot(well,original,depth,0,'tatu22_AMP00.csv',limits=(0.,2.))
    assert json.loads(metadata_json(snap,{}))['reconstruction_performed'] is False
    assert 'Nenhuma inferência de modelo foi executada' in snap['limitations']
    assert 'Modelo experimental v1' not in snap['limitations']
    reader=PdfReader(io.BytesIO(report_pdf(snap,{})))
    text=' '.join(p.extract_text() for p in reader.pages)
    assert 'Inspeção sem reconstrução' in text
    assert 'Saída após política de revisão' not in text
    assert sum(len(p.images) for p in reader.pages)==1


def test_selected_copilot_opinion_belongs_to_report():
    snap=sample()
    reader=PdfReader(io.BytesIO(report_pdf(snap,{}, {'text':'Revisão humana recomendada para este intervalo.',
                                                      'origin':'Síntese local'})))
    body=' '.join(p.extract_text() for p in reader.pages)
    assert 'Parecer assistido revisado' in body
    assert 'Revisão humana recomendada para este intervalo.' in body


def test_experiment_export_keeps_true_reference_distinct_from_masked_input():
    snap=sample()
    snap['parameters']['mode']='Lacuna simulada'
    reference=np.nan_to_num(snap['original'],nan=8.)
    snap['reference']=reference
    rows=list(csv.DictReader(io.StringIO(matrix_csv(snap).decode()),delimiter=';'))
    input_key=next(key for key in rows[0] if key.startswith('input_'))
    reference_key=next(key for key in rows[0] if key.startswith('reference_'))
    hidden=next(row for row in rows if row[input_key]=='')
    assert hidden[reference_key]=='8.0'
    data=np.load(io.BytesIO(matrix_npz(snap)))
    np.testing.assert_array_equal(data['reference'],reference)
    assert 'reference' not in json.loads(metadata_json(snap,{}))
    text=' '.join(page.extract_text() for page in PdfReader(io.BytesIO(report_pdf(snap,{}))).pages)
    assert 'Original verdadeiro' in text
    assert 'Ocultadas artificialmente na entrada: 4' in text
    assert category_label(snap,'missing')=='Valor ocultado no experimento'


def test_imported_unknown_amp_unit_is_not_called_db():
    original=np.ones((8,180));depth=np.arange(8,dtype=float)
    well=WellImage('import-example','EXAMPLE',depth,original,tuple(map(str,range(180))),
                   source='Arquivo importado na sessão',value_unit='não informada')
    snap=create_snapshot(well,original,depth,0,'example.csv',limits=(0.,2.))
    assert 'AMP: unidade não informada' in snap['limitations']
    assert 'input_amp' in matrix_csv(snap).decode().splitlines()[0]
