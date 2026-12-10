"""CS2 offsets. Update after every game patch — they move constantly."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Offsets:
    base: int = 0
    dw_entity_list: int = 0x1A2B3C4
    dw_local_player: int = 0x1D0E5A8
    dw_view_matrix: int = 0x1A2C0F0
    dw_entity_list_entry_size: int = 0x78
    m_i_health: int = 0x344
    m_i_team: int = 0x3C8
    m_life_state: int = 0x338
    m_vec_origin: int = 0x1324
    m_vec_view_offset: int = 0x1338
    m_i_shots_fired: int = 0x1C8C
    m_aim_punch: int = 0x13F4
    m_bone_matrix: int = 0x1E0
    bone_head: int = 6
    bone_chest: int = 4
    extra: dict = field(default_factory=dict)

    def addr(self, offset: int) -> int:
        return self.base + offset


def load(base: int, path: str | Path = "offsets.json") -> Offsets:
    """Load offsets from JSON if present, otherwise use the built-in defaults."""
    off = Offsets(base=base)
    p = Path(path)
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        for key, value in data.items():
            if hasattr(off, key) and isinstance(value, int):
                setattr(off, key, value)
            elif isinstance(value, int):
                off.extra[key] = value
    return off
