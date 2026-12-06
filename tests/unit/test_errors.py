"""HttpStatusError.retryable 边界覆盖与顶层异常导出。"""

import pytest

import em
from em.core import errors
from em.core.errors import HttpStatusError

PUBLIC_ERRORS = (
    "ChannelError",
    "ConfigError",
    "EgressRetryStopped",
    "EmError",
    "EmptyResponseError",
    "HttpStatusError",
    "IncompleteSnapshotError",
    "IncompleteReportError",
    "InterfaceNotFoundError",
    "InvalidContentError",
    "NetworkError",
    "PageDeadlineExceeded",
    "ProxyConnectError",
    "ProxyUnavailableError",
    "QueryRejectedError",
    "RemoteDisconnectError",
    "SecurityNotFoundError",
    "UpstreamBusyError",
    "UpstreamReadTimeout",
)


def test_errors_are_exported_from_package() -> None:
    for name in PUBLIC_ERRORS:
        assert getattr(em, name) is getattr(errors, name)
        assert name in em.__all__


def test_upstream_busy_is_catchable_as_em_error() -> None:
    assert issubclass(em.UpstreamBusyError, em.EmError)
    with pytest.raises(em.EmError):
        raise em.UpstreamBusyError("9701")


@pytest.mark.parametrize(
    "code,expected",
    [
        (500, True),
        (502, True),
        (503, True),
        (599, True),
        (403, True),
        (429, True),
        (400, False),
        (401, False),
        (404, False),
        (418, False),
        (200, False),
        (301, False),
        (302, False),
    ],
)
def test_retryable(code: int, expected: bool) -> None:
    assert HttpStatusError(code).retryable is expected


def test_message_contains_status() -> None:
    e = HttpStatusError(503, "Service Unavailable")
    assert "503" in str(e)
    assert "Service Unavailable" in str(e)
