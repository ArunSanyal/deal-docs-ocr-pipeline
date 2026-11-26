# deal-docs

Turn scanned venture-financing deal documents (Certificate of Incorporation, Stock Purchase Agreement, Term Sheet, Voting Agreement) into plain text with a vision LLM, and reshape a hand-labelled answer key into one record per deal.

## Why it exists

To test or train an LLM at pulling fields out of legal documents (valuation, liquidation preference, closing dates and so on), you need two things for every deal:

1. **Input**: the full text of the deal's PDFs. Many of them are scans, so this tool reads each page as an image instead of pulling out embedded text.
2. **Target**: the correct values of the fields, in a format that's easy to compare against.

The answer key has one row per *document*, and the documents sometimes disagree. This tool collapses those rows into one value per *deal*. When documents disagree, every distinct value is kept, joined with ` | `.

## Flow

```
 sample_data/deals/<deal_id>/*.pdf
        │  pdf2image (Poppler) – one page at a time, 300 DPI, grayscale PNG
        ▼
 base64 page image ──► vision LLM (OpenAI-compatible, e.g. via LiteLLM)
        │                 "return only the text on this page"
        ▼
 output/ocr_text/<deal_id>.txt          (PDF File Name / File Name / Page Number headers)

 answer_key.xlsx (one row per document)
        ├─ extract-answer-fields + config/fields.yaml ─► output/answer_fields/<deal_id>.txt
        └─ merge-answers ─────────────────────────────► output/merged_answers.xlsx|csv
```

All text outputs are UTF-8 with `\n` line endings on every OS, so they compare byte for byte.

## Setup

Requires Python 3.10 or newer. Tested on 3.12.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt   # pinned runtime + test/dev versions
pip install -e .                  # makes the `deal-docs` command available
cp .env.example .env              # then fill in your own key / endpoint
```

(`pip install -e ".[dev]"` installs the same packages with looser version ranges.)

**Poppler** (needed by `pdf2image` for the OCR step only):

| OS | Install |
|---|---|
| Windows | Download a release from <https://github.com/oschwartz10612/poppler-windows/releases>, unzip it, and either add `...\Library\bin` to `PATH` or set `POPPLER_PATH` to it in `.env`. |
| macOS | `brew install poppler` |
| Debian/Ubuntu | `sudo apt-get install poppler-utils` |
| Fedora/RHEL | `sudo dnf install poppler-utils` |
| Arch | `sudo pacman -S poppler` |
| Alpine | `apk add poppler-utils` |

Check it with `pdfinfo -v`.

### Environment variables (`.env`)

| Variable | Required | Meaning |
|---|---|---|
| `LITELLM_API_KEY` | yes (OCR only) | API key for the endpoint |
| `LITELLM_BASE_URL` | no | OpenAI-compatible proxy URL. If empty, `api.openai.com` is used. |
| `OCR_MODEL` | no | Vision model name (default `gpt-4o-mini`) |
| `POPPLER_PATH` | no | Poppler `bin` folder, if it's not on `PATH` |

## Running on the sample data

```bash
# 1. Answer fields per deal (no API key needed)
deal-docs extract-answer-fields --answer-key sample_data/answer_key.xlsx \
    --field-set closing_and_economics --output output/answer_fields

# 2. One row per deal
deal-docs merge-answers --answer-key sample_data/answer_key.xlsx --output output/merged_answers.csv

# 3. OCR the PDFs (needs .env + Poppler; makes 6 model calls, one per page)
deal-docs pdf-to-text --input sample_data/deals --output output/ocr_text
```

`python -m deal_docs ...` works the same way without `pip install -e .` if you set `PYTHONPATH=src`. Field sets are defined in [`config/fields.yaml`](config/fields.yaml): `closing_and_economics` (default), `valuation_and_round`, `liquidation_preference`, `qualified_ipo` and `counsel_and_address`. To add a set, edit the YAML. No code changes are needed. Without `--config`, the tool uses `config/fields.yaml` from the current folder, then from the project root; if neither exists it asks you to pass `--config`.

Every failure (missing key, missing folder, no PDFs, Poppler not found, a failed model call) prints one `ERROR` line and exits with code 1.

## Tests and checks

```bash
pytest
ruff check .
flake8
mypy src          # needs: pip install mypy types-PyYAML pandas-stubs
```

The OCR tests swap in a fake model, so they never call an API. The tests that render PDFs are skipped if Poppler isn't installed. The sample-data tests check that the CLI output matches `sample_data/expected_output/` byte for byte.

## Example output

`output/answer_fields/90001.txt`:

```
Closing Dates: 3/14/2025; 4/14/2025
Liquidation Preferences Seniority: Series A senior to Common | Senior to Common Stock
Total Purchase Price: 7500000
Participation Cap: None
Total New Money: 7000000
Total Debt: 500000
Anti-Dilution Type: Broad-Based Weighted Average
Dividends Cumulative: No
```

The Certificate of Incorporation and the Term Sheet describe the liquidation-preference seniority in different words, so both values are kept.

`output/ocr_text/90001.txt` (start of file):

```
PDF File Name: 90001 Example Robotics Series A - COI.pdf

