"""CIC-IDS2017's CICFlowMeter output is already heavily feature-engineered
(78 flow-level statistics). This module adds a small number of ratio features
that are not already present verbatim, guarding against divide-by-zero."""

import numpy as np
import pandas as pd


def add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    total_packets = df["Total Fwd Packets"] + df["Total Backward Packets"]
    total_bytes = df["Total Length of Fwd Packets"] + df["Total Length of Bwd Packets"]

    df["Bytes_Per_Packet"] = np.where(total_packets > 0, total_bytes / total_packets, 0.0)
    df["Fwd_Bwd_Packet_Ratio"] = np.where(
        df["Total Backward Packets"] > 0,
        df["Total Fwd Packets"] / df["Total Backward Packets"],
        0.0,
    )

    return df
