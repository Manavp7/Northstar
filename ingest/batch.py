"""Batch connectors: pull a drop of files from S3-compatible object storage or
an SFTP server (the offline ingest path)."""
from __future__ import annotations

from ingest.base import ConnectorKind, FrameConnector, IngestFrame


class S3BatchConnector(FrameConnector):
    kind = ConnectorKind.s3

    def _pull_real(self, n: int) -> list[IngestFrame]:  # pragma: no cover - real-mode only
        boto3 = self._require("boto3", "boto3")
        del boto3
        raise NotImplementedError("list + fetch objects under the configured prefix at install time")


class SFTPBatchConnector(FrameConnector):
    kind = ConnectorKind.sftp

    def _pull_real(self, n: int) -> list[IngestFrame]:  # pragma: no cover - real-mode only
        paramiko = self._require("paramiko", "paramiko")
        del paramiko
        raise NotImplementedError("open an SFTP session + walk the drop directory at install time")
