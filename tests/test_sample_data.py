"""The synthetic sample deal, its generator and the expected outputs agree byte for byte."""

import importlib.util
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from deal_docs import answers, ocr
from deal_docs.config import load_field_set

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "sample_data"
EXPECTED = SAMPLE / "expected_output"
HAS_POPPLER = bool(shutil.which("pdftoppm") or ocr.poppler_path_from_env())
ANSWER_KEY_COLUMNS = 56
ANSWER_KEY_ROWS = 4


def _load_generator():
    path = ROOT / "tools" / "make_sample_deal.py"
    spec = importlib.util.spec_from_file_location("make_sample_deal", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gen = _load_generator()


def test_ocr_reference_is_the_generator_source_text():
    expected = (EXPECTED / "ocr_text" / f"{gen.DEAL_ID}.txt").read_bytes()
    assert expected == gen.ideal_ocr_text().encode("utf-8")


def test_sample_pdfs_match_the_generator():
    deal_dir = SAMPLE / "deals" / gen.DEAL_ID
    assert sorted(p.name for p in deal_dir.iterdir()) == sorted(gen.DOCUMENTS)


@pytest.mark.skipif(not HAS_POPPLER, reason="Poppler not installed")
def test_perfect_model_reproduces_ocr_reference_byte_for_byte(tmp_path):
    """A fake model that returns each page's source text yields exactly the reference file."""
    page_texts = [text for name in sorted(gen.DOCUMENTS) for text in gen.DOCUMENTS[name]]

    class PerfectLLM:
        def __init__(self):
            self.calls = 0

        def invoke(self, _messages):
            self.calls += 1
            return SimpleNamespace(content=page_texts[self.calls - 1])

    llm = PerfectLLM()
    out = ocr.process_deal_folder(
        SAMPLE / "deals" / gen.DEAL_ID, tmp_path, llm, dpi=30,
        poppler_path=ocr.poppler_path_from_env(),
    )
    assert llm.calls == len(page_texts)
    assert out.read_bytes() == (EXPECTED / "ocr_text" / f"{gen.DEAL_ID}.txt").read_bytes()


def test_answer_key_shape():
    df = answers.load_answer_key(SAMPLE / "answer_key.xlsx")
    assert df.shape == (ANSWER_KEY_ROWS, ANSWER_KEY_COLUMNS)
    assert list(df.columns) == gen.HEADERS


def test_answer_fields_match_expected_bytes(tmp_path):
    df = answers.load_answer_key(SAMPLE / "answer_key.xlsx")
    fields = load_field_set(ROOT / "config" / "fields.yaml", "closing_and_economics")
    answers.write_answer_files(answers.extract_answer_fields(df, fields), tmp_path)
    name = f"{gen.DEAL_ID}.txt"
    assert (tmp_path / name).read_bytes() == (EXPECTED / "answer_fields" / name).read_bytes()


def test_merged_answers_match_expected_bytes(tmp_path):
    df = answers.load_answer_key(SAMPLE / "answer_key.xlsx")
    out = tmp_path / "merged_answers.csv"
    answers.save_table(answers.merge_answers(df), out)
    assert out.read_bytes() == (EXPECTED / "merged_answers.csv").read_bytes()
    assert b"\r\n" not in out.read_bytes()


@pytest.mark.parametrize("field_set", ["closing_and_economics", "valuation_and_round",
                                       "liquidation_preference", "qualified_ipo",
                                       "counsel_and_address"])
def test_every_field_set_matches_answer_key_headers(field_set):
    df = answers.load_answer_key(SAMPLE / "answer_key.xlsx")
    fields = load_field_set(ROOT / "config" / "fields.yaml", field_set)
    assert [f for f in fields if f not in df.columns] == []
