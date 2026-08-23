# Oracle HCM Connector — Post-Audit Log

## 2026-08-23 — Initial implementation audit

### Scope audited

- Connection lifecycle and encrypted BYOK connection record handling.
- Oracle Fusion HCM REST client URL, authentication, error and collection handling.
- Workers, worker child records, approved workforce-structure resources and read-only efficiency reports.
- Panel contract, manifest generation and action pricing.

### Static verification

| Check | Result |
|---|---|
| `python -m py_compile *.py` | pass |
| Import `main` in project venv | pass |
| Function registration / typed parameters | pass: 17 functions |
| Function-to-price mapping | pass: 17 functions / 17 prices |
| `imperal build .` | pass |
| `imperal validate .` | pass: 0 errors, 0 warnings |
| Offline client tests | pass: 6 tests |

### Security review

- Tenant base URLs require HTTPS and a host; client normalizes them to the HCM REST root.
- Resource fragments reject absolute URLs, leading slashes and traversal before HTTP dispatch.
- Basic credentials are encoded only in an outbound `Authorization` header; bearer tokens are never returned from connection/list/panel entities.
- Generic resource operations use a positive allowlist. They do not accept arbitrary Oracle REST paths.
- Workforce quality reports are read-only, bounded and omit sensitive field scans by default.
- Worker/structure writes remain explicit actions. Effective-dated context is an explicit parameter and is not invented silently.

### Release-source verification

- GitHub repository: `https://github.com/ivanco-bluebeeweb-com/oracle-hcm-connector`.
- Visibility: public.
- Before deployment, local `main` and `origin/main` were verified to point to the same commit: `c3ccbbb`.
- The Imperal deploy sequence must use this pushed public source, then apply committed pricing before Marketplace review.

### Outstanding external verification

A real Oracle Fusion HCM sandbox or production tenant is not connected locally. The following must be run against an authorized Oracle tenant before Marketplace submission:

1. Connect through each supported authentication mode available to that tenant.
2. Confirm the tenant release’s exact enabled resource names and caller data roles.
3. Verify a non-destructive worker read, structure read and report scenario.
4. Verify one approved effective-dated write in a sandbox, then check Oracle audit history and idempotent retry behavior.
5. Confirm the declared integration user exposes only the minimum required Oracle REST privileges.

### Deployment state

Local SDK deployment was attempted on 2026-08-23. It was blocked before registry contact because this terminal lacks `IMPERAL_REGISTRY_URL` / `IMPERAL_API_KEY` and has no `.imperal/credentials`. No app was deployed, submitted or published as a result.
