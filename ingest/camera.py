"""Camera connectors: RTSP (IP/CCTV) and GenICam (machine-vision/GigE)."""
from __future__ import annotations

from ingest.base import ConnectorKind, FrameConnector, IngestFrame


class RTSPCameraConnector(FrameConnector):
    kind = ConnectorKind.rtsp

    def _pull_real(self, n: int) -> list[IngestFrame]:  # pragma: no cover - real-mode only
        cv2 = self._require("cv2", "opencv-python")
        cap = cv2.VideoCapture(self.uri)
        try:
            frames: list[IngestFrame] = []
            for i in range(max(0, n)):
                ok, _frame = cap.read()
                if not ok:
                    break
                # A real deployment would persist the frame to the object store
                # and (optionally) pre-screen it; left to the appliance wiring.
                frames.append(
                    IngestFrame(
                        uri=f"{self.uri}#frame={i}",
                        metadata={"connector": self.connector_id, "kind": self.kind.value, "seq": i},
                    )
                )
            return frames
        finally:
            cap.release()


class GenICamConnector(FrameConnector):
    kind = ConnectorKind.genicam

    def _pull_real(self, n: int) -> list[IngestFrame]:  # pragma: no cover - real-mode only
        harvesters = self._require("harvesters", "harvesters")  # GenICam/GenTL
        del harvesters
        raise NotImplementedError("wire to the site's GenTL producer (.cti) at install time")
