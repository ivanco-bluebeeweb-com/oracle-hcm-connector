"""Typed parameters and safe response entities for Oracle Fusion Cloud HCM."""
from __future__ import annotations

from typing import Any

from imperal_sdk import sdl
from pydantic import BaseModel, Field


class NoParams(BaseModel):
    pass


class ConnectOracleHCMParams(BaseModel):
    base_url: str = Field(..., description="HTTPS Oracle Fusion tenant URL, e.g. https://example.fa.us2.oraclecloud.com.")
    auth_mode: str = Field("basic", description="Authentication mode: basic or bearer.")
    username: str = Field("", description="Oracle integration username for Basic authentication.")
    password: str = Field("", description="Oracle integration password for Basic authentication.")
    bearer_token: str = Field("", description="Ready-issued OAuth 2.0 bearer token when auth_mode is bearer.")
    label: str = Field("", description="Optional friendly connection name, e.g. Production HR.")


class ConnectionIdParams(BaseModel):
    connection_id: str = Field("", description="Connection id from list_connections; empty selects the first connection.")


class ListParams(ConnectionIdParams):
    limit: int = Field(50, ge=1, le=200, description="Maximum rows to return (1-200).")
    offset: int = Field(0, ge=0, description="Oracle REST collection offset.")
    q: str = Field("", description="Optional Oracle REST q filter expression.")
    fields: str = Field("", description="Optional comma-separated Oracle fields projection.")
    only_data: bool = Field(False, description="Ask Oracle to omit navigation links where supported.")


class GetParams(ConnectionIdParams):
    resource_id: str = Field(..., description="Oracle HCM resource identifier.")
    fields: str = Field("", description="Optional comma-separated field projection.")
    effective_date: str = Field("", description="Optional effective date as YYYY-MM-DD for effective-dated resources.")


class WorkerListParams(ListParams):
    name_or_number: str = Field("", description="Optional worker search text; combined with q only when q is empty.")


class CreateWorkerParams(ConnectionIdParams):
    fields: dict[str, Any] = Field(default_factory=dict, description="Oracle Workers payload using fields authorized/configured in this tenant.")
    effective_date: str = Field("", description="Effective date YYYY-MM-DD where Oracle requires it.")


class UpdateWorkerParams(GetParams):
    fields: dict[str, Any] = Field(default_factory=dict, description="Only Worker fields to change, using Oracle's tenant-specific payload schema.")


class WorkerChildListParams(ListParams):
    worker_id: str = Field(..., description="Worker unique id.")
    child_resource: str = Field(..., description="Allowed child collection: workRelationships, assignments, names, emails, phones or addresses.")
    effective_date: str = Field("", description="Optional effective date YYYY-MM-DD.")


class ResourceListParams(ListParams):
    resource: str = Field(..., description="Allowed Oracle HCM collection name, e.g. departments or locations.")


class ResourceGetParams(GetParams):
    resource: str = Field(..., description="Allowed Oracle HCM collection name.")


class ResourceCreateParams(ConnectionIdParams):
    resource: str = Field(..., description="Allowed write-enabled Oracle HCM collection name.")
    fields: dict[str, Any] = Field(default_factory=dict, description="Oracle payload with tenant-authorized fields.")
    effective_date: str = Field("", description="Effective date YYYY-MM-DD where Oracle requires it.")


class ResourceUpdateParams(ResourceGetParams):
    fields: dict[str, Any] = Field(default_factory=dict, description="Only fields to change using Oracle's resource payload schema.")


class WorkforceSnapshotParams(ListParams):
    max_workers: int = Field(200, ge=1, le=1000, description="Maximum visible workers to scan for this read-only snapshot.")


class DataGapReportParams(ListParams):
    fields_to_check: list[str] = Field(default_factory=lambda: ["DepartmentName", "LocationName", "JobName", "ManagerName"], description="Non-sensitive fields to scan for missing values.")
    max_workers: int = Field(200, ge=1, le=1000, description="Maximum visible workers to scan.")


class SpanOfControlParams(ListParams):
    max_workers: int = Field(500, ge=1, le=1000, description="Maximum visible workers to scan.")


class UpcomingEffectiveChangesParams(ListParams):
    days_ahead: int = Field(30, ge=1, le=365, description="Look ahead this many calendar days for caller-visible effective-dated worker records.")
    max_workers: int = Field(200, ge=1, le=1000, description="Maximum visible workers to scan.")


class ProviderConnection(sdl.Entity):
    id: str = ""
    title: str = ""
    connected: bool = False
    detail: str = ""
    base_url: str = ""
    auth_mode: str = ""


class GenericRecord(sdl.Entity):
    id: str = ""
    title: str = ""
    detail: str = ""
    data: dict[str, Any] = Field(default_factory=dict)


class GenericRecordList(sdl.Entity):
    id: str = ""
    title: str = ""
    records: list[GenericRecord] = Field(default_factory=list)
    count: int = 0
    has_more: bool = False
    offset: int = 0


class WorkforceGroup(sdl.Entity):
    id: str = ""
    title: str = ""
    count: int = 0


class WorkforceSnapshot(sdl.Entity):
    id: str = "workforce_snapshot"
    title: str = "Workforce snapshot"
    scanned_workers: int = 0
    has_more: bool = False
    departments: list[WorkforceGroup] = Field(default_factory=list)
    locations: list[WorkforceGroup] = Field(default_factory=list)
    jobs: list[WorkforceGroup] = Field(default_factory=list)


class DataGapFinding(sdl.Entity):
    id: str = ""
    title: str = ""
    detail: str = ""
    worker_id: str = ""
    missing_fields: list[str] = Field(default_factory=list)


class DataGapReport(sdl.Entity):
    id: str = "data_gap_report"
    title: str = "Workforce data-gap report"
    scanned_workers: int = 0
    findings: list[DataGapFinding] = Field(default_factory=list)


class OracleHCMAudit(sdl.Entity):
    id: str = "oracle_hcm_audit"
    title: str = "Oracle HCM connection audit"
    healthy: bool = False
    detail: str = ""
    visible_resources: list[str] = Field(default_factory=list)
