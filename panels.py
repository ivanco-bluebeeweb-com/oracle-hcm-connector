"""Oracle HCM Connector sidebar and connection-help panels.

The sidebar deliberately uses plain Stack/Divider layout, never cards. Every
input has a visible label and contextual placeholder; the form stretches to
its entire sidebar width. Setup guidance exists only in the help dialog.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
import handlers as h


def _settings_button() -> ui.UINode:
    return ui.Button(
        "App settings", variant="secondary", size="sm", full_width=True,
        on_click=ui.Call("__panel__oracle_hcm_settings"),
    )


def _connection_rows(connections: list[dict]) -> ui.UINode:
    if not connections:
        return ui.Text("No Oracle HCM tenants connected yet.", variant="caption")
    children: list[ui.UINode] = []
    for index, connection in enumerate(connections):
        if index:
            children.append(ui.Divider())
        children.extend([
            ui.Text(connection.get("label") or "Oracle HCM", variant="body"),
            ui.Text(connection.get("base_url", ""), variant="caption"),
        ])
    return ui.Stack(direction="v", gap=1, align="stretch", children=children)


def _connect_form() -> ui.UINode:
    return ui.Stack(direction="v", gap=3, align="stretch", children=[
        ui.Button("How do I set this up?", variant="ghost", size="sm", icon="HelpCircle",
                  on_click=ui.Call("__panel__oracle_hcm_connect_help")),
        ui.Form(
            action="connect_oracle_hcm",
            submit_label="Verify and connect",
            children=[
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("Oracle Fusion tenant URL", variant="caption"),
                    ui.Input(param_name="base_url", placeholder="https://company.fa.us2.oraclecloud.com"),
                ]),
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("Authentication method", variant="caption"),
                    ui.Select(param_name="auth_mode", value="basic", options=[
                        {"label": "Basic authentication", "value": "basic"},
                        {"label": "OAuth bearer token", "value": "bearer"},
                    ]),
                ]),
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("Integration username", variant="caption"),
                    ui.Input(param_name="username", placeholder="oracle.integration@company.com"),
                ]),
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("Integration password", variant="caption"),
                    ui.Password(param_name="password", placeholder="Password for the Oracle integration user"),
                ]),
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("OAuth bearer token", variant="caption"),
                    ui.Password(param_name="bearer_token", placeholder="Paste only when bearer authentication is selected"),
                ]),
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("Connection label (optional)", variant="caption"),
                    ui.Input(param_name="label", placeholder="e.g. Production HR"),
                ]),
            ],
        ),
    ])


@ext.panel("oracle_hcm_sidebar", slot="left", title="Oracle HCM", icon="👥",
           default_width=320, min_width=260, max_width=420)
async def oracle_hcm_sidebar(ctx, **kwargs) -> ui.UINode:
    connections = await h._load_connections(ctx)
    children: list[ui.UINode] = [
        ui.Header(text="Oracle HCM", level=2, subtitle="Manage authorized workforce operations"),
    ]
    if connections:
        children += [ui.Text("Connected tenants", variant="subtitle"), _connection_rows(connections), ui.Divider()]
    children += [_connect_form(), ui.Divider(), _settings_button()]
    return ui.Stack(direction="v", gap=4, align="stretch", children=children)


@ext.panel("oracle_hcm_connect_help", slot="center", title="How to connect Oracle HCM", center_overlay=True)
async def oracle_hcm_connect_help(ctx, **kwargs) -> ui.UINode:
    return ui.Dialog(
        title="How to connect Oracle HCM",
        content=ui.Stack(direction="v", gap=3, children=[
            ui.Alert(title="Use an authorized integration account", message="Oracle data roles and REST privileges determine exactly which HCM resources this connector can read or change.", type="info"),
            ui.Text("1. In Oracle Fusion Cloud, obtain the URL of your HCM tenant."),
            ui.Text("2. Create or use an integration account with the minimum required HCM REST privileges."),
            ui.Text("3. Choose Basic authentication, or obtain a ready-issued OAuth bearer token from your organization’s approved flow."),
            ui.Text("4. Enter the tenant URL and credentials. Oracle HCM verifies access to Workers before saving the connection."),
            ui.Link(label="Open Oracle Human Resources REST API documentation", href="https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/api-human-resources.html"),
        ]),
        confirm_label="", cancel_label="Close",
    )


@ext.panel("oracle_hcm_home", slot="center", title="Oracle HCM", center_overlay=True)
async def oracle_hcm_home(ctx, **kwargs) -> ui.UINode:
    return ui.Empty(message="Nothing to show here — use the sidebar to connect an Oracle HCM tenant or run a workforce action.", icon="👈")
