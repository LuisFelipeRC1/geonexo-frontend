import numpy as np

from geonexo_comparison import comparison_figure, retained_metrics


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
