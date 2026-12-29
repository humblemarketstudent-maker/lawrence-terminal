import socket
import struct
import threading
import time

from fastapi.testclient import TestClient
from ib_async._pb.ManagedAccounts_pb2 import ManagedAccounts
from ib_async._pb.NextValidId_pb2 import NextValidId

from app import ibkr, ibkr_config
from app.main import app


def _frame(body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + body


def _proto_frame(canonical: int, message) -> bytes:
    return _frame(struct.pack(">I", canonical + 200) + message.SerializeToString())


class SilentTws:
    """Accept the IBKR handshake, then ignore every later request."""

    def __init__(self) -> None:
        self._sock = socket.socket()
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(1)
        self.port = self._sock.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        try:
            self._sock.close()
        except OSError:
            pass

    def _serve(self) -> None:
        self._sock.settimeout(0.5)
        while not self._stop.is_set():
            try:
                conn, _addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            threading.Thread(target=self._session, args=(conn,), daemon=True).start()

    def _session(self, conn: socket.socket) -> None:
        try:
            buf = b""
            while b"API\0" not in buf:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                buf += chunk
            conn.sendall(_frame(b"228\x0020261229 10:56:00 HKT\x00"))
            nxt = NextValidId()
            nxt.orderId = 1
            accounts = ManagedAccounts()
            accounts.accountsList = "DU123456"
            conn.sendall(_proto_frame(9, nxt))
            conn.sendall(_proto_frame(15, accounts))
            conn.settimeout(20)
            while not self._stop.is_set():
                try:
                    if not conn.recv(4096):
                        break
                except socket.timeout:
                    continue
        finally:
            conn.close()


def test_board_returns_blank_panels_when_tws_accepts_then_goes_silent(monkeypatch):
    server = SilentTws()
    cfg = ibkr_config.IbkrConfig(transport="tws", host="127.0.0.1", port=server.port, client_id=91)
    monkeypatch.setattr(ibkr_config, "current", lambda: cfg)
    ibkr.reset_status()
    client = TestClient(app)
    started = time.time()
    try:
        response = client.get("/api/board")
    finally:
        ibkr.reset_status()
        server.close()
    elapsed = time.time() - started
    assert response.status_code == 200
    payload = response.json()
    assert elapsed < 20
    assert payload["ibkr"].get("marketDataStatus") != "REALTIME"
    assert "LIVE" not in str(payload["ibkr"].get("detail") or "")
    assert len(payload["panels"]) == 8
    for panel in payload["panels"]:
        assert panel["quote"]["price"] is None
        assert panel["options"]["rows"] == []
        assert panel["underlying"]["conid"]


def test_ibkr_request_timeout_does_not_drop_a_live_session():
    ibkr.reset_status()

    def boom():
        raise TimeoutError("snapshot")

    try:
        ibkr._run_tws(boom, timeout=2)
    except TimeoutError:
        pass
    else:
        raise AssertionError("expected the request timeout to surface")
    assert ibkr._tws_skip_until == 0
    assert ibkr._tws_unanswered()


def test_chain_timeout_does_not_skip_later_expiry_requests():
    ibkr.reset_status()

    def boom():
        raise TimeoutError("chain")

    try:
        ibkr._run_tws(boom, timeout=2, soft=True)
    except TimeoutError:
        pass
    else:
        raise AssertionError("expected the chain timeout to surface")
    assert ibkr._tws_skip_until == 0
    assert not ibkr._tws_unanswered()


def test_busy_tws_worker_timeout_does_not_disconnect():
    ibkr.reset_status()

    def slow():
        time.sleep(1.2)
        return True

    worker = threading.Thread(target=lambda: ibkr._run_tws(slow, timeout=3))
    worker.start()
    deadline = time.time() + 1.0
    while not ibkr._tws_job_running() and time.time() < deadline:
        time.sleep(0.01)
    assert ibkr._tws_job_running()
    try:
        ibkr._run_tws(lambda: True, timeout=0.2)
    except TimeoutError:
        pass
    else:
        raise AssertionError("expected the busy worker probe to time out")
    worker.join()
    assert ibkr._tws_skip_until == 0
    assert not ibkr._tws_job_running()
