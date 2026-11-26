import numpy as np
import pandas as pd
import pytest

from deal_docs import answers


@pytest.fixture
def df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Document Type": ["COI", "SPA", "COI"],
            "Deal ID": [1, 1, 2],
            "Price": [100.0, 100.0, 2.5],
            "Type": ["Broad", "Narrow", np.nan],
            "Empty": [np.nan, np.nan, np.nan],
        }
    )


def test_format_value_drops_trailing_zero():
    assert answers.format_value(9350000.0) == "9350000"
    assert answers.format_value(2.5) == "2.5"
    assert answers.format_value(" yes ") == "yes"


def test_join_unique_keeps_order_and_skips_blanks():
    assert answers.join_unique(pd.Series(["b", None, "a", "b", ""])) == "b | a"


def test_extract_joins_disagreeing_values_and_marks_missing(df):
    result = answers.extract_answer_fields(df, ["Price", "Type", "Empty"])
    assert result["1"] == {"Price": "100", "Type": "Broad | Narrow", "Empty": "None"}
    assert result["2"] == {"Price": "2.5", "Type": "None", "Empty": "None"}


def test_extract_unknown_field_raises(df):
    with pytest.raises(KeyError, match="Nope"):
        answers.extract_answer_fields(df, ["Nope"])


def test_merge_drops_document_type_by_name(df):
    merged = answers.merge_answers(df)
    assert list(merged.columns) == ["Deal ID", "Price", "Type", "Empty"]
    assert merged.loc[merged["Deal ID"] == "1", "Type"].item() == "Broad | Narrow"


def test_write_answer_files_is_utf8_with_lf(tmp_path):
    out = answers.write_answer_files({"7": {"“Quoted” field": "x", "b": "y"}}, tmp_path)
    assert out[0].read_bytes() == "“Quoted” field: x\nb: y\n".encode()


def test_csv_uses_lf_line_endings(tmp_path, df):
    out = tmp_path / "m.csv"
    answers.save_table(answers.merge_answers(df), out)
    assert b"\r\n" not in out.read_bytes()
