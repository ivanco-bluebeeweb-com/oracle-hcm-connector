"""Oracle HCM Connector settings: connection lifecycle only."""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
import handlers as h


def _connection_row(connection: dict) -> ui.UINode:
    return ui.Stack(direction="v", gap=1, align="stretch", children=[
        ui.Text(connection.get("label") or "Oracle HCM", variant="body"),
        ui.Text(connection.get("base_url", ""), variant="caption"),
        ui.Text(f"Authentication: {connection.get('auth_mode', 'basic')}", variant="caption"),
        ui.Button(
            "Disconnect", variant="danger", size="sm",
            on_click=ui.Call("disconnect_oracle_hcm", {"connection_id": connection.get("id")}),
        ),
    ])


@ext.panel("oracle_hcm_settings", slot="center", title="Oracle HCM settings")
async def oracle_hcm_settings(ctx, **kwargs) -> ui.UINode:
    connections = await h._load_connections(ctx)
    if not connections:
        return ui.Stack(direction="v", gap=1, align="stretch", children=[
            ui.Text("Connections", variant="heading"),
            ui.Text("No Oracle HCM tenants connected yet.", variant="caption"),
        ])
    children: list[ui.UINode] = [ui.Text("Connections", variant="heading")]
    for index, connection in enumerate(connections):
        if index:
            children.append(ui.Divider())
        children.append(_connection_row(connection))
    return ui.Stack(direction="v", gap=3, align="stretch", children=children)
