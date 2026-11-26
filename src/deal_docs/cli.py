"""Command-line interface: ``python -m deal_docs <command> ...``."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

from deal_docs import answers, ocr
from deal_docs.config import ConfigError, load_field_set

log = logging.getLogger("deal_docs")


def _sheet(value: str) -> str | int:
    """Accept a sheet name or a 0-based sheet index."""
    return int(value) if value.isdigit() else value


def cmd_pdf_to_text(args: argparse.Namespace) -> None:
    """OCR deal PDFs into one text file per deal."""
    load_dotenv(args.env_file)
    llm = ocr.build_vision_llm(ocr.LlmSettings.from_env())
    poppler = ocr.poppler_path_from_env()
    if args.deal:
        ocr.process_deal_folder(args.input / args.deal, args.output, llm, args.dpi, poppler)
    else:
        ocr.process_all_deals(args.input, args.output, llm, args.dpi, poppler)


def cmd_extract_answer_fields(args: argparse.Namespace) -> None:
    """Write the selected answer-key fields to one text file per deal."""
    fields = load_field_set(args.config, args.field_set)
    df = answers.load_answer_key(args.answer_key, _sheet(args.sheet))
    written = answers.write_answer_files(answers.extract_answer_fields(df, fields), args.output)
    log.info("Wrote %d file(s) to %s", len(written), args.output)


def cmd_merge_answers(args: argparse.Namespace) -> None:
    """Merge the answer key into one row per deal."""
    df = answers.load_answer_key(args.answer_key, _sheet(args.sheet))
    answers.save_table(answers.merge_answers(df), args.output)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser with its three sub-commands."""
    parser = argparse.ArgumentParser(prog="deal-docs", description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("pdf-to-text", help="OCR deal PDFs with a vision LLM")
    p.add_argument(
        "--input", type=Path, required=True, help="folder with one sub-folder per Deal ID"
    )
    p.add_argument("--output", type=Path, required=True, help="folder for <deal_id>.txt files")
    p.add_argument("--deal", help="only process this Deal ID sub-folder")
    p.add_argument(
        "--dpi", type=int, default=ocr.DEFAULT_DPI, help="render resolution (default 300)"
    )
    p.add_argument(
        "--env-file", type=Path, default=Path(".env"), help="dotenv file (default .env)"
    )
    p.set_defaults(func=cmd_pdf_to_text)

    p = sub.add_parser("extract-answer-fields", help="per-deal text files of chosen answer fields")
    p.add_argument("--answer-key", type=Path, required=True, help="answer-key .xlsx")
    p.add_argument("--sheet", default="0", help="sheet name or 0-based index (default 0)")
    p.add_argument(
        "--config",
        type=Path,
        default=None,
        help="field-set YAML (default: config/fields.yaml in the current folder or project root)",
    )
    p.add_argument(
        "--field-set", help="name of a field set in the config (default: config's default)"
    )
    p.add_argument("--output", type=Path, required=True, help="folder for <deal_id>.txt files")
    p.set_defaults(func=cmd_extract_answer_fields)

    p = sub.add_parser("merge-answers", help="one row per deal, differing values joined with ' | '")
    p.add_argument("--answer-key", type=Path, required=True, help="answer-key .xlsx")
    p.add_argument("--sheet", default="0", help="sheet name or 0-based index (default 0)")
    p.add_argument("--output", type=Path, required=True, help="output .xlsx or .csv")
    p.set_defaults(func=cmd_merge_answers)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns a process exit code."""
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )
    try:
        args.func(args)
    except (ConfigError, ocr.OcrError, FileNotFoundError, KeyError, ValueError) as exc:
        log.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
