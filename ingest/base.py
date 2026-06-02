"""Connector base classes + the two backends (mock|real) selected by mode."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from libs.config import Mode, get_settings
from libs.modeladapters.base import Backend, seeded_rng


class ConnectorKind(str, Enum):
    rtsp = "rtsp"          # IP / CCTV camera (RTSP)
    genicam = "genicam"    # machine-vision camera (GenICam/GigE Vision)
    opcua = "opcua"        # PLC / SCADA over OPC-UA
    modbus = "modbus"      # PLC over Modbus TCP
    dicom = "dicom"        # medical imaging (DICOM/PACS)
    s3 = "s3"              # object-store batch
    sftp = "sftp"          # SFTP batch drop


class ConnectorState(str, Enum):
    connected = "connected"
    disconnected = "disconnected"
    error = "error"


class ConnectorCategory(str, Enum):
    frame = "frame"        # produces image frames -> seed datasets
    signal = "signal"      # produces machine signal snapshots -> line context


class ConnectorError(RuntimeError):
    pass


class IngestFrame(BaseModel):
    """One captured frame, shaped to drop straight into ``ingest_seed``."""

    uri: str
    defect: bool = False
    classes: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)


class SignalSnapshot(BaseModel):
    """A point-in-time read of a PLC / line controller."""

    connector_id: str
    running: bool
    signals: dict[str, float] = Field(default_factory=dict)
    alarms: list[str] = Field(default_factory=list)


class Connector:
    """Base connector. Holds identity + the resolved backend. Mock backends are
    deterministic (seeded on the connector id) so tests + demos are stable."""

    kind: ConnectorKind
    category: ConnectorCategory

    def __init__(
        self,
        connector_id: str,
        tenant_id: str,
        uri: str,
        *,
        vertical: str = "weld-qc",
        backend: Backend | None = None,
        options: dict | None = None,
    ) -> None:
        self.connector_id = connector_id
        self.tenant_id = tenant_id
        self.uri = uri
        self.vertical = vertical
        self.options = options or {}
        if backend is not None:
            self.backend = backend
        else:
            self.backend = Backend.nim if get_settings().mode == Mode.real else Backend.mock

    # -- the real-backend client is imported lazily so mock never needs it -----
    def _require(self, module: str, pip_name: str | None = None):
        try:
            return __import__(module)
        except ImportError as e:  # pragma: no cover - real-mode only
            raise ConnectorError(
                f"{self.kind.value} connector needs '{pip_name or module}' "
                f"installed for real mode"
            ) from e

    def descriptor(self) -> dict:
        return {
            "connector_id": self.connector_id,
            "tenant_id": self.tenant_id,
            "kind": self.kind.value,
            "category": self.category.value,
            "uri": self.uri,
            "vertical": self.vertical,
            "backend": self.backend.value,
            "state": self.state().value,
        }

    def state(self) -> ConnectorState:
        # Mock connectors are always "connected"; real ones probe the source.
        if self.backend == Backend.mock:
            return ConnectorState.connected
        return self._probe()

    def _probe(self) -> ConnectorState:  # pragma: no cover - real-mode only
        return ConnectorState.disconnected


class FrameConnector(Connector):
    """A source of image frames (camera / DICOM / object batch)."""

    category = ConnectorCategory.frame
    # rough mock defect rate so curated seed sets have a realistic class balance
    _defect_rate: float = 0.3

    def pull(self, n: int) -> list[IngestFrame]:
        if self.backend == Backend.nim:
            return self._pull_real(n)
        frames: list[IngestFrame] = []
        for i in range(max(0, n)):
            rng = seeded_rng(self.connector_id, i)
            defect = float(rng.random()) < self._defect_rate
            cls = "defect" if defect else "nominal"
            frames.append(
                IngestFrame(
                    uri=f"mem://{self.kind.value}/{self.connector_id}/frame_{i:05d}.png",
                    defect=defect,
                    classes=[cls],
                    metadata={"connector": self.connector_id, "kind": self.kind.value, "seq": i},
                )
            )
        return frames

    def _pull_real(self, n: int) -> list[IngestFrame]:  # pragma: no cover - real-mode only
        raise ConnectorError(f"{self.kind.value}: real capture not configured")


class SignalConnector(Connector):
    """A source of machine signal snapshots (PLC / SCADA)."""

    category = ConnectorCategory.signal

    def read(self) -> SignalSnapshot:
        if self.backend == Backend.nim:
            return self._read_real()
        rng = seeded_rng(self.connector_id, "signal")
        running = bool(rng.integers(0, 10))  # ~90% running in mock
        return SignalSnapshot(
            connector_id=self.connector_id,
            running=running,
            signals={
                "line_speed_mpm": round(float(rng.uniform(0.8, 1.2)), 3),
                "torque_nm": round(float(rng.uniform(40, 60)), 2),
                "temp_c": round(float(rng.uniform(28, 42)), 2),
            },
            alarms=[] if running else ["line_stopped"],
        )

    def _read_real(self) -> SignalSnapshot:  # pragma: no cover - real-mode only
        raise ConnectorError(f"{self.kind.value}: real read not configured")
