"""Chat functions for Oracle Fusion Cloud HCM Connector."""
from __future__ import annotations

import json
import uuid
from collections import Counter
from typing import Any

from imperal_sdk import ActionResult

from app import chat
import oracle_hcm_client as oc
from schemas import (
    ConnectionIdParams, ConnectOracleHCMParams, CreateWorkerParams, DataGapFinding,
    DataGapReport, DataGapReportParams, GenericRecord, GenericRecordList, GetParams, ListParams,
    NoParams, OracleHCMAudit, ProviderConnection, ResourceCreateParams,
    ResourceGetParams, ResourceListParams, ResourceUpdateParams, SpanOfControlParams,
    UpdateWorkerParams, UpcomingEffectiveChangesParams, WorkerChildListParams, WorkerListParams,
    WorkforceGroup, WorkforceSnapshot, WorkforceSnapshotParams,
)

_SECRET = "oracle_hcm_connections"
_READ_RESOURCES = {
    "departments", "locations", "jobs", "grades", "positions", "businessUnits",
    "legalEmployers", "organizations", "workSchedules", "goals", "performanceDocuments",
    "requisitions", "jobOffers", "absences",
}
_WRITE_RESOURCES = {"departments", "locations", "jobs", "positions"}
_CHILD_RESOURCES = {"workRelationships", "assignments", "names", "emails", "phones", "addresses"}


async def _load_connections(ctx) -> list[dict[str, Any]]:
    raw = await ctx.secrets.get(_SECRET)
    if not raw:
        return []
    try:
        value = json.loads(raw)
        return value if isinstance(value, list) else []
    except (TypeError, ValueError):
        return []


async def _save_connections(ctx, connections: list[dict[str, Any]]) -> None:
    await ctx.secrets.set(_SECRET, json.dumps(connections))


async def _require(ctx, connection_id: str) -> tuple[dict[str, Any] | None, ActionResult | None]:
    records = await _load_connections(ctx)
    connection = next((item for item in records if item.get("id") == connection_id), None) if connection_id else (records[0] if records else None)
    if connection is None:
        return None, ActionResult.error("No Oracle HCM tenant is connected. Use connect_oracle_hcm first.", code="ORACLE_HCM_CONNECTION_MISSING")
    return connection, None


def _connection_entity(connection: dict[str, Any], connected: bool = True) -> ProviderConnection:
    return ProviderConnection(
        id=str(connection.get("id", "")), title=str(connection.get("label") or "Oracle HCM"),
        connected=connected, detail="Credentials stored securely.",
        base_url=str(connection.get("base_url", "")), auth_mode=str(connection.get("auth_mode", "")),
    )


def _record(item: dict[str, Any]) -> GenericRecord:
    identifier = str(item.get("PersonId") or item.get("PersonNumber") or item.get("WorkerId") or item.get("Id") or item.get("id") or item.get("OrganizationId") or "")
    title = str(item.get("DisplayName") or item.get("PersonName") or item.get("Name") or item.get("DepartmentName") or item.get("LocationName") or item.get("JobName") or identifier)
    detail = str(item.get("AssignmentStatusType") or item.get("DepartmentName") or item.get("LocationName") or item.get("Status") or "")
    return GenericRecord(id=identifier, title=title, detail=detail, data=item)


def _query(params: ListParams) -> dict[str, Any]:
    return {
        "limit": params.limit, "offset": params.offset, "q": params.q,
        "fields": params.fields, "onlyData": params.only_data,
    }


def _effective_path(resource: str, resource_id: str) -> str:
    return f"{resource}/{resource_id}"


def _valid_resource(resource: str, *, write: bool = False) -> bool:
    return resource in (_WRITE_RESOURCES if write else _READ_RESOURCES)


async def _list_resource(ctx, connection_id: str, resource: str, params: ListParams) -> ActionResult:
    connection, error = await _require(ctx, connection_id)
    if error:
        return error
    try:
        payload = await oc.get(connection, resource, params=_query(params))
    except oc.OracleHCMAPIError as exc:
        return ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    items, count, has_more = oc.rows(payload)
    return ActionResult.success(GenericRecordList(records=[_record(item) for item in items], count=count, has_more=has_more, offset=params.offset), f"Loaded {len(items)} Oracle HCM record(s).")


