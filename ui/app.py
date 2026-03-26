from __future__ import annotations

from pathlib import Path

import numpy as np
import streamlit as st

from core.importer import load_mesh
from core.orientation import pca_axes
from core.panels import Panel
from core.craft_writer import write_craft
from core.config import SlopForgeConfig


st.set_page_config(page_title="SlopForge", layout="wide")
st.title("SlopForge — BDArmory Hull Generator")

uploaded = st.file_uploader("Upload OBJ/STL", type=["obj", "stl"])

col1, col2 = st.columns(2)
with col1:
    target_parts = st.slider("Target parts", 10, 500, 150, 10)
    armor_type = st.selectbox("Armor type", ["Hull Steel", "Aluminium", "Composite"])
with col2:
    armor_thickness = st.number_input(
        "Armor thickness (mm)", value=25.0, min_value=1.0, max_value=500.0
    )
    out_name = st.text_input("Output name (.craft)", value="MyShip.craft")

run = st.button("Generate .craft")

if run:
    if uploaded is None:
        st.error("Please upload a mesh file.")
        st.stop()

    # Write uploaded file to temp path
    suffix = "." + uploaded.name.split(".")[-1].lower()
    tmp = Path(st.secrets.get("tmp_dir", ".")) / ("upload" + suffix)
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(uploaded.getvalue())

    try:
        imp = load_mesh(tmp)
        axes = pca_axes(imp.mesh.vertices)

        # Placeholder panels for smoke test
        n = min(target_parts, 50)
        centers = np.linspace(-5, 5, num=n)
        panels = []
        basis = np.column_stack([axes.length_axis, axes.beam_axis, axes.height_axis])
        for t in centers:
            center = axes.centroid + axes.length_axis * t
            panels.append(
                Panel(
                    kind="isosceles", center=center, basis=basis, dims=(2.0, 1.0, 0.0)
                )
            )

        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        out_path = output_dir / out_name

        # Create config from UI inputs
        config = SlopForgeConfig(
            armor_type=armor_type, armor_thickness_mm=armor_thickness
        )

        write_craft(
            panels,
            out_path,
            armor_thickness_mm=config.armor_thickness_mm,
            armor_type=config.armor_type,
        )
        st.success(f"Wrote craft: {out_path}")
        st.code(str(out_path), language="bash")
    except Exception as e:
        st.exception(e)
