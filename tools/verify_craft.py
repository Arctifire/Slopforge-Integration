from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional, Tuple


NODE_KEYWORDS = {"PART", "MODULE", "EVENTS", "ACTIONS", "PARTDATA", "UPGRADESAPPLIED"}


@dataclass
class Node:
    name: str
    kv: Dict[str, List[str]] = field(default_factory=dict)
    children: List["Node"] = field(default_factory=list)

    def add_kv(self, key: str, value: str) -> None:
        self.kv.setdefault(key, []).append(value)

    def find_children(self, name: str) -> List["Node"]:
        return [c for c in self.children if c.name == name]


@dataclass
class ParseResult:
    root: Node
    balanced: bool
    open_count: int
    close_count: int


def parse_craft(path: Path) -> ParseResult:
    text = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    root = Node("ROOT")
    stack: List[Node] = [root]
    pending_name: Optional[str] = None
    open_count = close_count = 0

    for raw in text:
        line = raw.strip()
        if not line:
            continue

        if line in NODE_KEYWORDS:
            pending_name = line
            continue

        if line == "{":
            open_count += 1
            node = Node(pending_name or "UNKNOWN")
            stack[-1].children.append(node)
            stack.append(node)
            pending_name = None
            continue

        if line == "}":
            close_count += 1
            if len(stack) > 1:
                stack.pop()
            continue

        # key = value lines
        if "=" in line:
            # keep original spacing after '=' for value
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            stack[-1].add_kv(key, value)
            continue

        # sym without '='? (rare)
        # otherwise ignore

    return ParseResult(root=root, balanced=(open_count == close_count), open_count=open_count, close_count=close_count)


def normalize_part_id(part_value: str) -> str:
    # BD.PanelArmorIsoTri_4293024362 -> BD.PanelArmorIsoTri_*
    return re.sub(r"_[0-9]+$", "_*", part_value)


def compare_nodes(expected: Node, actual: Node, ignore_ids: bool, float_tol: float) -> List[str]:
    issues: List[str] = []

    # Compare top-level keys presence
    exp_keys = set(expected.kv.keys())
    act_keys = set(actual.kv.keys())
    for missing in sorted(exp_keys - act_keys):
        issues.append(f"Missing key in actual root: {missing}")
    for extra in sorted(act_keys - exp_keys):
        issues.append(f"Extra key in actual root: {extra}")

    # Compare PART counts
    exp_parts = expected.find_children("PART")
    act_parts = actual.find_children("PART")
    if len(exp_parts) != len(act_parts):
        issues.append(f"PART count differs (expected {len(exp_parts)}, actual {len(act_parts)})")

    # Compare each PART by index, and also map by part name if available
    count = min(len(exp_parts), len(act_parts))
    for i in range(count):
        e = exp_parts[i]
        a = act_parts[i]
        issues.extend(compare_part(e, a, ignore_ids, float_tol, index=i))

    return issues


def compare_part(e: Node, a: Node, ignore_ids: bool, float_tol: float, index: int) -> List[str]:
    issues: List[str] = []

    def val(node: Node, key: str) -> Optional[str]:
        vals = node.kv.get(key)
        return vals[0] if vals else None

    ep = val(e, "part")
    ap = val(a, "part")
    if ep and ap:
        if ignore_ids:
            if normalize_part_id(ep) != normalize_part_id(ap):
                issues.append(f"PART[{index}] type mismatch: {ep} vs {ap}")
        else:
            if ep != ap:
                issues.append(f"PART[{index}] part field differs: {ep} vs {ap}")
    elif ep != ap:
        issues.append(f"PART[{index}] part field missing/mismatch: {ep} vs {ap}")

    # Required keys seen in working files
    required_keys = [
        "pos", "attPos", "attPos0", "rot", "attRot", "attRot0",
        "mir", "symMethod", "autostrutMode", "rigidAttachment",
        "istg", "resPri", "dstg", "sidx", "sqor", "sepI", "attm",
        "sameVesselCollision", "modCost", "modMass", "modSize",
    ]
    for k in required_keys:
        if k not in a.kv:
            issues.append(f"PART[{index}] missing key: {k}")

    # srfN/attN/link/sym presence counts
    for k in ["srfN", "attN", "link", "sym"]:
        exp = len(e.kv.get(k, []))
        act = len(a.kv.get(k, []))
        if exp != act:
            issues.append(f"PART[{index}] count mismatch for {k}: expected {exp}, actual {act}")

    # Module names present
    e_mods = [m for m in e.children if m.name == "MODULE"]
    a_mods = [m for m in a.children if m.name == "MODULE"]
    def mod_names(nodes: List[Node]) -> List[str]:
        return [ (n.kv.get("name", ["UNKNOWN"])[0]) for n in nodes ]
    en = mod_names(e_mods)
    an = mod_names(a_mods)
    missing_mods = set(en) - set(an)
    extra_mods = set(an) - set(en)
    for m in sorted(missing_mods):
        issues.append(f"PART[{index}] missing MODULE: {m}")
    for m in sorted(extra_mods):
        issues.append(f"PART[{index}] extra MODULE: {m}")

    return issues


def main() -> None:
    p = argparse.ArgumentParser(description="Verify KSP .craft structure differences")
    p.add_argument("--expected", required=True, help="Path to reference .craft")
    p.add_argument("--actual", required=True, help="Path to generated .craft")
    p.add_argument("--ignore-ids", action="store_true", help="Ignore numeric suffixes in part IDs")
    p.add_argument("--float-tol", type=float, default=1e-6, help="Float tolerance (reserved)")
    args = p.parse_args()

    exp = parse_craft(Path(args.expected))
    act = parse_craft(Path(args.actual))

    if not exp.balanced:
        print(f"ERROR: expected file braces unbalanced ({exp.open_count} '{{' vs {exp.close_count} '}}')")
    if not act.balanced:
        print(f"ERROR: actual file braces unbalanced ({act.open_count} '{{' vs {act.close_count} '}}')")

    issues = compare_nodes(exp.root, act.root, args.ignore_ids, args.float_tol)
    if issues:
        print("DIFFS FOUND:")
        for line in issues:
            print(" -", line)
    else:
        print("No structural differences detected (within chosen options)")


if __name__ == "__main__":
    main()

