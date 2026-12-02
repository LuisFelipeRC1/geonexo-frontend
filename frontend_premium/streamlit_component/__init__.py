from pathlib import Path

import streamlit.components.v1 as components

_COMPONENT = components.declare_component(
    "geonexo_premium_frontend",
    path=str(Path(__file__).resolve().parents[1] / "dist" / "component"),
)


def geonexo_premium(
    snapshot,
    well_options=None,
    files_by_well=None,
    intervals_by_file=None,
    processing=False,
    error=None,
    key=None,
):
    return _COMPONENT(
        snapshot=snapshot,
        well_options=well_options or [],
        files_by_well=files_by_well or {},
        intervals_by_file=intervals_by_file or {},
        processing=processing,
        error=error,
        key=key,
        default=None,
    )