@chat.function("connect_oracle_hcm", "Connect an Oracle Fusion Cloud HCM tenant via Basic credentials or a ready-issued bearer token, after verifying worker access.", action_type="write", chain_callable=True, data_model=ProviderConnection, event="oracle-hcm-connector.connected", effects=["oracle_hcm.provider.connected"])
async def connect_oracle_hcm(ctx, params: ConnectOracleHCMParams) -> ActionResult:
    """Imperal action handler for connect oracle hcm."""
    mode = params.auth_mode.lower().strip()
    if mode not in {"basic", "bearer"}:
        return ActionResult.error("Authentication mode must be 'basic' or 'bearer'.", code="ORACLE_HCM_AUTH_MODE_INVALID")
    if mode == "basic" and (not params.username or not params.password):
        return ActionResult.error("Basic authentication requires an Oracle username and password.", code="ORACLE_HCM_CREDENTIALS_REQUIRED")
    if mode == "bearer" and not params.bearer_token:
        return ActionResult.error("Bearer authentication requires a ready-issued OAuth token.", code="ORACLE_HCM_TOKEN_REQUIRED")
    try:
        base_url = oc.normalize_base_url(params.base_url)
    except oc.OracleHCMAPIError as exc:
        return ActionResult.error(str(exc), code="ORACLE_HCM_URL_INVALID")
    connection = {"id": str(uuid.uuid4()), "label": params.label, "base_url": base_url, "auth_mode": mode, "username": params.username, "password": params.password, "bearer_token": params.bearer_token}
    try:
        await oc.get(connection, "workers", params={"limit": 1, "onlyData": True})
    except oc.OracleHCMAPIError as exc:
        return ActionResult.error(str(exc), code="ORACLE_HCM_CREDENTIALS_REJECTED")
    connections = await _load_connections(ctx)
    connections.append(connection)
    await _save_connections(ctx, connections)
    return ActionResult.success(_connection_entity(connection), "Oracle HCM tenant connected.", refresh_panels=["oracle_hcm_sidebar", "oracle_hcm_home", "oracle_hcm_settings"])


@chat.function("disconnect_oracle_hcm", "Disconnect an Oracle HCM tenant: removes its saved credentials only; nothing is changed in Oracle.", action_type="write", chain_callable=True, data_model=ProviderConnection, event="oracle-hcm-connector.disconnected", effects=["oracle_hcm.provider.disconnected"])
async def disconnect_oracle_hcm(ctx, params: ConnectionIdParams) -> ActionResult:
    """Imperal action handler for disconnect oracle hcm."""
    connections = await _load_connections(ctx)
    remaining = [item for item in connections if item.get("id") != params.connection_id]
    if len(remaining) == len(connections):
        return ActionResult.error("Oracle HCM connection was not found.", code="ORACLE_HCM_CONNECTION_NOT_FOUND")
    await _save_connections(ctx, remaining)
    return ActionResult.success(ProviderConnection(id=params.connection_id, connected=False), "Oracle HCM tenant disconnected.", refresh_panels=["oracle_hcm_sidebar", "oracle_hcm_home", "oracle_hcm_settings"])


@chat.function("list_connections", "List connected Oracle HCM tenants without exposing credentials or tokens.", action_type="read", chain_callable=True, data_model=GenericRecordList, event="oracle-hcm-connector.connections.listed")
async def list_connections(ctx, params: NoParams) -> ActionResult:
    """Imperal action handler for list connections."""
    connections = await _load_connections(ctx)
    records = [GenericRecord(id=str(item.get("id", "")), title=str(item.get("label") or "Oracle HCM"), detail=str(item.get("base_url", ""))) for item in connections]
    return ActionResult.success(GenericRecordList(records=records, count=len(records)), f"{len(records)} Oracle HCM connection(s).")


@chat.function("list_workers", "List workers from Oracle HCM with bounded pagination and optional Oracle REST filtering.", action_type="read", chain_callable=True, data_model=GenericRecordList, event="oracle-hcm-connector.workers.listed")
async def list_workers(ctx, params: WorkerListParams) -> ActionResult:
    """Imperal action handler for list workers."""
    if params.name_or_number and not params.q:
        params.q = f"PersonNumber like '%{params.name_or_number}%'"
    return await _list_resource(ctx, params.connection_id, "workers", params)


