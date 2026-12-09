"""Generators for every SS3 General Mathematics concept."""

from __future__ import annotations

from . import (
    sss3_functions_calculus,
    sss3_matrices_finance,
    sss3_sphere_coords,
    sss3_vectors,
)

GENERATORS = {
    **sss3_matrices_finance.GENERATORS,
    **sss3_functions_calculus.GENERATORS,
    **sss3_sphere_coords.GENERATORS,
    **sss3_vectors.GENERATORS,
}
