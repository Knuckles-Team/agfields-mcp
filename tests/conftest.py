"""Offline-by-construction guard (FR-010).

An autouse fixture makes any real socket connection during the test suite
fail loudly: every API test injects ``httpx.MockTransport`` clients, and
the pure modules never open I/O. Live endpoint evidence lives separately
in ``docs/evidence/`` and the lane report — never inside pytest.
"""

from __future__ import annotations

import socket

import pytest

_SOCKET = socket.socket
_CONNECT = socket.socket.connect


def _blocked_connect(self, address, *args, **kwargs):  # noqa: ANN001
    raise AssertionError(f"tests must not open network connections (tried {address!r})")


@pytest.fixture(autouse=True)
def no_network():
    socket.socket.connect = _blocked_connect  # type: ignore[method-assign]
    try:
        yield
    finally:
        socket.socket.connect = _CONNECT  # type: ignore[method-assign]
