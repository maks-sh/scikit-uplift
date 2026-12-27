from ._samples_generator import make_uplift_classification
from ._benchmarks import fetch_criteo_uvet, fetch_gym, fetch_lazada, fetch_michigan, fetch_orange
from .datasets import (
    get_data_dir,
    clear_data_dir,
    fetch_x5, fetch_lenta,
    fetch_criteo, fetch_hillstrom,
    fetch_megafon
)

__all__ = [
    'make_uplift_classification',
    'get_data_dir',
    'clear_data_dir',
    'fetch_x5', 'fetch_lenta',
    'fetch_criteo', 'fetch_hillstrom',
    'fetch_megafon', 'fetch_lazada', 'fetch_orange', 'fetch_gym', 'fetch_criteo_uvet',
    'fetch_michigan'
]
