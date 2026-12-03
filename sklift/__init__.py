try:
    from importlib import metadata as _metadata
except ImportError:  # Python < 3.8
    import importlib_metadata as _metadata

try:
    __version__ = _metadata.version("scikit-uplift")
except _metadata.PackageNotFoundError:  # Running from an uninstalled source checkout
    __version__ = "0+unknown"