@chat.function("get_worker", "Read one Oracle HCM worker by unique id.", action_type="read", chain_callable=True, data_model=GenericRecord, event="oracle-hcm-connector.worker.loaded")
async def get_worker(ctx, params: GetParams) -> ActionResult:
    """Imperal action handler for get worker."""
    connection, error = await _require(ctx, params.connection_id)
    if error: return error
    try:
        data = await oc.get(connection, _effective_path("workers", params.resource_id), params={"fields": params.fields}, effective_date=params.effective_date)
    except oc.OracleHCMAPIError as exc: return ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    return ActionResult.success(_record(data if isinstance(data, dict) else {}), "Oracle HCM worker loaded.")


@chat.function("create_worker", "Create an Oracle HCM worker using caller-supplied, tenant-authorized Worker fields and explicit effective-date context.", action_type="write", chain_callable=True, data_model=GenericRecord, event="oracle-hcm-connector.worker.created", effects=["oracle_hcm.worker.created"])
async def create_worker(ctx, params: CreateWorkerParams) -> ActionResult:
    """Imperal action handler for create worker."""
    if not params.fields: return ActionResult.error("At least one Oracle Worker field is required.", code="ORACLE_HCM_FIELDS_REQUIRED")
    connection, error = await _require(ctx, params.connection_id)
    if error: return error
    try: data = await oc.post(connection, "workers", body=params.fields, effective_date=params.effective_date)
    except oc.OracleHCMAPIError as exc: return ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    return ActionResult.success(_record(data if isinstance(data, dict) else {}), "Oracle HCM worker created.")


@chat.function("update_worker", "Update selected Oracle HCM worker fields. Effective-date context is explicit; omitted fields are unchanged.", action_type="write", chain_callable=True, data_model=GenericRecord, event="oracle-hcm-connector.worker.updated", effects=["oracle_hcm.worker.updated"])
async def update_worker(ctx, params: UpdateWorkerParams) -> ActionResult:
    """Imperal action handler for update worker."""
    if not params.fields: return ActionResult.error("At least one field to update is required.", code="ORACLE_HCM_FIELDS_REQUIRED")
    connection, error = await _require(ctx, params.connection_id)
    if error: return error
    try: data = await oc.patch(connection, _effective_path("workers", params.resource_id), body=params.fields, effective_date=params.effective_date)
    except oc.OracleHCMAPIError as exc: return ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    return ActionResult.success(_record(data if isinstance(data, dict) else {}), "Oracle HCM worker updated.")


@chat.function("list_worker_child_records", "List an allowed child collection for a worker: relationships, assignments, names, emails, phones or addresses.", action_type="read", chain_callable=True, data_model=GenericRecordList, event="oracle-hcm-connector.worker_child.listed")
async def list_worker_child_records(ctx, params: WorkerChildListParams) -> ActionResult:
    """Imperal action handler for list worker child records."""
    if params.child_resource not in _CHILD_RESOURCES:
        return ActionResult.error("This worker child collection is not supported by the safe allow-list.", code="ORACLE_HCM_CHILD_RESOURCE_INVALID")
    connection, error = await _require(ctx, params.connection_id)
    if error: return error
    try: payload = await oc.get(connection, f"workers/{params.worker_id}/{params.child_resource}", params=_query(params), effective_date=params.effective_date)
    except oc.OracleHCMAPIError as exc: return ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    items, count, has_more = oc.rows(payload)
    return ActionResult.success(GenericRecordList(records=[_record(item) for item in items], count=count, has_more=has_more, offset=params.offset), f"Loaded {len(items)} worker child record(s).")


@chat.function("list_hcm_resource", "List an enabled Oracle HCM workforce or talent collection from the approved resource catalogue.", action_type="read", chain_callable=True, data_model=GenericRecordList, event="oracle-hcm-connector.resource.listed")
async def list_hcm_resource(ctx, params: ResourceListParams) -> ActionResult:
    """Imperal action handler for list hcm resource."""
    if not _valid_resource(params.resource): return ActionResult.error("This Oracle HCM resource is not in the approved safe catalogue.", code="ORACLE_HCM_RESOURCE_INVALID")
    return await _list_resource(ctx, params.connection_id, params.resource, params)


@chat.function("get_hcm_resource", "Read one record from an approved Oracle HCM workforce or talent resource.", action_type="read", chain_callable=True, data_model=GenericRecord, event="oracle-hcm-connector.resource.loaded")
async def get_hcm_resource(ctx, params: ResourceGetParams) -> ActionResult:
    """Imperal action handler for get hcm resource."""
    if not _valid_resource(params.resource): return ActionResult.error("This Oracle HCM resource is not in the approved safe catalogue.", code="ORACLE_HCM_RESOURCE_INVALID")
    connection, error = await _require(ctx, params.connection_id)
    if error: return error
    try: data = await oc.get(connection, _effective_path(params.resource, params.resource_id), params={"fields": params.fields}, effective_date=params.effective_date)
    except oc.OracleHCMAPIError as exc: return ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    return ActionResult.success(_record(data if isinstance(data, dict) else {}), "Oracle HCM resource record loaded.")


