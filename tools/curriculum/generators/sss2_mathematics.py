"""Generators for every SS2 General Mathematics concept."""

from __future__ import annotations

from . import (
    sss2_geometry_trig,
    sss2_logic_fractions,
    sss2_number_algebra,
    sss2_stats_probability,
)

GENERATORS = {
    **sss2_number_algebra.GENERATORS,
    **sss2_logic_fractions.GENERATORS,
    **sss2_geometry_trig.GENERATORS,
    **sss2_stats_probability.GENERATORS,
}
