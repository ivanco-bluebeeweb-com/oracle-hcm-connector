# Oracle HCM Connector — Preparation

**Prepared:** 2026-08-23  
**Scope:** Tier 1 + Tier 2 + Tier 3, approved by the user’s explicit maximum-functionality request.

## 1. Product outcome

Oracle HCM Connector lets an authorized Imperal user connect one or more Oracle Fusion Cloud HCM tenants, inspect workforce records and reference structures, make explicit effective-dated worker updates where their Oracle role permits, and receive efficient workforce-quality summaries. It preserves Oracle as the system of record and never bypasses its data-role or REST-privilege model.

## 2. Connection architecture

- **Model:** BYOK, per Imperal account, multi-connection JSON secret.
- **Secret:** `oracle_hcm_connections`; each record contains an opaque connection id, user label, normalized resource base URL and either Basic-auth username/password or a bearer token.
- **Supported authentication:** HTTP Basic for an Oracle integration account, or a ready-issued OAuth 2.0 bearer token. Authentication selection is explicit (`auth_mode`).
- **No secret echo:** passwords/tokens are used only to create request headers, never returned in entities, labels, errors, panels, audit reports or logs.
- **Verification:** `connect_oracle_hcm` calls the documented Workers collection with a one-record bounded request before persisting credentials.
- **Host boundary:** connection base URLs must be HTTPS and are limited to the configured Oracle tenant host; endpoint parameters are local resource fragments, never user-provided absolute URLs.

## 3. Provider client

`oracle_hcm_client.py` is the single HTTP boundary. It:

1. normalizes tenant roots to `/hcmRestApi/resources/latest`;
2. builds Basic or Bearer authorization locally;
3. sets Oracle REST headers, including `REST-Framework-Version` when requested;
4. maps status codes into safe, user-facing structured errors;
5. preserves Oracle response JSON and HCM collection pagination (`items`, `count`, `hasMore`, `links`);
6. passes only explicitly supplied query params, `Effective-Of` context and JSON payloads;
7. supports GET, POST, PATCH and DELETE while handlers declare actual action risk.

## 4. Data model

- `ProviderConnection` / `ConnectionList`: safe account connection records.
- `GenericRecord` / `GenericRecordList`: preserves provider identifiers, titles, fields and pagination without falsely treating variable Oracle schemas as stable.
- `Worker`: safe headline view from each returned worker record; raw returned attributes remain under `data`.
- `WorkforceSnapshot`, `DataGapReport`, `OracleHCMAudit`: Imperal-computed, read-only analysis entities.
- Every `sdl.Entity` subclass declares default `id` and `title`, avoiding the known SDK validation failure.
- Every `@chat.function` receives a typed Pydantic parameter model. No untyped `params` registrations.

## 5. Tool design

### Tier 1

- Connection lifecycle: connect, list, disconnect, connection health.
- Worker collection/profile and work relationships / assignments.
- Read workforce structure: departments, locations, jobs, legal employers, business units, grades, positions.
- Create a worker and patch a worker only with caller-supplied fields and optional effective-date context.

### Tier 2

- Generic safe resource listing/detail access for documented HCM resources enabled in the connected tenant.
- Child-resource listing for workers and structure records.
- Generic create/patch/delete only for a caller-selected, documented resource path; deletion has `action_type="destructive"` and platform confirmation.
- Pagination is explicit: handlers accept `limit` and `offset`; they do not silently retrieve the full tenant.

### Tier 3

- Workforce snapshot.
- Explicit non-sensitive data-gap report.
- Connection and permission/pagination audit.
- Manager span-of-control analysis where returned worker data contains manager information.

## 6. UI design — component sketches

### `oracle_hcm_home` (center)

```text
Header: Oracle HCM
Subtitle: workforce access and data-quality operations
Divider
Connection-state summary
Row: Refresh workforce | Open App settings
Divider
Capability groups: Workers / Organization / Insights
```

### `oracle_hcm_sidebar` (left)

```text
Text: Connected tenant(s)
Connection names or “No tenant connected”
Divider
Text: Available workflows
Text: Workers, structure, workforce insights
Divider
Button: App settings (secondary)   ← final element
```

The sidebar contains no decorative cards, duplicate setup instructions or modal instructions. It is a left-aligned vertical stack with dividers. The only settings entry point is the final secondary `App settings` button.

### `oracle_hcm_settings` (center)

```text
Header: App settings
Text: Add an Oracle Fusion HCM tenant
Divider
Form (full width):
  label + tenant URL input (contextual placeholder)
  label + authentication-mode select
  label + username / password or bearer-token field
  label + connection label input
  Button row: Connect | Cancel
Divider
Existing connections with disconnect actions
```

Each input has a visible text label and a context-specific placeholder. Form container/content are full width of the center/left sidebar area. Saving invokes real handlers and returns their `summary`; connection changes refresh panels.

## 7. Validation and safety checks

1. `python -m py_compile` all local modules.
2. Import `main` under the application venv.
3. Run `imperal validate .`.
4. Assert all decorated functions have typed parameter models and all names are priced.
5. Grep for secret variables used in user-facing content; inspect destructive functions for `action_type="destructive"` rather than manual confirmation fields.
6. Do not submit or publish while a local validation blocker remains.

## 8. Pricing policy

Tool prices are recorded in `tool-prices.json` before any review action. Connection checks and connection listing/disconnection are free; simple provider reads use 8; explicit create/update operations use 16; bounded Imperal workforce insight reports use 20. This only uses the portfolio’s approved scale `{0, 8, 16, 20, 40, 60}`.
