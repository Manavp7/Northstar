"""Medical imaging connector: DICOM / PACS. Frames carry the study metadata a
later medical vertical needs (modality, study UID)."""
from __future__ import annotations

from ingest.base import ConnectorKind, FrameConnector, IngestFrame


class DICOMConnector(FrameConnector):
    kind = ConnectorKind.dicom
    _defect_rate = 0.25

    def pull(self, n: int):  # add modality metadata on top of the base frames
        frames = super().pull(n)
        for f in frames:
            f.metadata.setdefault("modality", self.options.get("modality", "XR"))
            f.metadata.setdefault("study_uid", f"1.2.840.{abs(hash(f.uri)) % 10_000_000}")
        return frames

    def _pull_real(self, n: int) -> list[IngestFrame]:  # pragma: no cover - real-mode only
        pydicom = self._require("pydicom", "pydicom")
        del pydicom
        raise NotImplementedError("C-FIND/C-MOVE against the PACS or read a DICOMDIR at install time")
