"""A manual split into several PDFs, stored as one `.manuel.zip` with a JSON manifest (Garage, Bibliothèque)."""

from pdfbundle.bundle import (
    MANIFEST,
    SUFFIX,
    Bundle,
    BundleError,
    Manifest,
    Part,
    is_bundle_name,
    pack,
    split_member_path,
    unpack,
)

__all__ = [
    "MANIFEST",
    "SUFFIX",
    "Bundle",
    "BundleError",
    "Manifest",
    "Part",
    "is_bundle_name",
    "pack",
    "split_member_path",
    "unpack",
]
