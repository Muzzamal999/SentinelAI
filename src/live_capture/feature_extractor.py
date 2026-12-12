"""Flow accumulator -> the exact 47 feature names/order the model expects
(artifacts/models/model_metadata.json: feature_columns), computed in the
same units already confirmed in the training data (durations/IATs in
microseconds — see docs/system_specification.md section 7). This is the
one place that has to match CICFlowMeter's semantics; see
docs/phase_8_report.md for the honesty caveat about exact numeric parity."""

import numpy as np

from src.live_capture.flow_state import Flow

MICROSECONDS = 1_000_000


def _mean(values: list[float]) -> float:
    return float(np.mean(values)) if values else 0.0


def _std(values: list[float]) -> float:
    return float(np.std(values)) if len(values) > 1 else 0.0


def _max(values: list[float]) -> float:
    return float(np.max(values)) if values else 0.0


def _min(values: list[float]) -> float:
    return float(np.min(values)) if values else 0.0


def _iats_us(timestamps: list[float]) -> list[float]:
    """Inter-arrival times, in microseconds, from a list of packet
    timestamps (seconds, not necessarily sorted by direction — caller
    passes the right subset)."""
    if len(timestamps) < 2:
        return []
    ordered = sorted(timestamps)
    return [(b - a) * MICROSECONDS for a, b in zip(ordered, ordered[1:])]


def extract_features(flow: Flow) -> dict[str, float]:
    duration_s = max(flow.last_time - flow.start_time, 0.0)
    duration_us = duration_s * MICROSECONDS

    all_lengths = flow.fwd_lengths + flow.bwd_lengths
    total_packets = len(all_lengths)

    flow_iats = _iats_us(flow.all_timestamps)
    fwd_iats = _iats_us(flow.fwd_timestamps)
    bwd_iats = _iats_us(flow.bwd_timestamps)

    active_us = [d * MICROSECONDS for d in flow.active_durations]
    idle_us = [d * MICROSECONDS for d in flow.idle_durations]

    return {
        "Destination Port": float(flow.destination_port),
        "Flow Duration": duration_us,
        "Total Fwd Packets": float(len(flow.fwd_lengths)),
        "Total Length of Fwd Packets": float(sum(flow.fwd_lengths)),
        "Fwd Packet Length Max": _max(flow.fwd_lengths),
        "Fwd Packet Length Min": _min(flow.fwd_lengths),
        "Fwd Packet Length Mean": _mean(flow.fwd_lengths),
        "Bwd Packet Length Max": _max(flow.bwd_lengths),
        "Bwd Packet Length Min": _min(flow.bwd_lengths),
        "Flow Bytes/s": (sum(all_lengths) / duration_s) if duration_s > 0 else 0.0,
        "Flow Packets/s": (total_packets / duration_s) if duration_s > 0 else 0.0,
        "Flow IAT Mean": _mean(flow_iats),
        "Flow IAT Std": _std(flow_iats),
        "Flow IAT Max": _max(flow_iats),
        "Flow IAT Min": _min(flow_iats),
        "Fwd IAT Mean": _mean(fwd_iats),
        "Fwd IAT Std": _std(fwd_iats),
        "Fwd IAT Min": _min(fwd_iats),
        "Bwd IAT Total": float(sum(bwd_iats)),
        "Bwd IAT Mean": _mean(bwd_iats),
        "Bwd IAT Std": _std(bwd_iats),
        "Bwd IAT Max": _max(bwd_iats),
        "Bwd IAT Min": _min(bwd_iats),
        "Fwd PSH Flags": float(flow.fwd_psh_count),
        "Fwd URG Flags": float(flow.fwd_urg_count),
        "Fwd Header Length": float(sum(flow.fwd_header_bytes)),
        "Bwd Header Length": float(sum(flow.bwd_header_bytes)),
        "Bwd Packets/s": (len(flow.bwd_lengths) / duration_s) if duration_s > 0 else 0.0,
        "Min Packet Length": _min(all_lengths),
        "Max Packet Length": _max(all_lengths),
        "Packet Length Mean": _mean(all_lengths),
        "Packet Length Variance": float(np.var(all_lengths)) if len(all_lengths) > 1 else 0.0,
        "FIN Flag Count": float(flow.fin_count),
        "RST Flag Count": float(flow.rst_count),
        "PSH Flag Count": float(flow.psh_count),
        "ACK Flag Count": float(flow.ack_count),
        "URG Flag Count": float(flow.urg_count),
        "Down/Up Ratio": (len(flow.bwd_lengths) / len(flow.fwd_lengths)) if flow.fwd_lengths else 0.0,
        "Init_Win_bytes_forward": float(flow.init_win_fwd),
        "Init_Win_bytes_backward": float(flow.init_win_bwd),
        "act_data_pkt_fwd": float(flow.fwd_payload_packets),
        "min_seg_size_forward": _min(flow.fwd_header_bytes),
        "Active Mean": _mean(active_us),
        "Active Std": _std(active_us),
        "Active Max": _max(active_us),
        "Active Min": _min(active_us),
        "Idle Std": _std(idle_us),
    }
