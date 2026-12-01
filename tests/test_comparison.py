import numpy as np

from geonexo_comparison import comparison_figure, retained_metrics, image_figure, paired_figure


def sample():
    reference = np.arange(12, dtype=float).reshape(3, 4)
    mask = np.zeros_like(reference, dtype=bool)
    mask[1, 1:3] = True
    masked = reference.copy()
    masked[mask] = np.nan
    model = reference.copy()
    model[mask] += 2
    rejected = np.zeros_like(mask)
    rejected[1, 2] = True
    reviewed = model.copy()
    reviewed[rejected] = np.nan
    return (
        {"reference": reference, "masked": masked, "model": model, "artificial_mask": mask},
        {"reconstruction": reviewed, "abstained_mask": rejected, "estimated_mask": mask & ~rejected},
    )


def test_comparison_links_all_axes_and_shares_value_scale():
    lab, reviewed = sample()
    fig = comparison_figure(lab, reviewed, [10, 11, 12], (0, 11), revision="test")
    base = [trace for trace in fig.data if trace.type == "heatmap" and trace.coloraxis == "coloraxis"]
    assert len(base) == 4
    for trace in base:
        assert list(trace.x) == [0, 1, 2, 3]
        assert list(trace.y) == [10, 11, 12]
    for n in (2, 3, 4):
        assert fig.layout[f"xaxis{n}"].matches == "x"
        assert fig.layout[f"yaxis{n}"].matches == "y"
        assert fig.layout[f"xaxis{n}"].range == fig.layout.xaxis.range
        assert fig.layout[f"yaxis{n}"].range == fig.layout.yaxis.range
    assert fig.layout.coloraxis.cmin == 0
    assert fig.layout.coloraxis.cmax == 11
    assert base[2].z[1][2] == 8
    assert np.isnan(base[3].z[1][2])


def test_overlay_is_optional_without_changing_reviewed_data():
    lab, reviewed = sample()
    on = comparison_figure(lab, reviewed, [10, 11, 12], (0, 11), True)
    off = comparison_figure(lab, reviewed, [10, 11, 12], (0, 11), False)
    assert len(on.data) == len(off.data) + 1
    assert np.isnan(reviewed["reconstruction"][1, 2])


def test_retained_metrics_and_zero_coverage():
    lab, reviewed = sample()
    total, accepted, scores = retained_metrics(lab, reviewed)
    assert (total, accepted) == (2, 1)
    assert scores["mae"] == 2
    assert scores["rmse"] == 2
    reviewed["estimated_mask"][:] = False
    assert retained_metrics(lab, reviewed) == (2, 0, None)


def test_guarded_original_and_explicit_reset_extents():
    lab, reviewed = sample()
    fig = comparison_figure(lab, reviewed, [10,11,12], (1,9), reveal_original=False)
    assert np.isnan(fig.data[0].z).all()
    assert np.asarray(lab['reference'])[0,0] == 0
    assert fig.layout.xaxis.range == (-.5,3.5)
    assert fig.layout.yaxis.range == (12.5,9.5)
    full = image_figure(lab['reference'],[10,11,12],'Original', (0,11), revision='reset-2')
    assert full.layout.uirevision == 'reset-2'
    assert full.layout.xaxis.range == (-.5,3.5)
    assert full.layout.yaxis.range == (12.5,9.5)


def test_alert_focus_has_context_and_does_not_change_values():
    values = np.arange(64*180).reshape(64,180)
    focus = {'azimuth_from':80,'azimuth_to':80,'depth_from':20,'depth_to':21}
    fig = image_figure(values,np.arange(64),'Alerta',focus=focus)
    np.testing.assert_array_equal(fig.data[0].z,values)
    assert fig.layout.xaxis.range == (67.5,92.5)
    assert fig.layout.yaxis.range == (26.5,14.5)
    assert len(fig.layout.shapes) == 1


def test_titles_have_clearance_and_grids_do_not_cross_missing_cells():
    lab, reviewed = sample()
    fig = comparison_figure(lab,reviewed,[10,11,12],(0,11))
    assert fig.layout.margin.t >= 80
    assert all(a.yshift >= 20 for a in fig.layout.annotations)
    for n in range(1,5):
        for axis in ['xaxis','yaxis']:
            a=fig.layout[axis+(str(n) if n>1 else '')]
            assert a.showgrid is False and a.zeroline is False


def test_alert_numbers_match_queue_order():
    alerts=[{'azimuth_from':2,'azimuth_to':2,'depth_from':11,'depth_to':11},
            {'azimuth_from':1,'azimuth_to':1,'depth_from':12,'depth_to':12}]
    fig=image_figure(np.ones((3,4)),[10,11,12],'Alertas',alerts=alerts)
    markers=fig.data[-1]
    assert list(markers.text)==['1','2']
    assert list(markers.x)==[2,1] and list(markers.y)==[11,12]
    assert fig.layout.xaxis.showgrid is False


def test_operational_pair_links_axes_and_preserves_missing_reviewed_values():
    lab, reviewed = sample()
    fig=paired_figure(lab['reference'],reviewed['reconstruction'],[10,11,12],(0,11),abstained=reviewed['abstained_mask'])
    assert fig.layout.xaxis2.matches=='x' and fig.layout.yaxis2.matches=='y'
    traces=[t for t in fig.data if t.type=='heatmap' and t.coloraxis=='coloraxis']
    assert len(traces)==2 and np.isnan(traces[1].z[1,2])
    assert fig.layout.coloraxis.cmin==0 and fig.layout.coloraxis.cmax==11

def test_method_comparison_preserves_baseline_and_cnn_on_shared_reference():
    from geonexo_comparison import method_comparison_figure
    lab,reviewed=sample()
    lab['baseline']=np.asarray(lab['reference'])+1
    fig=method_comparison_figure(lab,[10,11,12],(0,11))
    panels=[t for t in fig.data if t.type=='heatmap' and t.coloraxis=='coloraxis']
    np.testing.assert_array_equal(panels[2].z,lab['baseline'])
    np.testing.assert_array_equal(panels[3].z,lab['model'])
    assert fig.layout.annotations[2].text.startswith('03 · OpenCV')
    assert fig.layout.xaxis4.matches=='x'