@chat.function("create_hcm_resource", "Create a record in a write-enabled, approved Oracle HCM workforce structure collection.", action_type="write", chain_callable=True, data_model=GenericRecord, event="oracle-hcm-connector.resource.created", effects=["oracle_hcm.resource.created"])
async def create_hcm_resource(ctx, params: ResourceCreateParams) -> ActionResult:
    """Imperal action handler for create hcm resource."""
    if not _valid_resource(params.resource, write=True): return ActionResult.error("This resource is not enabled for safe generic creation.", code="ORACLE_HCM_WRITE_RESOURCE_INVALID")
    if not params.fields: return ActionResult.error("At least one resource field is required.", code="ORACLE_HCM_FIELDS_REQUIRED")
    connection, error = await _require(ctx, params.connection_id)
    if error: return error
    try: data = await oc.post(connection, params.resource, body=params.fields, effective_date=params.effective_date)
    except oc.OracleHCMAPIError as exc: return ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    return ActionResult.success(_record(data if isinstance(data, dict) else {}), "Oracle HCM resource record created.")


@chat.function("update_hcm_resource", "Update selected fields of an approved Oracle HCM workforce-structure record.", action_type="write", chain_callable=True, data_model=GenericRecord, event="oracle-hcm-connector.resource.updated", effects=["oracle_hcm.resource.updated"])
async def update_hcm_resource(ctx, params: ResourceUpdateParams) -> ActionResult:
    """Imperal action handler for update hcm resource."""
    if not _valid_resource(params.resource, write=True): return ActionResult.error("This resource is not enabled for safe generic updates.", code="ORACLE_HCM_WRITE_RESOURCE_INVALID")
    if not params.fields: return ActionResult.error("At least one field to update is required.", code="ORACLE_HCM_FIELDS_REQUIRED")
    connection, error = await _require(ctx, params.connection_id)
    if error: return error
    try: data = await oc.patch(connection, _effective_path(params.resource, params.resource_id), body=params.fields, effective_date=params.effective_date)
    except oc.OracleHCMAPIError as exc: return ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    return ActionResult.success(_record(data if isinstance(data, dict) else {}), "Oracle HCM resource record updated.")


async def _worker_rows(ctx, connection_id: str, params: ListParams, maximum: int) -> tuple[list[dict[str, Any]], bool, ActionResult | None]:
    connection, error = await _require(ctx, connection_id)
    if error: return [], False, error
    request_limit = min(maximum, 200)
    try: payload = await oc.get(connection, "workers", params={"limit": request_limit, "offset": params.offset, "fields": params.fields, "q": params.q, "onlyData": True})
    except oc.OracleHCMAPIError as exc: return [], False, ActionResult.error(str(exc), code="ORACLE_HCM_API_ERROR")
    items, _, has_more = oc.rows(payload)
    return items[:maximum], has_more, None


@chat.function("get_workforce_snapshot", "Build a read-only workforce snapshot grouped by returned department, location and job values.", action_type="read", chain_callable=True, data_model=WorkforceSnapshot, event="oracle-hcm-connector.workforce.snapshot")
async def get_workforce_snapshot(ctx, params: WorkforceSnapshotParams) -> ActionResult:
    """Imperal action handler for get workforce snapshot."""
    workers, has_more, error = await _worker_rows(ctx, params.connection_id, params, params.max_workers)
    if error: return error
    def groups(*keys: str) -> list[WorkforceGroup]:
        """Imperal action handler for groups."""
        counter = Counter(str(item.get(key) or "Unspecified") for item in workers for key in keys[:1])
        return [WorkforceGroup(id=name, title=name, count=count) for name, count in counter.most_common()]
    result = WorkforceSnapshot(scanned_workers=len(workers), has_more=has_more, departments=groups("DepartmentName", "Department"), locations=groups("LocationName", "Location"), jobs=groups("JobName", "Job"))
    return ActionResult.success(result, f"Workforce snapshot built from {len(workers)} visible worker(s).")


