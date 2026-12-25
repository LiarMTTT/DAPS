"""Fit an existing body while keeping the entire head and socket protected."""
from fit_lattice import apply_lattice


def place_body(body, label, dimensions, spacing, center, delta, strength=1., collection=None,
               *, fit_target, protected_object, protected_vertices, source):
    return apply_lattice('base-stature', body, label, dimensions, spacing, center, delta,
                         strength, collection, fit_target=fit_target, protected_object=protected_object,
                         protected_vertices=protected_vertices, source=source)
