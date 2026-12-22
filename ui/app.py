from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent.parent))
from core import MAX_VERTS_PER_PART, convert_mesh_to_craft  # noqa: E402

st.set_page_config(page_title="SlopForge", layout="wide")
st.title("SlopForge — BD Mesh Armor Generator")
st.caption(
    "Each mesh in the file becomes one BD Mesh Armor part, "
    f"or several if it has over {MAX_VERTS_PER_PART} vertices."
)

uploaded = st.file_uploader("Upload OBJ/STL", type=["obj", "stl"])
scale = st.number_input("Scale", value=1.0, min_value=0.001)
thickness = st.number_input(
    "Armor thickness (mm)", value=25.0, min_value=1.0, max_value=500.0
)
out_name = st.text_input("Output name (.craft)", value="MyShip.craft")

if st.button("Generate .craft"):
    if uploaded is None:
        st.error("Please upload a mesh file.")
        st.stop()
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / Path(uploaded.name).name
        source.write_bytes(uploaded.getvalue())
        out_path = Path("output") / Path(out_name).name
        try:
            result = convert_mesh_to_craft(
                str(source),
                str(out_path),
                scale_factor=scale,
                armor_thickness_mm=thickness,
            )
        except Exception as e:
            st.exception(e)
            st.stop()
    for warning in result.warnings:
        st.warning(warning)
    st.success(f"Wrote {len(result.panels)} part(s) to {out_path}")
    st.download_button("Download craft", out_path.read_bytes(), file_name=out_path.name)
