"""Phase 8 tests — pure logic only (flow bookkeeping + feature extraction).
No real packet capture here (that needs root and a live interface); the
capture loop itself is exercised manually per docs/phase_8_report.md."""

import json

import pytest

from src.live_capture.feature_extractor import extract_features
from src.live_capture.flow_state import Flow, TcpFlags, canonical_key
from src.utils.config import PROJECT_ROOT


def test_canonical_key_is_direction_independent():
    forward = canonical_key("10.0.0.1", 5000, "93.184.216.34", 443, 6)
    reverse = canonical_key("93.184.216.34", 443, "10.0.0.1", 5000, 6)
    assert forward == reverse


def _new_flow(activity_timeout=1.0) -> Flow:
    return Flow(
        forward_src_ip="10.0.0.1",
        forward_src_port=5000,
        destination_port=443,
        protocol=6,
        activity_timeout_seconds=activity_timeout,
    )


def test_single_packet_flow_has_zero_duration_and_no_crash():
    flow = _new_flow()
    flow.add_packet(100.0, True, 60, 40, 20, 8192, TcpFlags(syn=True))
    flow.close_final_burst()

    features = extract_features(flow)
    assert features["Flow Duration"] == 0.0
    assert features["Flow Bytes/s"] == 0.0
    assert features["Total Fwd Packets"] == 1.0
    assert features["Init_Win_bytes_forward"] == 8192.0
    assert features["Init_Win_bytes_backward"] == -1.0  # never seen -> CICFlowMeter's "unknown" sentinel


def test_bidirectional_flow_separates_fwd_and_bwd():
    flow = _new_flow()
    flow.add_packet(0.0, True, 100, 40, 60, 8192, TcpFlags(syn=True))
    flow.add_packet(0.01, False, 200, 40, 160, 4096, TcpFlags(syn=True, ack=True))
    flow.add_packet(0.02, True, 50, 40, 10, None, TcpFlags(ack=True))
    flow.close_final_burst()

    features = extract_features(flow)
    assert features["Total Fwd Packets"] == 2.0
    assert features["Total Length of Fwd Packets"] == 150.0
    assert features["Bwd Packet Length Max"] == 200.0
    assert features["Bwd Packet Length Min"] == 200.0
    assert features["Down/Up Ratio"] == pytest.approx(0.5)  # 1 bwd / 2 fwd
    assert features["act_data_pkt_fwd"] == 2.0  # both fwd packets carried payload


def test_flag_counts_and_forward_only_psh_urg():
    flow = _new_flow()
    flow.add_packet(0.0, True, 60, 40, 20, 8192, TcpFlags(syn=True, psh=True, urg=True))
    flow.add_packet(0.1, False, 60, 40, 20, 4096, TcpFlags(ack=True))
    flow.add_packet(0.2, True, 60, 40, 0, None, TcpFlags(fin=True))
    flow.close_final_burst()

    features = extract_features(flow)
    assert features["PSH Flag Count"] == 1.0
    assert features["URG Flag Count"] == 1.0
    assert features["ACK Flag Count"] == 1.0
    assert features["FIN Flag Count"] == 1.0
    assert features["Fwd PSH Flags"] == 1.0
    assert features["Fwd URG Flags"] == 1.0
    assert flow.is_finished_by_flags() is True


def test_iat_statistics_match_known_gaps():
    flow = _new_flow()
    # forward packets 0.0, 0.1, 0.3s apart -> IATs (us): 100_000, 200_000
    flow.add_packet(0.0, True, 60, 40, 10, 8192, None)
    flow.add_packet(0.1, True, 60, 40, 10, None, None)
    flow.add_packet(0.3, True, 60, 40, 10, None, None)
    flow.close_final_burst()

    features = extract_features(flow)
    assert features["Fwd IAT Mean"] == pytest.approx(150_000.0)
    assert features["Fwd IAT Min"] == pytest.approx(100_000.0)
    assert features["Flow IAT Mean"] == pytest.approx(150_000.0)  # only fwd packets exist here


def test_active_idle_burst_segmentation():
    flow = _new_flow(activity_timeout=1.0)
    # burst 1: t=0, 0.1, 0.2 (active span 0.2s) -> gap of 2s (> timeout) -> idle
    # burst 2: t=2.2 (active span 0s, single packet)
    flow.add_packet(0.0, True, 60, 40, 10, 8192, None)
    flow.add_packet(0.1, True, 60, 40, 10, None, None)
    flow.add_packet(0.2, True, 60, 40, 10, None, None)
    flow.add_packet(2.2, True, 60, 40, 10, None, None)
    flow.close_final_burst()

    features = extract_features(flow)
    assert features["Active Max"] == pytest.approx(0.2 * 1_000_000)
    assert features["Idle Std"] >= 0.0
    assert len(flow.idle_durations) == 1
    assert flow.idle_durations[0] == pytest.approx(2.0)


def test_extract_features_matches_model_metadata_feature_set():
    flow = _new_flow()
    flow.add_packet(0.0, True, 100, 40, 50, 8192, TcpFlags(syn=True))
    flow.close_final_burst()
    features = extract_features(flow)

    meta = json.loads((PROJECT_ROOT / "artifacts/models/model_metadata.json").read_text())
    assert set(features.keys()) == set(meta["feature_columns"])
