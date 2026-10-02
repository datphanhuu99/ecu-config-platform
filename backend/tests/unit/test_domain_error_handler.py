import asyncio
import json

import pytest

from app.core.exceptions import (
    ConflictError,
    DomainValidationError,
    EcuCommunicationError,
    EcuConnectionError,
    InvalidConfigurationError,
    NotFoundError,
)
from app.main import domain_error_handler


@pytest.mark.parametrize(
    "error_cls, expected_status",
    [
        (NotFoundError, 404),
        (ConflictError, 409),
        (DomainValidationError, 400),
        (EcuConnectionError, 400),
        (InvalidConfigurationError, 500),
        (EcuCommunicationError, 500),
    ],
)
def test_domain_error_maps_to_http_status(error_cls, expected_status):
    response = asyncio.run(domain_error_handler(None, error_cls("boom")))

    assert response.status_code == expected_status
    assert json.loads(response.body) == {"detail": "boom"}
