import json

import numpy as np

from analysis_record import create_snapshot, matrix_npz
from geonexo.data import WellImage
from premium_bridge import component_snapshot


def test_real_snapshot_fields_reach_premium_without_inventing_natural_gap_error():
    original=np.full((16,180),30.,dtype=float)
    original[6:8,:]=np.nan
    well=WellImage('antilope37','ANTILOPE-37',np.arange(16,dtype=float),original,
                   tuple(f'IMG_AMP[{i}]' for i in range(180)))
    missing=~np.isfinite(original)
    produced=np.where(missing,29.5,original)
    risk=np.where(missing,1.2,0.)
    raw={'reconstruction':produced.tolist(),'uncertainty_score':(risk/10).tolist(),
         'risk_db':risk.tolist(),'acquisition_suspect_mask':missing.tolist()}
    abstained=np.zeros_like(missing);abstained[6,:30]=True
    high=np.zeros_like(missing);high[7,:30]=True
    reviewed={'reconstruction':np.where(abstained,np.nan,produced).tolist(),
              'estimated_mask':(missing & ~abstained).tolist(),
              'abstained_mask':abstained.tolist(),'high_risk_mask':high.tolist()}
    presets={'maior_cobertura':.28252869844436646,'equilibrio':.2060099095106125,
             'mais_revisao':.10314790159463882}
    model={'version':'geonexo-unet-v2-cpu','model_id':'geonexo-unet-v2','sha':'local-test',
           'repo':'LuisFelipeRC/geonexo-models','weights_filename':'geonexo_unet_v2.pt',
           'recommended_thresholds':presets,'limitations':['Teste local.']}
    snapshot=create_snapshot(well,original,well.depth,0,'antilope37_AMP09.csv',raw,reviewed,model,
                             {'mode':'Lacuna natural','threshold':presets['equilibrio']},(28.,32.))
    ctx={'mode':'Lacuna natural','source':'AMP09','wid':'antilope37','depth':well.depth,'well':well}
    view=component_snapshot(snapshot,ctx,{'raw':raw,'lab':None})
    assert view['risk_db'][6][0]==1.2
    assert view['reconstruction_class'][6][0]==3
    assert view['reconstruction_class'][7][0]==2
    assert view['acquisition_suspect_mask'][6][0]
    assert view['recommended_thresholds']==presets
    assert view['preferred_screen']=='reconstruction'
    assert view['image_geometry']=={'plot_top':30,'plot_height':71,'canvas_height':151}
    assert not view['reference_available'] and view['experimental_metrics'] is None
    assert {'original','incomplete','opencv','interpolation','model','reviewed','uncertainty','open'} <= set(view['images'])
    assert all(value.startswith('data:image/png;base64,') for value in view['images'].values())
    assert b'risk_db' in matrix_npz(snapshot)
    json.dumps(view,allow_nan=False)
