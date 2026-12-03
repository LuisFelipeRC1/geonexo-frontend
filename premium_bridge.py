"""Serialize real scientific snapshots for the Streamlit React component."""
from __future__ import annotations

import base64
from copy import copy

import numpy as np
from geonexo.reconstruction import inpaint, interpolate_hv

from copilot import local_evidence, provider_identity
from reporting import image_png


def _image(snapshot, matrix, *, limits=None, overlay=False):
    if matrix is None:
        return None
    item=copy(snapshot)
    item['premium_image']=np.asarray(matrix,float)
    if limits is not None:item['limits']=limits
    data=image_png(item,'premium_image',overlay,preserve_aspect=True)
    return 'data:image/png;base64,'+base64.b64encode(data).decode('ascii')


def _json(value):
    if isinstance(value,np.ndarray):return _json(value.tolist())
    if isinstance(value,dict):return {str(k):_json(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [_json(v) for v in value]
    if isinstance(value,(np.integer,)):return int(value)
    if isinstance(value,(float,np.floating)):
        return float(value) if np.isfinite(value) else None
    return value


def component_snapshot(snapshot, ctx, saved, notes=None, copilot=None, copilot_history=None, copilot_pending=False):
    """No fixtures or scientific calculations; images derive from the active Python analysis."""
    notes=notes or {}
    mode={'Imagem original':'complete','Lacuna simulada':'simulated_gap','Lacuna natural':'natural_gap'}[ctx['mode']]
    model=snapshot.get('model') or {}
    original=snapshot['original']
    images={'original':_image(snapshot,snapshot.get('reference') if mode=='simulated_gap' else original)}
    if saved:
        lab=saved.get('lab')
        missing=~np.isfinite(original)
        raw_image=_image(snapshot,snapshot.get('raw'))
        images.update(incomplete=_image(snapshot,original),
                      opencv=_image(snapshot,lab['baseline'] if lab else inpaint(original,missing)),
                      interpolation=_image(snapshot,lab.get('interpolation') if lab else interpolate_hv(original,missing)),
                      model=raw_image,
                      raw=raw_image,
                      reviewed=_image(snapshot,snapshot['reconstruction'],overlay=True))
        signal=snapshot.get('signal')
        if signal is not None:
            finite=np.asarray(signal)[~np.isfinite(original)]
            upper=max(float(np.nanmax(finite)) if finite.size else 0.3,0.3)
            images['uncertainty']=_image(snapshot,np.where(~np.isfinite(original),signal,np.nan),limits=(0.,upper))
        if np.any(snapshot['abstained_mask']):
            images['open']=_image(snapshot,np.where(snapshot['abstained_mask'],1.,np.nan),limits=(0.,1.))
    images['deviation']=_image(snapshot,snapshot.get('anomaly_score'),limits=(0.,1.))
    images={key:value for key,value in images.items() if value is not None}
    stats=snapshot['integrity']
    evidence=local_evidence(snapshot)
    measured=f"{stats['measured']:,}".replace(',','.')
    absent=f"{stats['missing']:,}".replace(',','.')
    insights=[f"{measured} medições; {absent} posições ausentes na entrada."]
    if stats['missing']==0:insights.append('Imagem completa: nenhuma reconstrução necessária neste intervalo.')
    elif snapshot['reconstruction_performed']:
        accepted=f"{stats['accepted']:,}".replace(',','.')
        open_count=f"{stats['open']:,}".replace(',','.')
        insights.append(f"{accepted} estimativas mantidas; {open_count} posições em aberto para revisão.")
    else:insights.append('Há lacunas; execute a reconstrução para obter estimativas e regiões em aberto.')
    if evidence['reference_available']:
        model_metric=(snapshot.get('experimental_metrics') or {}).get('model')
        if model_metric and model_metric.get('mae') is not None:
            insights.append(f"No experimento deste recorte, MAE do modelo: {model_metric['mae']:.3f} {snapshot['value_unit']}.")
    elif stats['missing']:
        insights.append('Sem referência verdadeira na lacuna natural: MAE e RMSE não se aplicam.')
    candidates=[]
    for candidate in snapshot['candidates']:
        item=copy(candidate)
        item['plot_position_pct']=100*(item['depth_from']+item['depth_to']-2*float(snapshot['depth'][0]))/(2*max(float(snapshot['depth'][-1]-snapshot['depth'][0]),1e-9))
        note=notes.get(item['region_id'],{})
        item['review_state']=note.get('status','Pendente')
        item['observation']=note.get('observation','')
        candidates.append(item)
    presets=model.get('recommended_thresholds') or {}
    policies=[{'id':key,'label':label} for key,label in
              [('maior_cobertura','Maior cobertura'),('equilibrio','Equilíbrio'),('mais_revisao','Mais revisão')]
              if key in presets]
    threshold=snapshot['parameters'].get('threshold')
    selected=next((key for key,value in presets.items() if threshold is not None and abs(value-threshold)<1e-8),None)
    risk=snapshot.get('risk_db')
    risk_summary=None
    if risk is not None:
        missing=~np.isfinite(original)
        valid=np.asarray(risk)[missing]
        if valid.size:risk_summary={'mean_db':float(np.nanmean(valid)),'max_db':float(np.nanmax(valid)),'finite_count':int(np.isfinite(valid).sum())}
    result={'analysis_id':snapshot['analysis_id'],'well_id':snapshot['well_id'],'well_name':snapshot['well_name'],
            'source_file':ctx['source'],'interval':{'from':float(snapshot['depth'][0]),'to':float(snapshot['depth'][-1]),'unit':''},
            'analysis_mode':mode,'preferred_screen':'productivity' if mode=='complete' else 'reconstruction',
            'image_geometry':{'plot_top':30,'plot_height':max(1,round(800*original.shape[0]/original.shape[1])),
                              'canvas_height':max(1,round(800*original.shape[0]/original.shape[1]))+80},
            'copilot_provider':provider_identity(snapshot),
            'model':model if model else {'version':'Sem reconstrução'},
            'integrity':stats,'reference_available':bool(evidence['reference_available']),
            'experimental_metrics':snapshot.get('experimental_metrics'),
            'candidates':candidates,'images':images,'review_policy':selected,'review_policies':policies,
            'deterministic_insights':insights,'copilot':copilot,
            'copilot_history':copilot_history or [],'copilot_pending':copilot_pending,
            'limitations':[snapshot['limitations']],
            'risk_summary':risk_summary,'recommended_thresholds':presets or None,
            'reconstruction_class':snapshot.get('reconstruction_class'),
            'high_risk_mask':snapshot.get('high_risk_mask'),
            'acquisition_suspect_mask':snapshot.get('acquisition_suspect_mask'),
            'risk_db':risk,'source':snapshot['source'],'source_revision':snapshot.get('source_revision'),'value_unit':snapshot['value_unit'],
            'depth_unit':snapshot['depth_unit'],'reconstruction_performed':snapshot['reconstruction_performed'],
            'row_start':snapshot['row_start'],'rows':len(snapshot['depth']),'engine_revision':snapshot['engine_revision']}
    return _json(result)
