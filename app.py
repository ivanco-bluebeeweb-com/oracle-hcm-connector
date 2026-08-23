"""Oracle Fusion Cloud HCM extension declaration and lifecycle hooks.

Oracle HCM contains sensitive workforce data. This connector therefore uses
per-user BYOK connections: Imperal stores credentials encrypted and uses them
only for the Oracle Fusion tenant the user explicitly configures. Oracle data
roles and REST privileges remain the authoritative access boundary.
"""
from __future__ import annotations

from imperal_sdk import ChatExtension, Extension

ext = Extension(
    "oracle-hcm-connector",
    version="0.1.0",
    display_name="Oracle HCM",
    description=(
        "Connect your own Oracle Fusion Cloud HCM tenant to manage authorized "
        "workforce records, assignments, workforce structures and selected HR "
        "resources, with read-only workforce health reports."
    ),
    icon="icon.svg",
    capabilities=["oracle_hcm:read", "oracle_hcm:write"],
    actions_explicit=True,
    system=False,
)

chat = ChatExtension(
    ext,
    tool_name="oracle_hcm",
    description=(
        "Oracle Fusion Cloud HCM workforce operations: workers, assignments, "
        "workforce structures, approved HR resources and privacy-conscious "
        "workforce quality reports."
    ),
)

ext.secret(
    "oracle_hcm_connections",
    "Vault-encrypted JSON array of Oracle HCM connections and credentials. Managed by connect_oracle_hcm and disconnect_oracle_hcm.",
    required=False,
    write_mode="both",
    max_bytes=65536,
    rotation_hint_days=90,
)(lambda: None)


@ext.health_check
async def health_check(ctx):
    raw = await ctx.secrets.get("oracle_hcm_connections")
    return {"ok": True, "configured": bool(raw)}
