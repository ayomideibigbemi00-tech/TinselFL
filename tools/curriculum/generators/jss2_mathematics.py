"""Generators for every JSS2 Mathematics concept."""

from __future__ import annotations

from . import jss2_algebra, jss2_number, jss2_shape_data

GENERATORS = {
    **jss2_number.GENERATORS,
    **jss2_algebra.GENERATORS,
    **jss2_shape_data.GENERATORS,
}
