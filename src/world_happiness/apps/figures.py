"""Common display and on-demand downloads for the atlas charts."""

from functools import partial
from importlib.util import find_spec

import plotly.graph_objects as go
import streamlit as st

from world_happiness.theme import Palette

FORMATS = {"png": "image/png", "svg": "image/svg+xml", "pdf": "application/pdf"}


def image(fig: go.Figure, pal: Palette, kind: str) -> bytes:
    copy = go.Figure(fig)
    copy.update_layout(paper_bgcolor=pal.page, plot_bgcolor=pal.page)
    copy.update_layout(
        title_subtitle_text="World Happiness Report 2026 · Figure 2.1 data",
        margin_t=max(85, fig.layout.margin.t or 0),
    )
    return copy.to_image(
        format=kind,
        width=1200,
        height=max(600, fig.layout.height or 0),
        scale=2 if kind == "png" else 1,
    )


def figure(fig: go.Figure, pal: Palette, key: str, caption: str = "") -> None:
    st.plotly_chart(
        fig,
        theme=None,
        key=key,
        config={
            "displaylogo": False,
            "displayModeBar": "hover",
            "toImageButtonOptions": {"filename": key, "width": 1200, "height": 650, "scale": 2},
        },
    )
    if caption:
        st.caption(caption)
    if find_spec("kaleido") is not None:
        with st.popover("Download figure"):
            for kind, mime in FORMATS.items():
                st.download_button(
                    kind.upper(),
                    partial(image, fig, pal, kind),
                    file_name=f"{key}.{kind}",
                    mime=mime,
                    key=f"{key}-{kind}",
                    on_click="ignore",
                )
