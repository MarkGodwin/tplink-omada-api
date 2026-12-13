"""Tests for the connected clients CLI command."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from tplink_omada_client import cli
from tplink_omada_client.cli import command_clients
from tplink_omada_client.clients import OmadaWiredClient, OmadaWirelessClient


@pytest.mark.parametrize("dump", [False, True])
def test_connected_clients_print_one_row_per_client(monkeypatch, capsys, dump):
    async def get_connected_clients():
        yield OmadaWiredClient({"mac": "00-11-22-33-44-01", "name": "Hub client"})
        yield OmadaWiredClient({"mac": "00-11-22-33-44-02", "name": "EAP client", "connectDevType": "ap", "port": 2})
        yield OmadaWiredClient({
            "mac": "00-11-22-33-44-03",
            "name": "Switch client",
            "connectDevType": "switch",
            "switchName": "Stack",
            "port": 5,
        })
        yield OmadaWiredClient({"mac": "00-11-22-33-44-04", "name": "Gateway client", "connectDevType": "gateway", "gatewayName": "Router"})
        yield OmadaWirelessClient({"mac": "00-11-22-33-44-05", "name": "Wi-Fi client", "ssid": "Office", "apName": "Lobby"})
        yield OmadaWiredClient({
            "mac": "00-11-22-33-44-06",
            "name": "Named EAP client",
            "connectDevType": "ap",
            "apName": "Lobby",
            "apMac": "00-11-22-33-55-01",
            "port": 2,
        })
        yield OmadaWiredClient({
            "mac": "00-11-22-33-44-07",
            "name": "Unnamed EAP client",
            "connectDevType": "ap",
            "apMac": "00-11-22-33-55-02",
            "port": 3,
        })

    connection = AsyncMock()
    connection.__aenter__.return_value.get_site_client.return_value = SimpleNamespace(get_connected_clients=get_connected_clients)
    monkeypatch.setattr(command_clients, "get_target_config", lambda target: SimpleNamespace(site="Default"))
    monkeypatch.setattr(command_clients, "to_omada_connection", lambda config: connection)

    args = ["clients", "--dump"] if dump else ["clients"]
    assert cli.main(args) == 0

    lines = capsys.readouterr().out.splitlines()
    rows = [line for line in lines if line.startswith("00-11-22-33-44-")]
    expected = [
        ("00-11-22-33-44-01", "Hub client", "-"),
        ("00-11-22-33-44-02", "EAP client", "Port 2"),
        ("00-11-22-33-44-03", "Switch client", "Stack (5)"),
        ("00-11-22-33-44-04", "Gateway client", "Router"),
        ("00-11-22-33-44-05", "Wi-Fi client", "Office (Lobby)"),
        ("00-11-22-33-44-06", "Named EAP client", "Lobby (2)"),
        ("00-11-22-33-44-07", "Unnamed EAP client", "00-11-22-33-55-02 (3)"),
    ]
    assert rows == [f"{mac} {'-':15} {name:20} {connection_info}" for mac, name, connection_info in expected]
    if dump:
        assert [lines[lines.index(row) + 1] for row in rows] == ["--- BEGIN RAW DATA ---"] * len(rows)
