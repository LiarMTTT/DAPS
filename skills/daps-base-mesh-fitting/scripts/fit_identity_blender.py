"""Fit an existing, separate head. Keep the body and socket protected."""
from fit_lattice import apply_lattice


def place(head, label, dimensions, spacing, center, delta, strength=1., collection=None,
          *, fit_target, protected_object, protected_vertices, source):
    """Fit only a copied head. Measure face locks and every other scene object.

    `source` is the untouched original .blend. The caller must save a distinct
    candidate and call fit_scope.reopen_blender in a new background process.
    """
    return apply_lattice('base-identity', head, label, dimensions, spacing, center, delta,
                         strength, collection, fit_target=fit_target, protected_object=protected_object,
                         protected_vertices=protected_vertices, source=source)