@chat.function("find_workforce_data_gaps", "Find missing values in explicitly requested non-sensitive worker fields; this does not modify HR data.", action_type="read", chain_callable=True, data_model=DataGapReport, event="oracle-hcm-connector.workforce.gaps_found")
async def find_workforce_data_gaps(ctx, params: DataGapReportParams) -> ActionResult:
    """Return non-sensitive missing-field findings without modifying Oracle data."""
    workers, _, error = await _worker_rows(ctx, params.connection_id, params, params.max_workers)
    if error: return error
    allowed = {"DepartmentName", "LocationName", "JobName", "ManagerName", "AssignmentStatusType", "BusinessUnitName", "LegalEmployerName"}
    fields = [field for field in params.fields_to_check if field in allowed] or ["DepartmentName", "LocationName", "JobName", "ManagerName"]
    findings = []
    for worker in workers:
        missing = [field for field in fields if not worker.get(field)]
        if missing:
            record = _record(worker)
            findings.append(DataGapFinding(id=record.id, title=record.title, detail=f"Missing: {', '.join(missing)}", worker_id=record.id, missing_fields=missing))
    result = DataGapReport(scanned_workers=len(workers), findings=findings)
    return ActionResult.success(result, f"Found {len(findings)} visible worker record(s) with requested data gaps.")


@chat.function("get_manager_span_of_control", "Calculate direct-report counts from caller-visible worker manager fields; read-only and limited to returned records.", action_type="read", chain_callable=True, data_model=GenericRecordList, event="oracle-hcm-connector.workforce.span_of_control")
async def get_manager_span_of_control(ctx, params: SpanOfControlParams) -> ActionResult:
    """Summarize visible direct-report counts by manager without HR writes."""
    workers, _, error = await _worker_rows(ctx, params.connection_id, params, params.max_workers)
    if error: return error
    counter = Counter(str(item.get("ManagerName") or item.get("ManagerPersonId") or "Unassigned") for item in workers)
    records = [GenericRecord(id=name, title=name, detail=f"{count} direct report(s)", data={"direct_reports": count}) for name, count in counter.most_common()]
    return ActionResult.success(GenericRecordList(records=records, count=len(records)), f"Calculated spans of control from {len(workers)} visible worker(s).")


@chat.function("get_upcoming_effective_changes", "List caller-visible worker records with an explicit future effective date within a chosen horizon; read-only.", action_type="read", chain_callable=True, data_model=GenericRecordList, event="oracle-hcm-connector.workforce.upcoming_effective_changes")
async def get_upcoming_effective_changes(ctx, params: UpcomingEffectiveChangesParams) -> ActionResult:
    """Return visible future-effective worker changes without changing Oracle data."""
    from datetime import date, timedelta

    workers, _, error = await _worker_rows(ctx, params.connection_id, params, params.max_workers)
    if error:
        return error
    today = date.today()
    latest = today + timedelta(days=params.days_ahead)
    records: list[GenericRecord] = []
    for worker in workers:
        raw_date = str(worker.get("EffectiveStartDate") or worker.get("EffectiveDate") or "")
        try:
            effective_date = date.fromisoformat(raw_date[:10])
        except ValueError:
            continue
        if today < effective_date <= latest:
            record = _record(worker)
            record.detail = f"Effective {effective_date.isoformat()}"
            records.append(record)
    records.sort(key=lambda item: item.detail)
    return ActionResult.success(
        GenericRecordList(records=records, count=len(records)),
        f"Found {len(records)} visible future-effective worker record(s) in the next {params.days_ahead} day(s).",
    )


@chat.function("audit_oracle_hcm_connection", "Run a read-only connection and resource-availability audit for an Oracle HCM tenant.", action_type="read", chain_callable=True, data_model=OracleHCMAudit, event="oracle-hcm-connector.connection.audited")
async def audit_oracle_hcm_connection(ctx, params: ConnectionIdParams) -> ActionResult:
    """Build a bounded read-only connection and resource-access health summary."""
    connection, error = await _require(ctx, params.connection_id)
    if error: return error
    visible = []
    for resource in ("workers", "departments", "locations", "jobs"):
        try:
            await oc.get(connection, resource, params={"limit": 1, "onlyData": True})
            visible.append(resource)
        except oc.OracleHCMAPIError:
            continue
    audit = OracleHCMAudit(healthy="workers" in visible, detail=("Worker access verified." if "workers" in visible else "Could not verify Worker access under this Oracle role."), visible_resources=visible)
    return ActionResult.success(audit, "Oracle HCM connection audit complete.")
