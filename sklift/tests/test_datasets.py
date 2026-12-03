import pytest
import sklearn

from functools import partial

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


@pytest.mark.skip(reason="X5 RetailHero archives are not available yet")
def test_fetch_x5(data_home):
    data = fetch_x5(data_home=data_home)
    assert isinstance(data, sklearn.utils.Bunch)
    assert set(data.keys()) == {'data', 'target', 'treatment', 'DESCR', 'feature_names', 'target_name', 'treatment_name'}
    assert set(data.data.keys()) == {'clients', 'train', 'purchases'}
    assert data.data.clients.shape == (400162, 5)
    assert data.data.train.shape == (200039, 1)
    assert data.target.shape == data.treatment.shape == (200039,)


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
