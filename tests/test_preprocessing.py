import numpy as np
import pandas as pd
import pytest

from src.data.data_validator import (
    check_constant_columns,
    check_duplicates,
    check_infinite,
    check_missing,
)
from src.preprocessing.cleaner import (
    clean_dataframe,
    drop_constant_columns,
    handle_infinite_values,
    normalize_label,
)
from src.preprocessing.feature_selector import drop_highly_correlated, select_numeric_features
from src.preprocessing.label_encoder import encode_labels, to_binary_labels


def _raw_sample() -> pd.DataFrame:
    return pd.DataFrame({
        " Flow Duration ": [1.0, 2.0, 2.0, np.inf, 5.0],
        "Const Col": [1, 1, 1, 1, 1],
        "Label": ["BENIGN", "BENIGN", "BENIGN", "Web Attack � XSS", "DDoS"],
    })


def test_normalize_label_fixes_mojibake():
    assert normalize_label("Web Attack � Brute Force") == "Web Attack Brute Force"
    assert normalize_label("BENIGN") == "BENIGN"
    assert normalize_label("  DDoS  ") == "DDoS"


def test_handle_infinite_values_converts_inf_to_nan():
    df = pd.DataFrame({"x": [1.0, np.inf, -np.inf, 2.0]})
    result = handle_infinite_values(df)
    assert result["x"].isna().sum() == 2


def test_drop_constant_columns_removes_single_value_columns():
    df = pd.DataFrame({"const": [1, 1, 1], "varies": [1, 2, 3]})
    result, dropped = drop_constant_columns(df)
    assert dropped == ["const"]
    assert "const" not in result.columns
    assert "varies" in result.columns


def test_clean_dataframe_end_to_end():
    df = _raw_sample()
    cleaned = clean_dataframe(df, label_col="Label")

    assert "Flow Duration" in cleaned.columns  # whitespace stripped
    assert "Const Col" not in cleaned.columns  # constant column dropped
    assert "Web Attack XSS" in cleaned["Label"].values  # mojibake fixed
    assert cleaned["Flow Duration"].isna().sum() == 0  # inf imputed, no NaN left


def test_clean_dataframe_requires_label_column():
    df = pd.DataFrame({"x": [1, 2, 3]})
    with pytest.raises(ValueError):
        clean_dataframe(df, label_col="Label")


def test_data_validator_checks_on_dirty_frame():
    df = pd.DataFrame({
        "x": [1.0, np.inf, np.nan, 1.0],
        "const": [0, 0, 0, 0],
    })
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)  # introduce a duplicate row

    assert check_missing(df) == {"x": 1}
    assert check_infinite(df) == {"x": 1}
    assert check_constant_columns(df) == ["const"]
    assert check_duplicates(df) >= 1


def test_select_numeric_features_excludes_label():
    df = pd.DataFrame({"a": [1, 2], "b": [1.0, 2.0], "Label": ["x", "y"]})
    assert select_numeric_features(df, exclude=["Label"]) == ["a", "b"]


def test_drop_highly_correlated_keeps_one_of_each_pair():
    base = np.array([1, 2, 3, 4, 5], dtype=float)
    df = pd.DataFrame({"a": base, "b": base * 2.0, "c": [5, 3, 1, 4, 2]})
    kept, dropped = drop_highly_correlated(df, ["a", "b", "c"], threshold=0.95)
    assert "a" in kept
    assert "b" in dropped
    assert "c" in kept


def test_encode_labels_round_trip():
    y = pd.Series(["BENIGN", "DDoS", "BENIGN", "PortScan"])
    y_encoded, encoder = encode_labels(y)
    assert set(y_encoded.unique()) == {0, 1, 2}
    assert list(encoder.inverse_transform(y_encoded)) == list(y)


def test_to_binary_labels_collapses_attacks():
    y = pd.Series(["BENIGN", "DDoS", "PortScan", "BENIGN"])
    binary = to_binary_labels(y)
    assert list(binary) == [0, 1, 1, 0]
