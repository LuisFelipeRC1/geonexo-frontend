"""Free in-process PDF and image export from the selected immutable analysis snapshot."""
from __future__ import annotations
import io
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from plotly.colors import sample_colorscale
from ui_common import category_label


def image_png(snapshot,key='reconstruction',overlay=False,*,preserve_aspect=False):
    matrix=np.asarray(snapshot[key],float);finite=np.isfinite(matrix)
    low,high=snapshot['limits']
    colors=sample_colorscale(snapshot.get('colorscale','Viridis'),np.linspace(0,1,256))
    palette=np.array([[int(float(c)) for c in color[4:-1].split(',')] for color in colors],dtype=np.uint8)
    normalized=np.clip((np.nan_to_num(matrix,nan=low)-low)/max(high-low,1e-9),0,1)
    pixels=palette[(normalized*255).astype(int)];pixels[~finite]=[37,59,55]
    if overlay and snapshot.get('high_risk_mask') is not None:
        pixels[np.asarray(snapshot['high_risk_mask'],bool)]=[215,103,62]
    if overlay:pixels[snapshot['abstained_mask']]=[229,173,80]
    plot_height=max(1,round(800*matrix.shape[0]/matrix.shape[1])) if preserve_aspect else 280
    canvas_height=plot_height+80 if preserve_aspect else 360
    plot=Image.fromarray(pixels).resize((800,plot_height),Image.Resampling.NEAREST)
    canvas=Image.new('RGB',(960,canvas_height),'white');canvas.paste(plot,(80,30));draw=ImageDraw.Draw(canvas)
    font=ImageFont.load_default(size=16)
    plot_bottom=30+plot_height
    draw.text((10,30),f"{snapshot['depth'][0]:.3f}",fill='#18352E',font=font)
    draw.text((10,plot_bottom-25),f"{snapshot['depth'][-1]:.3f}",fill='#18352E',font=font)
    draw.text((80,plot_bottom+8),'0',fill='#18352E',font=font)
    draw.text((840,plot_bottom+8),str(matrix.shape[1]-1),fill='#18352E',font=font)
    draw.text((300,canvas_height-22),'Parede do poço - índice de amostra',fill='#18352E',font=font)
    for i in range(256):
        yy=30+int(i*plot_height/256)
        draw.rectangle((905,yy,920,yy+2),fill=tuple(palette[255-i]))
    draw.text((895,8),f'{high:.2f}',fill='#18352E',font=font)
    draw.text((895,canvas_height-46),f'{low:.2f}',fill='#18352E',font=font)
    draw.text((895,canvas_height-23),snapshot.get('value_unit','dB'),fill='#18352E',font=font)
    buffer=io.BytesIO();canvas.save(buffer,format='PNG');return buffer.getvalue()


