"""Session snapshots and exports. No scientific processing is reproduced here."""
from __future__ import annotations
import csv
import hashlib
import io
import json
import platform
from importlib.metadata import version
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
from geonexo.inspection import integrity_counts, inspection_candidates
from geonexo.data import WAID_REVISION
from ui_common import LIMITATIONS


def store_snapshot(records, notes, snapshot, limit=6):
    """Bound memory without silently evicting work that has saved annotations."""
    aid=snapshot['analysis_id']
    if aid in records:
        snapshot['created_utc']=records[aid]['created_utc']
    elif len(records)>=limit:
        disposable=next((key for key in records if not notes.get(key)),None)
        if disposable is None:return False
        records.pop(disposable)
        notes.pop(disposable,None)
    records[aid]=snapshot
    return True


def create_snapshot(well,original,depth,start,source_file,raw=None,reviewed=None,model=None,parameters=None,limits=None,colorscale='Viridis'):
    original=np.asarray(original,float).copy();depth=np.asarray(depth,float).copy()
    output=np.asarray(reviewed['reconstruction'],float).copy() if reviewed else original.copy()
    produced=np.asarray(raw['reconstruction'],float).copy() if raw else None
    candidates,scores=inspection_candidates(original,depth,output,raw is not None)
    params=parameters or {}
    engine_requirement=next(line for line in Path(__file__).with_name('requirements.txt').read_text().splitlines() if line.startswith('geonexo-engine'))
    engine_revision=engine_requirement.rsplit('@',1)[-1]
    runtime_versions={'python':platform.python_version(),'numpy':version('numpy'),'torch':version('torch'),'engine':version('geonexo-engine')}
    source_revision=WAID_REVISION if well.source.startswith('Petrobras') else None
    payload={'well_id':well.well_id,'file':source_file,'source_revision':source_revision,
             'model':model,'parameters':params,'start':start,'rows':len(depth),
             'engine_revision':engine_revision,'runtime_versions':runtime_versions,
             'depth_hash':hashlib.sha256(depth.tobytes()).hexdigest(),
             'original_hash':hashlib.sha256(original.tobytes()).hexdigest()}
    identity=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()[:16]
    return {'analysis_id':identity,'created_utc':datetime.now(timezone.utc).isoformat(),
        'well_id':well.well_id,'well_name':well.well_name,'source':well.source,'source_file':source_file,
        'source_revision':source_revision,'value_unit':well.value_unit,'depth_unit':well.depth_unit,
        'row_start':start,'depth':depth,'original':original,'raw':produced,
        'reconstruction':output,'abstained_mask':np.asarray(reviewed['abstained_mask'],bool) if reviewed else np.zeros_like(original,bool),
        'estimated_mask':np.asarray(reviewed['estimated_mask'],bool) if reviewed else np.zeros_like(original,bool),
        'signal':np.asarray(raw['uncertainty_score'],float) if raw else None,'anomaly_score':scores,
        'integrity':integrity_counts(original,produced,output if raw else None),
        'candidates':candidates,'model':model,'parameters':params,'limits':limits,'colorscale':colorscale,
        'reconstruction_performed':raw is not None,
        'engine_revision':engine_revision,'runtime_versions':runtime_versions,
        'limitations':LIMITATIONS if well.value_unit=='dB' else LIMITATIONS.replace('AMP: atenuação acústica em dB;','AMP: unidade não informada pelo arquivo importado;'),
        'scope':'Intervalo carregado; não representa o poço completo.'}


def _safe(value):
    if isinstance(value,np.ndarray):return _safe(value.tolist())
    if isinstance(value,dict):return {k:_safe(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [_safe(v) for v in value]
    if isinstance(value,(float,np.floating)):return float(value) if np.isfinite(value) else None
    if isinstance(value,np.integer):return int(value)
    return value


def metadata_json(snapshot,notes):
    excluded={'original','reference','raw','reconstruction','depth','signal','anomaly_score','abstained_mask','estimated_mask'}
    data={k:v for k,v in snapshot.items() if k not in excluded}
    data.update({'depth_from':float(snapshot['depth'][0]),'depth_to':float(snapshot['depth'][-1]),
        'shape':list(snapshot['original'].shape),'notes':notes,'persistence':'Somente sessão; exporte para preservar.',
        'matrix_states':{'measured':'valor medido preservado','estimated':'estimativa mantida','missing':'sem valor na fonte/saída'}})
    return json.dumps(_safe(data),ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')


def candidates_csv(snapshot,notes):
    stream=io.StringIO(newline='');writer=csv.writer(stream,delimiter=';')
    writer.writerow(['analysis_id','region_id','identificador','poco','categoria','depth_from','depth_to','amostra_inicial','amostra_final','score','motivo','situacao','observacao','decisao'])
    for item in snapshot['candidates']:
        note=notes.get(item['region_id'],{})
        row=[snapshot['analysis_id'],item['region_id'],item['label'],snapshot['well_id'],item['category'],item['depth_from'],item['depth_to'],item['azimuth_from'],item['azimuth_to'],item['score'],item['message'],note.get('status','Pendente'),note.get('observation',''),note.get('decision','')]
        # Spreadsheet formula injection protection for exported user text.
        writer.writerow(["'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v for v in row])
    return ('\ufeff'+stream.getvalue()).encode('utf-8')


def matrix_csv(snapshot):
    out=io.StringIO(newline='');writer=csv.writer(out,delimiter=';')
    unit='db' if snapshot.get('value_unit')=='dB' else 'amp'
    writer.writerow(['depth','azimuth_index',f'input_{unit}',f'raw_{unit}',f'reviewed_{unit}','state',f'reference_{unit}'])
    original=snapshot['original'];output=snapshot['reconstruction'];raw=snapshot['raw']
    reference=snapshot.get('reference')
    for y,x in np.ndindex(original.shape):
        state='measured' if np.isfinite(original[y,x]) else ('estimated' if np.isfinite(output[y,x]) else 'missing')
        values=[original[y,x],raw[y,x] if raw is not None else np.nan,output[y,x]]
        truth=reference[y,x] if reference is not None else np.nan
        writer.writerow([snapshot['depth'][y],x,*[float(v) if np.isfinite(v) else '' for v in values],state,float(truth) if np.isfinite(truth) else ''])
    return out.getvalue().encode('utf-8')


def matrix_npz(snapshot):
    buffer=io.BytesIO()
    np.savez_compressed(buffer,original=snapshot['original'],reference=snapshot.get('reference',np.full_like(snapshot['original'],np.nan)),reconstruction=snapshot['reconstruction'],
        raw=snapshot['raw'] if snapshot['raw'] is not None else np.full_like(snapshot['original'],np.nan),
        depth=snapshot['depth'],measured_mask=np.isfinite(snapshot['original']),estimated_mask=snapshot['estimated_mask'],
        abstained_mask=snapshot['abstained_mask'])
    return buffer.getvalue()
