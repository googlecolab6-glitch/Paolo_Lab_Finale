import pytest


@pytest.fixture
def anyio_backend():
    # I test asincroni (@pytest.mark.anyio) girano solo con asyncio, non con trio.
    return "asyncio"
