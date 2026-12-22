"""SlopForge settings: defaults, then slopforge_config.json, then CLI arguments."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SlopForgeConfig:
    min_triangle_area: float = 0.0
    scale_factor: float = 1.0
    armor_thickness_mm: float = 25.0
    root_offset: tuple[float, float, float] = (0.0, 15.0, 0.0)

    @classmethod
    def from_file(cls, path: str | Path) -> SlopForgeConfig:
        """Load settings from JSON. A missing file means defaults."""
        config = cls()
        p = Path(path)
        if not p.exists():
            return config
        data = json.loads(p.read_text(encoding="utf-8"))
        for key in ("min_triangle_area", "scale_factor", "armor_thickness_mm"):
            if key in data:
                setattr(config, key, float(data[key]))
        if "root_offset" in data:
            x, y, z = data["root_offset"]
            config.root_offset = (float(x), float(y), float(z))
        return config

    def merge_from_args(self, args: argparse.Namespace) -> None:
        """Arguments given on the command line win over the file."""
        if args.size is not None:
            self.min_triangle_area = args.size
        if args.scale is not None:
            self.scale_factor = args.scale
        if args.armor_thickness is not None:
            self.armor_thickness_mm = args.armor_thickness
