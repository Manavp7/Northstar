"""In-memory connector registry, scoped per tenant. Seeded with one reference
connector per kind so the console + golden path have something to pull from on a
fresh laptop. Real deployments register site-specific connectors at install."""
from __future__ import annotations

import threading
from functools import lru_cache

from ingest.base import Connector, ConnectorError, ConnectorKind
from ingest.batch import S3BatchConnector, SFTPBatchConnector
from ingest.camera import GenICamConnector, RTSPCameraConnector
from ingest.dicom import DICOMConnector
from ingest.plc import ModbusConnector, OPCUAConnector

_KIND_CLASS = {
    ConnectorKind.rtsp: RTSPCameraConnector,
    ConnectorKind.genicam: GenICamConnector,
    ConnectorKind.opcua: OPCUAConnector,
    ConnectorKind.modbus: ModbusConnector,
    ConnectorKind.dicom: DICOMConnector,
    ConnectorKind.s3: S3BatchConnector,
    ConnectorKind.sftp: SFTPBatchConnector,
}

# Reference connectors seeded per tenant for demos.
_DEFAULTS = [
    ("cam-weld-01", ConnectorKind.rtsp, "rtsp://line-1/weld-cam-01"),
    ("mv-weld-02", ConnectorKind.genicam, "genicam://line-1/basler-ace-02"),
    ("plc-line-1", ConnectorKind.opcua, "opc.tcp://line-1-plc:4840"),
    ("batch-drop", ConnectorKind.s3, "s3://northstar/{tenant}/inbox"),
]


class ConnectorRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_tenant: dict[str, dict[str, Connector]] = {}

    def _seed(self, tenant_id: str) -> dict[str, Connector]:
        conns: dict[str, Connector] = {}
        for cid, kind, uri in _DEFAULTS:
            conns[cid] = _KIND_CLASS[kind](cid, tenant_id, uri.replace("{tenant}", tenant_id))
        return conns

    def register(
        self, tenant_id: str, connector_id: str, kind: ConnectorKind, uri: str, **opts
    ) -> Connector:
        cls = _KIND_CLASS.get(kind)
        if cls is None:
            raise ConnectorError(f"unknown connector kind: {kind}")
        conn = cls(connector_id, tenant_id, uri, options=opts or None)
        with self._lock:
            self._by_tenant.setdefault(tenant_id, self._seed(tenant_id))[connector_id] = conn
        return conn

    def list(self, tenant_id: str) -> list[Connector]:
        with self._lock:
            return list(self._by_tenant.setdefault(tenant_id, self._seed(tenant_id)).values())

    def get(self, tenant_id: str, connector_id: str) -> Connector:
        with self._lock:
            conns = self._by_tenant.setdefault(tenant_id, self._seed(tenant_id))
        if connector_id not in conns:
            raise ConnectorError(f"connector not found: {connector_id}")
        return conns[connector_id]


@lru_cache
def get_connector_registry() -> ConnectorRegistry:
    return ConnectorRegistry()
