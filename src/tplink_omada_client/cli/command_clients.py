"""Implementation for 'clients' command"""

from argparse import _SubParsersAction

from tplink_omada_client.clients import OmadaWiredClient, OmadaWirelessClient

from .config import get_target_config, to_omada_connection
from .util import dump_raw_data, get_target_argument


async def command_clients(args) -> int:
    """Executes 'clients' command"""
    controller = get_target_argument(args)
    config = get_target_config(controller)

    async with to_omada_connection(config) as client:
        site_client = await client.get_site_client(config.site)
        async for client in site_client.get_connected_clients():
            connection_info = "-"
            if isinstance(client, OmadaWiredClient):
                if client.connect_dev_type == "gateway":
                    connection_info = client.gateway_name or "-"
                else:
                    if client.connect_dev_type == "ap":
                        device_name = client.ap_name or client.ap_mac
                    else:
                        device_name = client.switch_name
                    port = client.port
                    if port is not None and port >= 0:
                        connection_info = f"{device_name} ({port})" if device_name else f"Port {port}"
                    else:
                        connection_info = device_name or "-"
            elif isinstance(client, OmadaWirelessClient):
                connection_info = f"{client.ssid} ({client.ap_name})"

            print(f"{client.mac} {client.ip or '-':15} {client.name or '':20} {connection_info}")
            dump_raw_data(args, client)
    return 0


def arg_parser(subparsers: _SubParsersAction) -> None:
    """Configures arguments parser for 'clients' command"""
    clients_parser = subparsers.add_parser("clients", aliases=["c"], help="Lists clients connected to site network")
    clients_parser.add_argument("-d", "--dump", help="Output raw client information", action="store_true")

    clients_parser.set_defaults(func=command_clients)