File Name: 90001 Example Robotics Series A - COI.pdf
Page Number: 1
AMENDED AND RESTATED CERTIFICATE OF INCORPORATION
OF
EXAMPLE ROBOTICS, INC.
```

The full expected files are in [`sample_data/expected_output/`](sample_data/expected_output/).

## Sample data

**All sample data is synthetic.** The documents and the answer key were generated by [`tools/make_sample_deal.py`](tools/make_sample_deal.py). The company (Example Robotics, Inc.), the "State of Example", the investors (Investor Alpha, Investor Beta), the law firms (Counsel C, Counsel D), the people and every number are invented. The PDFs contain no seals, signatures, watermarks, filing numbers or document-ID footers. Their author, creator and producer are set to `deal-docs sample generator`, and their creation date is fixed so the files are reproducible.

| File | What it is |
|---|---|
| `sample_data/deals/90001/… - COI.pdf` | Certificate of Incorporation, 2 pages. |
| `sample_data/deals/90001/… - Stock Purchase Agreement.pdf` | Stock Purchase Agreement with its schedule of purchasers, 2 pages. |
| `sample_data/deals/90001/… - Term Sheet.pdf` | Term Sheet, 2 pages. |
| `sample_data/answer_key.xlsx` | 4 answer-key rows for deal 90001 with the 56 standard column headers. The fourth row (Voting Agreement) has no PDF; it shows a value that comes from a document that isn't in the folder. |
| `sample_data/expected_output/answer_fields/90001.txt` | Output of `extract-answer-fields --field-set closing_and_economics`. |
| `sample_data/expected_output/merged_answers.csv` | Output of `merge-answers`, saved as CSV so it shows up readably in diffs. |
| `sample_data/expected_output/ocr_text/90001.txt` | **Ideal reference text, not a real model run.** It is the exact source text of the 6 generated pages, in this tool's output format. A real model's output will differ slightly (spacing, line breaks, occasional misreads). |

To regenerate the sample data (needs `fpdf2`, included in `requirements.txt`):

```bash
python tools/make_sample_deal.py
deal-docs extract-answer-fields --answer-key sample_data/answer_key.xlsx \
    --field-set closing_and_economics --output sample_data/expected_output/answer_fields
deal-docs merge-answers --answer-key sample_data/answer_key.xlsx \
    --output sample_data/expected_output/merged_answers.csv
```

## Project structure

```
.
├── README.md
├── config/fields.yaml          field sets for extract-answer-fields
├── src/deal_docs/
│   ├── __init__.py             package marker and version
│   ├── __main__.py             `python -m deal_docs`
│   ├── py.typed                marks the package as typed for mypy
│   ├── cli.py                  argparse CLI (3 sub-commands)
│   ├── ocr.py                  PDF → images → LLM OCR → text files
│   ├── answers.py              answer-key loading, per-deal extraction, merge
│   └── config.py               YAML field-set loader
├── tests/                      pytest suite (fake LLM, no network)
├── tools/make_sample_deal.py   generates the synthetic sample deal
├── sample_data/                synthetic deal 90001 + its answer key + expected outputs
├── .env.example                placeholder settings, copy to .env
├── .gitignore                  keeps .env, outputs, venvs and caches out of git
├── .gitattributes              LF line endings; PDFs and .xlsx as binary
├── .flake8                     flake8 line length (matches ruff)
├── requirements.txt            pinned, tested versions
└── pyproject.toml              package metadata, `deal-docs` entry point, ruff settings
```

## Known limitations

- **OCR cost and speed:** one model call per page, run one after another. A 30-page agreement means 30 calls. There's no retry, caching or concurrency. A failed call stops the run, reports the file and page, and writes no partial output for that deal.
- **OCR accuracy:** the model can misread or skip text, especially tables and signature blocks. Nothing checks it against the PDF's embedded text layer.
- **Pages are sent to a third-party API.** Don't run this on confidential documents unless your endpoint is approved for them.
- **Answer-key format is fixed:** it needs a `Deal ID` column. `Document Type` is dropped when merging. Field names must match the spreadsheet headers exactly.
- **Number formatting:** whole-number floats are written without `.0` (`7500000`), but no other normalisation is done. Dates stay as they appear in the sheet.
- **Config lookup:** a regular (non-editable) `pip install` doesn't ship `config/fields.yaml`; run from the project folder or pass `--config`.
- The live LLM call path (`build_vision_llm`) is only checked by hand. The tests use a fake model.
