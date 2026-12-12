import pandas as pd

from src.data.data_loader import basic_info, discover_dataset_files, load_csv
from src.utils.config import get_path


def test_discover_dataset_files_finds_real_csvs():
    files = discover_dataset_files(get_path("dataset_raw"))
    assert len(files) == 8
    assert all(f.suffix == ".csv" for f in files)


def test_load_csv_strips_column_whitespace(tmp_path):
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text(" A , B \n1,2\n3,4\n")

    df = load_csv(csv_path, downcast=False)

    assert list(df.columns) == ["A", "B"]


def test_load_csv_downcasts_numeric_dtypes(tmp_path):
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text("A,B\n1,2.5\n3,4.5\n")

    df = load_csv(csv_path, downcast=True)

    assert df["A"].dtype == "int32"
    assert df["B"].dtype == "float32"


def test_basic_info_reports_shape_and_memory():
    df = pd.DataFrame({"A": [1, 2, 3], "Label": ["BENIGN", "BENIGN", "DDoS"]})

    info = basic_info(df)

    assert info["n_rows"] == 3
    assert info["n_columns"] == 2
    assert "memory_usage_mb" in info
