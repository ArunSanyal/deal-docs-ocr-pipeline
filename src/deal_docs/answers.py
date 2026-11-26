"""Reading the answer-key spreadsheet and reshaping it per deal."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

DEAL_ID_COLUMN = "Deal ID"
DOCUMENT_TYPE_COLUMN = "Document Type"
JOIN_SEPARATOR = " | "
MISSING_VALUE = "None"


def load_answer_key(path: Path, sheet: str | int = 0) -> pd.DataFrame:
    """Load the answer-key sheet and check that it has a ``Deal ID`` column."""
    if not path.is_file():
        raise FileNotFoundError(f"Answer key not found: {path}")
    df = pd.read_excel(path, sheet_name=sheet)
    if DEAL_ID_COLUMN not in df.columns:
        raise ValueError(f"Answer key {path} has no '{DEAL_ID_COLUMN}' column")
    return df


def format_value(value: object) -> str:
    """Render a cell as text; whole-number floats lose their trailing '.0'."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def join_unique(values: pd.Series) -> str:
    """Join the distinct non-empty values of a column, keeping first-seen order."""
    seen: list[str] = []
    for value in values.dropna():
        text = format_value(value)
        if text and text not in seen:
            seen.append(text)
    return JOIN_SEPARATOR.join(seen)


def extract_answer_fields(df: pd.DataFrame, fields: list[str]) -> dict[str, dict[str, str]]:
    """Collapse the rows for each deal into one value per requested field.

    When the documents of a deal disagree, all distinct values are kept and
    joined with ``" | "``; when a field is empty everywhere it becomes ``"None"``.
    """
    missing = [f for f in fields if f not in df.columns]
    if missing:
        raise KeyError(f"Fields not in answer key: {missing}")

    result: dict[str, dict[str, str]] = {}
    for deal_id, group in df.groupby(DEAL_ID_COLUMN, sort=True):
        result[format_value(deal_id)] = {
            field: join_unique(group[field]) or MISSING_VALUE for field in fields
        }
    return result


def write_answer_files(answers: dict[str, dict[str, str]], output_dir: Path) -> list[Path]:
    """Write one ``<deal_id>.txt`` file of ``field: value`` lines per deal."""
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for deal_id, fields in answers.items():
        path = output_dir / f"{deal_id}.txt"
        lines = [f"{field}: {value}" for field, value in fields.items()]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        written.append(path)
        log.info("Wrote %s", path)
    return written


def merge_answers(df: pd.DataFrame) -> pd.DataFrame:
    """Return one row per deal, joining differing values with ``" | "``.

    The per-document ``Document Type`` column is dropped (by name) because it
    has no meaning once rows are merged.
    """
    data = df.drop(columns=[DOCUMENT_TYPE_COLUMN], errors="ignore")
    merged = data.groupby(DEAL_ID_COLUMN, sort=True).agg(join_unique).reset_index()
    merged[DEAL_ID_COLUMN] = merged[DEAL_ID_COLUMN].map(format_value)
    return merged


def save_table(df: pd.DataFrame, path: Path) -> None:
    """Save a table as .xlsx or .csv, chosen by the file extension."""
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        df.to_excel(path, index=False)
    elif suffix == ".csv":
        df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")
    else:
        raise ValueError(f"Unsupported output format '{suffix}' (use .xlsx or .csv)")
    log.info("Wrote %s", path)
