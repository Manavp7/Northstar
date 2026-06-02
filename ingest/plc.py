"""PLC / line-controller connectors: OPC-UA and Modbus TCP. These expose line
state to the Brain (running / stopped + alarms) and feed the kill-switch."""
from __future__ import annotations

from ingest.base import ConnectorKind, SignalConnector, SignalSnapshot


class OPCUAConnector(SignalConnector):
    kind = ConnectorKind.opcua

    def _read_real(self) -> SignalSnapshot:  # pragma: no cover - real-mode only
        asyncua = self._require("asyncua", "asyncua")
        del asyncua
        raise NotImplementedError("connect to the OPC-UA endpoint + map node ids at install time")


class ModbusConnector(SignalConnector):
    kind = ConnectorKind.modbus

    def _read_real(self) -> SignalSnapshot:  # pragma: no cover - real-mode only
        pymodbus = self._require("pymodbus", "pymodbus")
        del pymodbus
        raise NotImplementedError("read holding/input registers + map to signals at install time")
