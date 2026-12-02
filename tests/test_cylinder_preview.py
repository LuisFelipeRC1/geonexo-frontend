import numpy as np
import pytest

from cylinder_preview import LAYERS, build_cylinder_figure


def _snapshot():
    original = np.array([[10., 11., 12., 13.],
                         [14., np.nan, 16., 17.],
                         [18., 19., np.nan, 21.],
                         [22., 23., 24., 25.]])
    reviewed = original.copy()
    reviewed[1, 1] = 15.5
    estimated = np.zeros_like(original, dtype=bool)
    estimated[1, 1] = True
    abstained = np.zeros_like(original, dtype=bool)
    abstained[2, 2] = True
    risk = np.zeros_like(original)
    risk[1, 1] = 0.5
    risk[2, 2] = 1.2
    return {
        'analysis_id': 'real-snapshot-shape', 'original': original,
        'reconstruction': reviewed, 'estimated_mask': estimated,
        'abstained_mask': abstained, 'risk_db': risk,
        'depth': np.array([100., 101., 102., 103.]),
        'limits': (10., 25.), 'value_unit': 'dB',
        'reconstruction_performed': True,
        'candidates': [{'region_id': 'R01', 'label': 'Região sinalizada',
                        'depth_from': 101., 'depth_to': 101.,
                        'azimuth_from': 1, 'azimuth_to': 1}],
    }


def test_cylinder_uses_measured_values_accepted_estimates_and_open_holes():
    figure = build_cylinder_figure(_snapshot(), LAYERS[0], show_alerts=False)
    surface = figure.data[0]
    assert surface.surfacecolor[0, 0] == 10.
    assert surface.surfacecolor[1, 1] == 15.5
    assert np.isnan(surface.surfacecolor[2, 2])
    assert np.isnan(surface.z[2, 2])
    np.testing.assert_array_equal(surface.surfacecolor[:, 4], surface.surfacecolor[:, 0])
    np.testing.assert_allclose(np.hypot(surface.x, surface.y), 1.)
    np.testing.assert_array_equal(surface.z[:, 0], np.arange(4))
    assert figure.layout.scene.zaxis.title.text == 'Linha do recorte (índice)'


def test_cylinder_layers_reuse_exact_masks_risk_and_existing_alerts():
    snapshot = _snapshot()
    coverage = build_cylinder_figure(snapshot, LAYERS[1])
    assert len(coverage.data) == 4  # acoustic, accepted, open, existing alert
    assert np.isfinite(coverage.data[1].z[1, 1])
    assert np.isnan(coverage.data[1].z[2, 2])
    assert np.isfinite(coverage.data[2].z[2, 2])
    assert coverage.data[3].text == ('1',)
    risk = build_cylinder_figure(snapshot, LAYERS[2], show_alerts=False)
    assert risk.data[1].surfacecolor[1, 1] == 0.5
    assert risk.data[1].surfacecolor[2, 2] == 1.2
    assert risk.data[1].cmax == 1.2


def test_cylinder_rejects_missing_reconstruction_or_mismatched_masks():
    snapshot = _snapshot()
    snapshot['reconstruction_performed'] = False
    with pytest.raises(ValueError, match='reconstrução'):
        build_cylinder_figure(snapshot, LAYERS[0])
    snapshot['reconstruction_performed'] = True
    snapshot['risk_db'] = np.zeros((2, 2))
    with pytest.raises(ValueError, match='mesmas dimensões'):
        build_cylinder_figure(snapshot, LAYERS[2])
