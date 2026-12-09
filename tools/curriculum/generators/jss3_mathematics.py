"""Generators for every JSS3 Mathematics concept."""

from __future__ import annotations

from . import jss3_algebra, jss3_number, jss3_shape_data

GENERATORS = {
    **jss3_number.GENERATORS,
    **jss3_algebra.GENERATORS,
    **jss3_shape_data.GENERATORS,
}
