"""Tests for listing clients on an Omada site."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from tplink_omada_client.clients import OmadaWiredClient, OmadaWirelessClient
from tplink_omada_client.omadaapiconnection import OmadaApiConnection
from tplink_omada_client.omadasiteclient import OmadaSiteClient


def _connection(version: str) -> OmadaApiConnection:
    connection = OmadaApiConnection("https://omada.example", "user", "pass")
    connection._controller_id = "controller-id"
    connection._controller_version = version
    return connection


async def _collect(clients):
    return [client async for client in clients]


@pytest.mark.parametrize("version", ["6.2.0.0", "6.3.0.112"])
def test_known_clients_use_openapi_with_large_initial_page(version):
    connection = _connection(version)
    requests = []
    pages = iter([
        [{"wireless": True, "active": False, "lastSeen": 1700000000000}, {"wireless": None}],
        [{"wireless": False, "active": True, "blocked": True}],
    ])

    async def request(method, url, *, json):
        requests.append((method, url, json.copy()))
        return {"currentSize": 2, "totalRows": 3, "data": next(pages)}

    connection.request = request
    site = OmadaSiteClient("site-id", connection)

    clients = asyncio.run(_collect(site.get_known_clients()))

    url = "https://omada.example/openapi/v2/controller-id/sites/site-id/clients"
    assert requests == [
        ("post", url, {"scope": 0, "sorts": {}, "page": 1, "pageSize": 1000}),
        ("post", url, {"scope": 0, "sorts": {}, "page": 2, "pageSize": 2}),
    ]
    wireless, wired = clients
    assert isinstance(wireless, OmadaWirelessClient)
    assert wireless.is_active is False
    assert wireless.last_seen == 1700000000
    assert isinstance(wired, OmadaWiredClient)
    assert wired.is_blocked is True


def test_known_clients_use_legacy_endpoint_before_6_2():
    connection = _connection("6.1.0.19")
    connection.request = AsyncMock(return_value={"currentSize": 100, "totalRows": 1, "data": [{"wireless": False, "block": True}]})
    site = OmadaSiteClient("site-id", connection)

    (client,) = asyncio.run(_collect(site.get_known_clients()))

    connection.request.assert_awaited_once_with(
        "get", "https://omada.example/controller-id/api/v2/sites/site-id/insight/clients", {"currentPage": 1, "currentPageSize": 100}
    )
    assert isinstance(client, OmadaWiredClient)
    assert client.is_blocked is True


def test_connected_clients_keep_default_openapi_page_size():
    connection = _connection("6.3.0.112")
    connection.request = AsyncMock(return_value={"currentSize": 100, "totalRows": 0, "data": []})
    site = OmadaSiteClient("site-id", connection)

    assert asyncio.run(_collect(site.get_connected_clients())) == []

    connection.request.assert_awaited_once_with(
        "post",
        "https://omada.example/openapi/v2/controller-id/sites/site-id/clients",
        json={"filters": {"active": True}, "sorts": {}, "hideHealthUnsupported": True, "scope": 1, "page": 1, "pageSize": 100},
    )
