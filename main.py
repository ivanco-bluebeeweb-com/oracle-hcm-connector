"""Oracle HCM Connector entrypoint for Imperal validation and runtime."""
from __future__ import annotations

import os
import sys

_EXT_DIR = os.path.dirname(os.path.abspath(__file__))
if _EXT_DIR not in sys.path:
    sys.path.insert(0, _EXT_DIR)

for _module in ("app", "schemas", "oracle_hcm_client", "handlers", "panels", "panels_settings"):
    sys.modules.pop(_module, None)

from app import ext, chat  # noqa: E402,F401
import handlers  # noqa: E402,F401
import panels  # noqa: E402,F401
import panels_settings  # noqa: E402,F401
