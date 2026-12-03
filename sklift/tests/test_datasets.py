import gzip
import hashlib
from functools import partial
from pathlib import Path

import pytest
import sklearn

from ..datasets import datasets as dataset_loaders
from ..datasets import (
    fetch_lenta, fetch_x5,
    fetch_criteo, fetch_hillstrom,
    fetch_megafon
)


fetch_criteo10 = partial(fetch_criteo, percent10=True)


@pytest.fixture(scope="module")
def data_home(tmp_path_factory):
    return tmp_path_factory.mktemp("datasets")


@pytest.fixture
def lenta_dataset() -> dict:
    data = {'keys': ['data', 'target', 'treatment', 'DESCR', 'feature_names', 'target_name', 'treatment_name'],
            'data.shape': (687029, 193), 'target.shape': (687029,), 'treatment.shape': (687029,)}
    return data


def test_fetch_lenta(lenta_dataset, data_home):
    data = fetch_lenta(data_home=data_home)
    assert isinstance(data, sklearn.utils.Bunch)
    assert set(data.keys()) == set(lenta_dataset['keys'])
    assert data.data.shape == lenta_dataset['data.shape']
    assert data.target.shape == lenta_dataset['target.shape']
    assert data.treatment.shape == lenta_dataset['treatment.shape']


@pytest.fixture
def x5_archives():
    return {
        'uplift_train.csv.gz': gzip.compress(b'client_id,treatment_flg,target\n12,1,0\n', mtime=0),
        'clients.csv.gz': gzip.compress(b'client_id,age\n12,38\n', mtime=0),
        'purchases.csv.gz': gzip.compress(b'client_id,product_id\n12,75\n12,81\n', mtime=0),
    }


def test_fetch_x5_download(tmp_path, monkeypatch, x5_archives):
    base_url = 'https://github.com/maks-sh/scikit-uplift-data/releases/download/x5-v1'
    requested = []

    def download(url, dest_path, *args):
        filename = Path(dest_path).name
        assert url == f'{base_url}/{filename}'
        Path(dest_path).write_bytes(x5_archives[filename])
        requested.append(filename)

    monkeypatch.setattr(dataset_loaders, '_download', download)
    for filename, content in x5_archives.items():
        monkeypatch.setitem(dataset_loaders._X5_MD5, filename, {hashlib.md5(content).hexdigest()})

    data = fetch_x5(data_home=tmp_path, dest_subdir='retailhero')
    assert sorted(requested) == sorted(x5_archives)
    assert isinstance(data, sklearn.utils.Bunch)
    assert set(data.keys()) == {'data', 'target', 'treatment', 'DESCR', 'feature_names', 'target_name', 'treatment_name'}
    assert set(data.data.keys()) == {'clients', 'train', 'purchases'}
    assert data.data.train.columns.tolist() == ['client_id']
    assert data.data.clients.age.tolist() == [38]
    assert data.data.purchases.product_id.tolist() == [75, 81]
    assert data.target.tolist() == [0]
    assert data.treatment.tolist() == [1]

    cache = tmp_path / 'retailhero'
    for filename, content in x5_archives.items():
        (cache / filename).write_bytes(content + b'corruption')
        with pytest.raises(ValueError, match=filename):
            fetch_x5(data_home=cache, download_if_missing=False)
        (cache / filename).write_bytes(content)


@pytest.mark.parametrize('train_md5, purchases_md5', [
    ('2720bbb659daa9e0989b2777b6a42d19', '48d2de13428e24e8b61d66fef02957a8'),
    ('1e8cc349ec573a25a3ae476938dc6c74', '9930b62febb9b321b35d6dabc06d5bb1'),
], ids=['original', 'x5-v1'])
def test_fetch_x5_cached_checksums(tmp_path, monkeypatch, x5_archives, train_md5, purchases_md5):
    for filename, content in x5_archives.items():
        (tmp_path / filename).write_bytes(content)

    # Supply known archive digests while parsing the small CSV fixtures.
    digests = {'uplift_train.csv.gz': train_md5, 'clients.csv.gz': 'b9cdeb2806b732771de03e819b3354c5',
               'purchases.csv.gz': purchases_md5}
    monkeypatch.setattr(dataset_loaders, '_get_file_hash', lambda path: digests[Path(path).name])
    monkeypatch.setattr(dataset_loaders, '_download', lambda *args: pytest.fail("unexpected download"))
    result = fetch_x5(data_home=tmp_path, download_if_missing=False)
    assert result.data.purchases.shape == (2, 2)


