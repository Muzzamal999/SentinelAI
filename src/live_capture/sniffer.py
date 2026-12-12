"""Real packet capture (Phase 8) — an alternative to the Phase 3 replayer.
Captures TCP/UDP packets on a given interface, groups them into flows
(CICFlowMeter's definition), finalizes a flow on TCP FIN/RST or after an
idle timeout, extracts the same 47 features the model expects, and POSTs
each finished flow to the existing authenticated POST /flows/ingest — no
new backend endpoint.

No packet payload is ever read or stored — only lengths, timestamps, TCP
flags, and window sizes. See docs/phase_8_report.md for the full design
and the honest accuracy caveat (this reimplements CICFlowMeter's feature
logic from scratch; exact numeric parity with the training data isn't
guaranteed).

Needs root (raw socket capture). Run with:
  sudo .venv/bin/python -m src.live_capture.sniffer --interface wlp2s0
"""

import argparse
import threading
import time

import httpx
from scapy.all import IP, TCP, UDP
from scapy.sendrecv import AsyncSniffer

from src.api.deps import get_model_bundle
from src.live_capture.flow_state import Flow, TcpFlags, canonical_key
from src.utils.api_auth_client import login_and_get_token
from src.utils.config import load_config
from src.utils.logging_config import get_logger

logger = get_logger(__name__, log_file="sniffer.log")

TCP_PROTO = 6
UDP_PROTO = 17


class FlowManager:
    """Owns the in-memory table of in-progress flows and decides when one
    is finished. Not thread-safe by design — only the sniffer's own
    packet-handler thread and its own finalize-sweep timer touch it, and
    both run serialized via the same lock."""

    def __init__(self, flow_timeout_seconds: float, activity_timeout_seconds: float, on_finished):
        self._flows: dict[tuple, Flow] = {}
        self._flow_timeout = flow_timeout_seconds
        self._activity_timeout = activity_timeout_seconds
        self._on_finished = on_finished
        self._lock = threading.Lock()

    def handle_packet(self, packet) -> None:
        if IP not in packet:
            return
        ip_layer = packet[IP]

        if TCP in packet:
            proto, transport = TCP_PROTO, packet[TCP]
        elif UDP in packet:
            proto, transport = UDP_PROTO, packet[UDP]
        else:
            return

        src_ip, dst_ip = ip_layer.src, ip_layer.dst
        src_port, dst_port = int(transport.sport), int(transport.dport)
        key = canonical_key(src_ip, src_port, dst_ip, dst_port, proto)

        header_length = len(ip_layer) - len(transport.payload)
        payload_length = len(transport.payload)
        total_length = len(ip_layer)
        window = int(transport.window) if proto == TCP_PROTO else None

        flags = None
        if proto == TCP_PROTO:
            f = transport.flags
            flags = TcpFlags(
                fin="F" in f, syn="S" in f, rst="R" in f, psh="P" in f, ack="A" in f, urg="U" in f,
            )

        with self._lock:
            flow = self._flows.get(key)
            if flow is None:
                flow = Flow(
                    forward_src_ip=src_ip,
                    forward_src_port=src_port,
                    destination_port=dst_port,
                    protocol=proto,
                    activity_timeout_seconds=self._activity_timeout,
                )
                self._flows[key] = flow

            is_forward = flow.is_forward(src_ip, src_port)
            flow.add_packet(
                timestamp=float(packet.time),
                is_forward=is_forward,
                total_length=total_length,
                header_length=header_length,
                payload_length=payload_length,
                window=window,
                flags=flags,
            )

            if flow.is_finished_by_flags():
                del self._flows[key]
                flow.close_final_burst()
                self._on_finished(flow)

    def sweep_idle_flows(self) -> None:
        """Call periodically — finalizes any flow that's gone quiet for
        longer than flow_timeout_seconds."""
        now = time.time()
        with self._lock:
            stale_keys = [k for k, f in self._flows.items() if now - f.last_time > self._flow_timeout]
            for key in stale_keys:
                flow = self._flows.pop(key)
                flow.close_final_burst()
                self._on_finished(flow)


def run(interface: str, base_url: str = "http://127.0.0.1:8000") -> None:
    bundle = get_model_bundle()

    with httpx.Client(base_url=base_url, timeout=10.0) as client:
        token = login_and_get_token(client)
        client.headers["Authorization"] = f"Bearer {token}"

        def on_finished(flow: Flow) -> None:
            from src.live_capture.feature_extractor import extract_features

            features = extract_features(flow)
            missing = set(bundle.feature_columns) - set(features)
            if missing:
                logger.error("flow dropped — feature mismatch, missing %s", missing)
                return
            try:
                resp = client.post("/flows/ingest", json=features)
                resp.raise_for_status()
                result = resp.json()
                logger.info(
                    "dst_port=%s predicted=%s confidence=%.3f alert=%s",
                    flow.destination_port, result["predicted_label"], result["confidence"], result["alert_created"],
                )
            except httpx.HTTPError as exc:
                logger.error("failed to post flow: %s", exc)

        cfg = load_config()["live_capture"]
        manager = FlowManager(
            flow_timeout_seconds=float(cfg["flow_timeout_seconds"]),
            activity_timeout_seconds=float(cfg["activity_timeout_seconds"]),
            on_finished=on_finished,
        )

        stop_event = threading.Event()

        def sweep_loop() -> None:
            while not stop_event.is_set():
                time.sleep(5.0)
                manager.sweep_idle_flows()

        sweep_thread = threading.Thread(target=sweep_loop, daemon=True)
        sweep_thread.start()

        logger.info("capturing on %s (ip and (tcp or udp)) — Ctrl+C to stop", interface)
        sniffer = AsyncSniffer(
            iface=interface,
            filter="ip and (tcp or udp)",
            prn=manager.handle_packet,
            store=False,
        )
        sniffer.start()
        try:
            while sniffer.thread is not None and sniffer.thread.is_alive():
                time.sleep(1.0)
            logger.error(
                "capture thread exited unexpectedly — likely a permission error "
                "opening the raw socket. Run this with sudo."
            )
        except KeyboardInterrupt:
            logger.info("stopping capture")
        finally:
            try:
                sniffer.stop()
            except Exception:
                pass  # thread may have already died (e.g. the permission error above)
            stop_event.set()


def main() -> None:
    cfg = load_config()["live_capture"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interface", default=cfg["default_interface"])
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    run(args.interface, args.base_url)


if __name__ == "__main__":
    main()