def report_pdf(snapshot,notes,copilot=None):
    import reportlab
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image as PDFImage,PageBreak
    fontpath=Path(reportlab.__file__).parent/'fonts'/'Vera.ttf'
    if 'GeoNexo' not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont('GeoNexo',str(fontpath)))
    styles=getSampleStyleSheet()
    for name in ['Normal','Title','Heading1','Heading2']:
        styles[name].fontName='GeoNexo';styles[name].textColor=colors.HexColor('#18352E')
    styles['Normal'].fontSize=9;styles['Normal'].leading=13
    styles['Title'].fontSize=21;styles['Title'].leading=26;styles['Title'].alignment=TA_LEFT
    styles.add(ParagraphStyle(name='SmallGeo',parent=styles['Normal'],fontSize=7,leading=10))
    def p(text,style='Normal'):return Paragraph(escape(str(text)).replace('\n','<br/>'),styles[style])
    buffer=io.BytesIO();doc=SimpleDocTemplate(buffer,pagesize=(210*mm,297*mm),rightMargin=18*mm,leftMargin=18*mm,topMargin=20*mm,bottomMargin=20*mm,
        title='GeoNexo - Relatório de inspeção assistida',author='GeoNexo')
    story=[p('GEONEXO','Heading2'),p('Relatório de inspeção assistida','Title'),p(f"{snapshot['well_name']} | {snapshot['source_file']}",'Heading2')]
    model=snapshot['model'] or {'version':'Não executado','sha':'Não aplicável'}
    for label,value in [('Análise',snapshot['analysis_id']),('Data (UTC)',snapshot['created_utc']),('Intervalo DEPTH',f"{snapshot['depth'][0]:.5f} - {snapshot['depth'][-1]:.5f}"),
        ('Recorte',f"{snapshot['original'].shape[0]} linhas × {snapshot['original'].shape[1]} amostras; primeira linha local {snapshot['row_start']}"),
        ('Fonte',snapshot['source']),('Revisão WAID',snapshot['source_revision'] or 'Não aplicável ao arquivo importado'),
        ('Processamento','Reconstrução executada' if snapshot['reconstruction_performed'] else 'Inspeção sem reconstrução; medições preservadas'),
        ('Modelo',model.get('version')),('Revisão do modelo',model.get('sha')),
        ('Revisão do motor',snapshot['engine_revision']),('Runtime',str(snapshot['runtime_versions'])),
        ('Parâmetros',str(snapshot['parameters'])),('Escala visual',f"{snapshot['colorscale']}; {float(snapshot['limits'][0]):.4f} a {float(snapshot['limits'][1]):.4f} {snapshot.get('value_unit','dB')}; extremos podem saturar em contraste por percentil")]:
        story.extend([p(f'{label}: {value}'),Spacer(1,2*mm)])
    stats=snapshot['integrity']
    story.append(p('Integridade do intervalo','Heading2'))
    missing_label='Ocultadas artificialmente na entrada' if snapshot.get('reference') is not None else 'Ausentes na fonte'
    for key,label in [('total','Total'),('measured','Medidas na entrada'),('missing',missing_label),('produced','Estimativas produzidas'),('accepted','Estimativas mantidas'),('open','Mantidas em aberto')]:
        story.append(p(f'{label}: {stats[key]}'))
    coverage=stats['coverage_gap_percent']
    story.append(p(f"Ausência: {stats['missing_image_percent']:.2f}% da imagem. Cobertura da lacuna: "+(f'{coverage:.2f}%' if coverage is not None else 'Não aplicável - sem lacuna.')))
    story.append(p('Cobertura não é precisão. Sem referência verdadeira nas lacunas naturais, não se calcula MAE/RMSE.'))
    experimental=snapshot.get('experimental_metrics')
    if experimental:
        story.append(p('Validação experimental · referência artificial','Heading2'))
        model_name='U-Net v2' if model.get('model_id')=='geonexo-unet-v2' else 'CNN v1'
        for key,name in [('baseline','OpenCV'),('interpolation','Interpolação bidirecional'),('model',model_name)]:
            scores=experimental.get(key)
            if scores:
                story.append(p(f"{name}: MAE {scores['mae']:.4f}; RMSE {scores['rmse']:.4f} {snapshot.get('value_unit','dB')}; pixels {scores.get('pixels','não informado')}"))
    story.extend([PageBreak(),p('Imagens do intervalo','Heading1')])
    panels=[]
    if snapshot.get('reference') is not None:panels.append(('reference','Original verdadeiro · referência do experimento',False))
    panels.append(('original','Entrada incompleta · valores ocultados artificialmente' if snapshot.get('reference') is not None else 'Original - medições preservadas',False))
    if snapshot['reconstruction_performed']:panels.append(('reconstruction','Saída após política de revisão',True))
    for key,title,overlay in panels:
        story.extend([p(title,'Heading2'),PDFImage(io.BytesIO(image_png(snapshot,key,overlay)),width=174*mm,height=65.25*mm)])
    story.append(p('Cores: AMP em '+snapshot.get('value_unit','dB')+', escala compartilhada. Fundo escuro: sem valor. Laranja: estimativa de risco alto mantida (v2). Âmbar: estimativa retirada para revisão. Profundidade na unidade da fonte; horizontal em índices, não graus.'))
    story.append(p('Limitações metodológicas','Heading2'));story.append(p(snapshot['limitations']))
    if copilot and copilot.get('text'):
        story.extend([p('Parecer assistido revisado','Heading2'),p('Origem: '+copilot.get('origin','Não informada')),
                      p(copilot['text']),p('Texto selecionado pelo especialista; não constitui diagnóstico geológico.')])
    story.extend([PageBreak(),p('Regiões e decisões de revisão','Heading1'),p('Persistência limitada à sessão. Uma decisão manual não altera medições nem converte estimativas em dados verdadeiros.')])
    if not snapshot['candidates']:story.append(p('Nenhuma região candidata foi identificada pelo critério atual.'))
    for item in snapshot['candidates']:
        note=notes.get(item['region_id'],{})
        story.extend([p(f"{item['label']} - {category_label(snapshot,item['category'])}",'Heading2'),p(f"DEPTH {item['depth_from']:.5f} - {item['depth_to']:.5f}; amostras {item['azimuth_from']} - {item['azimuth_to']}; score {format(item['score'],'.4f') if item['score'] is not None else 'Não aplicável'}"),
            p(item['message']),p('Situação: '+note.get('status','Pendente')),p('Observação: '+note.get('observation','Sem observação.')),
            p('Decisão manual: '+note.get('decision','Não registrada.')),Spacer(1,3*mm)])
    def footer(canvas,doc):
        canvas.setFont('GeoNexo',7);canvas.setFillColor(colors.HexColor('#667A73'))
        canvas.drawString(18*mm,12*mm,'GeoNexo | '+snapshot['analysis_id']);canvas.drawRightString(192*mm,12*mm,f'Página {doc.page}')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()
