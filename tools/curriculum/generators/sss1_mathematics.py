"""Generators for every SS1 General Mathematics concept."""

from __future__ import annotations

from . import sss1_algebra, sss1_geometry_trig, sss1_mensuration_stats, sss1_sets_logic

GENERATORS = {
    **sss1_algebra.GENERATORS,
    **sss1_sets_logic.GENERATORS,
    **sss1_geometry_trig.GENERATORS,
    **sss1_mensuration_stats.GENERATORS,
}
