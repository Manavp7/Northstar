"""Data ingestion connectors (D2.7).

First-class adapters that pull real-world signals into the platform. Like the
model adapters, every connector has two backends chosen by ``NORTHSTAR_MODE``:

- **mock** : a deterministic frame/signal pump that runs on any laptop (the
  source libraries — OpenCV, opcua, pydicom, boto3, paramiko — are never
  imported), so the whole ingest path is demoable and testable without hardware.
- **real** : lazily imports the source client and connects to the live device.

Two connector families:
- ``FrameConnector``  : produces image frames (camera, DICOM, object batch) that
  flow straight into ``factory.curation.ingest_seed``.
- ``SignalConnector`` : produces machine signal snapshots (PLC) that give the
  Brain line-state context and drive the kill-switch.
"""
from __future__ import annotations

from ingest.base import (
    Connector,
    ConnectorError,
    ConnectorKind,
    ConnectorState,
    FrameConnector,
    IngestFrame,
    SignalConnector,
    SignalSnapshot,
)
from ingest.batch import S3BatchConnector, SFTPBatchConnector
from ingest.camera import GenICamConnector, RTSPCameraConnector
from ingest.dicom import DICOMConnector
from ingest.plc import ModbusConnector, OPCUAConnector
from ingest.registry import ConnectorRegistry, get_connector_registry

__all__ = [
    "Connector",
    "ConnectorError",
    "ConnectorKind",
    "ConnectorRegistry",
    "ConnectorState",
    "FrameConnector",
    "SignalConnector",
    "IngestFrame",
    "SignalSnapshot",
    "get_connector_registry",
    "RTSPCameraConnector",
    "GenICamConnector",
    "OPCUAConnector",
    "ModbusConnector",
    "DICOMConnector",
    "S3BatchConnector",
    "SFTPBatchConnector",
]
