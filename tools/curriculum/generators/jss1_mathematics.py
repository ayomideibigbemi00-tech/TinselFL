"""Generators for every JSS1 Mathematics concept."""

from __future__ import annotations

from . import jss1_algebra, jss1_arith, jss1_number, jss1_shape_data

GENERATORS = {
    **jss1_number.GENERATORS,
    **jss1_arith.GENERATORS,
    **jss1_algebra.GENERATORS,
    **jss1_shape_data.GENERATORS,
}