@pytest.fixture
def criteo10_dataset() -> dict:
    data = {'keys': ['data', 'target', 'treatment', 'DESCR', 'feature_names', 'target_name', 'treatment_name'],
            'data.shape': (1397960, 12)}
    return data


@pytest.mark.parametrize(
    'target_col, target_shape',
    [('visit', (1397960,)),
     ('conversion', (1397960,)),
     ('all', (1397960, 2))]
)
@pytest.mark.parametrize(
    'treatment_col, treatment_shape',
    [('exposure', (1397960,)),
     ('treatment', (1397960,)),
     ('all', (1397960, 2))]
)
def test_fetch_criteo10(
        criteo10_dataset, data_home,
        target_col, target_shape,
        treatment_col, treatment_shape
):
    data = fetch_criteo10(data_home=data_home, target_col=target_col, treatment_col=treatment_col)
    assert isinstance(data, sklearn.utils.Bunch)
    assert set(data.keys()) == set(criteo10_dataset['keys'])
    assert data.data.shape == criteo10_dataset['data.shape']
    assert data.target.shape == target_shape
    assert data.treatment.shape == treatment_shape

@pytest.mark.parametrize(
    'target_col, treatment_col',
    [('visit','new_trmnt'), ('new_target','treatment')]
    )    
def test_fetch_criteo_errors(target_col, treatment_col):
	with pytest.raises(ValueError):
		 fetch_criteo(target_col=target_col, treatment_col=treatment_col) 


@pytest.fixture
def hillstrom_dataset() -> dict:
    data = {'keys': ['data', 'target', 'treatment', 'DESCR', 'feature_names', 'target_name', 'treatment_name'],
            'data.shape': (64000, 8), 'treatment.shape': (64000,)}
    return data


@pytest.mark.parametrize(
    'target_col, target_shape',
    [('visit', (64_000,)),
     ('conversion', (64_000,)),
     ('spend', (64_000,)),
     ('all', (64_000, 3))]
)
def test_fetch_hillstrom(
        hillstrom_dataset, data_home,
        target_col, target_shape
):
    data = fetch_hillstrom(data_home=data_home, target_col=target_col)
    assert isinstance(data, sklearn.utils.Bunch)
    assert set(data.keys()) == set(hillstrom_dataset['keys'])
    assert data.data.shape == hillstrom_dataset['data.shape']
    assert data.target.shape == target_shape
    assert data.treatment.shape == hillstrom_dataset['treatment.shape']

def test_fetch_hillstrom_error():
	with pytest.raises(ValueError):
		 fetch_hillstrom(target_col='new_target')   


@pytest.fixture
def megafon_dataset() -> dict:
    data = {'keys': ['data', 'target', 'treatment', 'DESCR', 'feature_names', 'target_name', 'treatment_name'],
            'data.shape': (600000, 50), 'target.shape': (600000,), 'treatment.shape': (600000,)}
    return data


def test_fetch_megafon(megafon_dataset, data_home):
    data = fetch_megafon(data_home=data_home)
    assert isinstance(data, sklearn.utils.Bunch)
    assert set(data.keys()) == set(megafon_dataset['keys'])
    assert data.data.shape == megafon_dataset['data.shape']
    assert data.target.shape == megafon_dataset['target.shape']
    assert data.treatment.shape == megafon_dataset['treatment.shape']


@pytest.mark.parametrize("fetch_func", [fetch_hillstrom, fetch_criteo10, fetch_lenta, fetch_megafon])
def test_return_X_y_t(fetch_func, data_home):
    bunch = fetch_func(data_home=data_home)
    shapes = (bunch.data.shape, bunch.target.shape, bunch.treatment.shape)
    del bunch

    result = fetch_func(data_home=data_home, download_if_missing=False, return_X_y_t=True)
    assert isinstance(result, tuple)
    assert tuple(column.shape for column in result) == shapes
