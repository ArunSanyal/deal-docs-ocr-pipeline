"""Generate the fully synthetic sample deal used by the demo and the tests.

Everything here is invented: the company, investors, law firms, people, state,
address and numbers. Run it from the project root:

    python tools/make_sample_deal.py

It writes:

* ``sample_data/deals/90001/*.pdf``          three 2-page PDFs (needs ``fpdf2``)
* ``sample_data/answer_key.xlsx``            4 answer-key rows for deal 90001
* ``sample_data/expected_output/ocr_text/90001.txt``
      the ideal OCR result: the exact source text of every page, in the
      pipeline's "File Name: / Page Number:" format (not a real model run)

``answer_fields/`` and ``merged_answers.csv`` are then produced with the CLI
(see the README). The page text below is the single source of truth for both
the PDFs and the ideal OCR text.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    from deal_docs import ocr
except ImportError:  # running from a checkout without `pip install -e .`
    sys.path.insert(0, str(ROOT / "src"))
    from deal_docs import ocr

DEAL_ID = "90001"
PREFIX = f"{DEAL_ID} Example Robotics Series A"
GENERATOR = "deal-docs sample generator"
FIXED_DATE = datetime(2025, 1, 1, tzinfo=timezone.utc)  # keeps the PDFs reproducible
NOTICE = (
    "(Synthetic sample document generated for software testing. "
    "All names and figures are fictional.)"
)

COI = f"{PREFIX} - COI.pdf"
SPA = f"{PREFIX} - Stock Purchase Agreement.pdf"
TERM_SHEET = f"{PREFIX} - Term Sheet.pdf"
VOTING = f"{PREFIX} - Voting Agreement.pdf"  # answer-key row only; no PDF is generated

# File name -> list of pages. Paragraphs are separated by blank lines.
DOCUMENTS: dict[str, list[str]] = {
    COI: [
        f"""AMENDED AND RESTATED CERTIFICATE OF INCORPORATION
OF
EXAMPLE ROBOTICS, INC.

{NOTICE}

Example Robotics, Inc., a corporation organized and existing under the General Corporation Law of the State of Example (the "General Corporation Law"), hereby certifies as follows:

1. The name of this corporation is Example Robotics, Inc. (the "Corporation"). The Corporation was originally incorporated on June 1, 2022.

2. This Amended and Restated Certificate of Incorporation was duly adopted by the Board of Directors and the stockholders of the Corporation in accordance with the General Corporation Law.

FIRST: The name of the Corporation is Example Robotics, Inc.

SECOND: The address of the registered office of the Corporation is 100 Example Way, Sample City, EX 00000. The name of its registered agent at that address is Sample Agent Services.

THIRD: The purpose of the Corporation is to engage in any lawful act or activity for which corporations may be organized under the General Corporation Law.

FOURTH: The total number of shares of all classes of stock which the Corporation is authorized to issue is 33,000,000 shares, consisting of (a) 25,000,000 shares of Common Stock, $0.0001 par value per share ("Common Stock"), and (b) 8,000,000 shares of Preferred Stock, $0.0001 par value per share ("Preferred Stock"), all of which are designated "Series A Preferred Stock".""",
        """A. COMMON STOCK. Each share of Common Stock is entitled to one vote on each matter submitted to the stockholders.

B. PREFERRED STOCK.

1. Dividends. The holders of Series A Preferred Stock shall be entitled to receive, when, as and if declared by the Board of Directors, non-cumulative dividends at the rate of 6% of the Original Issue Price per annum, in preference to any dividend on Common Stock. The "Original Issue Price" of the Series A Preferred Stock is $1.25 per share.

2. Liquidation Preference. In the event of any liquidation, dissolution or winding up of the Corporation or any Deemed Liquidation Event, the holders of Series A Preferred Stock shall be paid, before any payment to the holders of Common Stock, an amount per share equal to the greater of (a) one (1) times the Original Issue Price plus any declared but unpaid dividends, or (b) the amount payable had all shares of Series A Preferred Stock been converted into Common Stock. The remaining assets shall then be distributed to the holders of Common Stock. The Series A Preferred Stock does not otherwise participate.

3. Conversion. Each share of Series A Preferred Stock is convertible at any time, at the option of the holder, into one share of Common Stock, subject to adjustment. Each share shall convert automatically upon the closing of a Qualified IPO. A "Qualified IPO" means a firm commitment underwritten public offering at a price of at least $3.75 per share (three times the Original Issue Price) with gross proceeds to the Corporation of at least $50,000,000.

4. Anti-Dilution. The conversion price of the Series A Preferred Stock is subject to broad-based weighted average adjustment for issuances below the then-current conversion price, subject to customary exceptions.

5. Redemption. The Series A Preferred Stock is not redeemable at the option of the holder.

Executed by an authorized officer on March 14, 2025.

EXAMPLE ROBOTICS, INC.
By: Officer A, Chief Executive Officer""",
    ],
    SPA: [
        f"""SERIES A PREFERRED STOCK PURCHASE AGREEMENT

{NOTICE}

This Series A Preferred Stock Purchase Agreement (this "Agreement") is made as of March 14, 2025 by and among Example Robotics, Inc. (the "Company") and the investors listed on Exhibit A (each a "Purchaser").

1. Purchase and Sale of Stock.

1.1 Sale and Issuance. Each Purchaser agrees to purchase, and the Company agrees to sell and issue to each Purchaser, the number of shares of Series A Preferred Stock set forth opposite that Purchaser's name on Exhibit A, at a purchase price of $1.25 per share.

1.2 Initial Closing. The initial purchase and sale shall take place remotely on March 14, 2025 (the "Initial Closing"). At the Initial Closing the Company shall issue 4,400,000 shares of Series A Preferred Stock for an aggregate purchase price of $5,500,000, consisting of $5,000,000 in cash and the cancellation of $500,000 of principal and accrued interest under outstanding convertible promissory notes.

1.3 Additional Closing. The Company may sell up to 1,600,000 additional shares at one or more additional closings within 60 days after the Initial Closing. An additional closing of 1,600,000 shares for $2,000,000 in cash will take place on April 14, 2025 (the "Additional Closing").

1.4 Use of Proceeds. The Company will use the proceeds for product development and working capital.""",
        """EXHIBIT A - SCHEDULE OF PURCHASERS

Initial Closing - March 14, 2025
Investor Alpha: 3,600,000 shares; $4,500,000 (including $500,000 of converted notes)
Investor Beta: 800,000 shares; $1,000,000

Additional Closing - April 14, 2025
Investor Beta: 1,600,000 shares; $2,000,000

Total: 6,000,000 shares of Series A Preferred Stock; aggregate purchase price $7,500,000.

2. Counsel. Counsel C (Attorney C) represents the lead investor, Investor Alpha. Counsel D (Attorney D) represents the Company.

3. Notices. Notices to the Company shall be sent to 100 Example Way, Sample City, EX 00000.

The parties have executed this Agreement as of the date first written above.

EXAMPLE ROBOTICS, INC.
By: Officer A, Chief Executive Officer

INVESTOR ALPHA
By: Partner A

INVESTOR BETA
By: Partner B""",
    ],
    TERM_SHEET: [
        f"""SUMMARY OF TERMS FOR SERIES A PREFERRED STOCK FINANCING OF
EXAMPLE ROBOTICS, INC.

January 2025

{NOTICE}

This term sheet summarizes the principal terms of the Series A Preferred Stock financing of Example Robotics, Inc. (the "Company"). Except for the provisions on expenses, this term sheet is not legally binding.

Issuer: Example Robotics, Inc.

Security: Series A Preferred Stock (the "Series A Preferred").

Amount Raised: Up to $7,500,000, consisting of $7,000,000 in new money and the conversion of $500,000 of outstanding convertible promissory notes issued in the Company's Seed round.

Price Per Share: $1.25 per share (the "Original Issue Price"), based on a pre-money valuation of $20,000,000 on a fully diluted basis.

Post-Money Valuation: $27,500,000.

Investors: Investor Alpha (lead investor) and Investor Beta.

Closings: An initial closing, and one or more additional closings within 60 days after the initial closing.""",
        """Dividends: Non-cumulative dividends at 6% of the Original Issue Price per annum, when, as and if declared by the Board.

Liquidation Preference: 1x the Original Issue Price plus declared but unpaid dividends, senior to the Common Stock. Non-participating.

Conversion: Convertible 1:1 into Common Stock at any time at the option of the holder. Automatic conversion upon a Qualified IPO (gross proceeds of at least $50,000,000 at a price of at least $3.75 per share).

Anti-dilution: Broad-based weighted average.

Redemption: None.

Pay-to-Play: None.

Drag-Along: Holders of Series A Preferred and Common Stock will enter into a voting agreement with customary drag-along provisions.

Board of Directors: Three directors: one elected by the Series A Preferred, one elected by the Common Stock and one independent director agreed by both.

Expenses: The Company will reimburse the reasonable legal fees of counsel to the lead investor, up to $50,000.

Counsel: Counsel C (for the investors); Counsel D (for the Company).""",
    ],
}

CLOSINGS_JSON = "; ".join(
    json.dumps(c, indent=2)
    for c in [
        {"date": "3/14/2025", "preferredShares": 4400000, "commonShares": None,
         "purchasePrice": 5500000, "newMoney": 5000000, "debt": 500000},
        {"date": "4/14/2025", "preferredShares": 1600000, "commonShares": None,
         "purchasePrice": 2000000, "newMoney": 2000000, "debt": None},
    ]
)

# The same 56 column headers as the original answer key, in the same order.
HEADERS = [
    "Document Type", "Deal ID", "Preferred Series and Applicable “Original Issue Price”",
    "Round of Financing", "Round of Financing: Main", "Prior Round of Financing", "Up/Down Round",
    "Authorized Class and Series of Shares", "Number of Series of Common Stock",
    "Number of Series of Preferred Stock", "Total Shares Authorized Per Series", "Issuer",
    "Issuer State of Incorporation", '"Qualified IPO" Definition Exists?',
    '"Qualified IPO" Min Proceeds', '"Qualified IPO" Min Proceeds Calculated On',
    '"Qualified IPO" Min Share Price', '"Qualified IPO" Min Multiple Over Investment',
    "Liquidation Preference Exists?", "Liquidation Preferences Seniority",
    "Liquidation Preference Price", "Liquidation Preference Multiple", "Participating Preferred",
    "Participation Cap", "Redeemable", "Redemption Type", "Anti-Dilution Type",
    "Pay to Play Exists?", "Dividends Provision Exists?", "Dividends Cumulative",
    "Preferred Series and Applicable Dividend Rate", "Dividend Rate", "Type of Securities Issued",
    "Type of Warrants Issued", "Counsel of Lead Investor, Entity",
    "Counsel to Lead Investor, Individual", "Counsel to Issuer, Entity",
    "Counsel to Issuer, Individual", "Issuer Address", "Closings", "Investor Schedule Exists",
    "Closing Dates", "Number of Closings", "Total Common Shares", "Total Preferred Shares",
    "Total Debt", "Total New Money", "Total Purchase Price", "Additional Subsequent Closings?",
    "Proceeded by Convertible Note?", "Investor Fee Cap", "Investor; Investor Representative",
    "Drag Along Rights Exist?", "Pre-Money Valuation", "Post-Money Valuation", "File Name",
]

_COMMON = {"Deal ID": int(DEAL_ID), "Issuer": "Example Robotics, Inc."}
_ADDRESS = "100 Example Way, Sample City, EX 00000"

# One row per document. Numbers are floats on purpose: the pipeline must print
# 7500000.0 as "7500000". The COI and the Term Sheet word the seniority
# differently, which shows disagreeing values being joined with " | ".
ROWS: list[dict[str, object]] = [
    {
        **_COMMON, "Document Type": "Certificate of Incorporation", "File Name": COI,
        HEADERS[2]: "Series A: $1.25", "Round of Financing": "Series A",
        "Round of Financing: Main": "Series A",
        "Authorized Class and Series of Shares": "Common; Series A Preferred",
        "Number of Series of Common Stock": 1.0, "Number of Series of Preferred Stock": 1.0,
        "Total Shares Authorized Per Series": "Common: 25,000,000; Series A Preferred: 8,000,000",
        "Issuer State of Incorporation": "State of Example",
        '"Qualified IPO" Definition Exists?': "yes", '"Qualified IPO" Min Proceeds': 50000000.0,
        '"Qualified IPO" Min Proceeds Calculated On': "Gross",
        '"Qualified IPO" Min Share Price': 3.75,
        '"Qualified IPO" Min Multiple Over Investment': "3x",
        "Liquidation Preference Exists?": "yes",
        "Liquidation Preferences Seniority": "Series A senior to Common",
        "Liquidation Preference Price": 1.25, "Liquidation Preference Multiple": "Series A: 1x",
        "Participating Preferred": "No", "Redeemable": "No",
        "Anti-Dilution Type": "Broad-Based Weighted Average",
        "Dividends Provision Exists?": "yes", "Dividends Cumulative": "No",
        "Preferred Series and Applicable Dividend Rate": "Series A: 6%", "Dividend Rate": "6%",
        "Type of Securities Issued": "Preferred", "Issuer Address": _ADDRESS,
    },
    {
        **_COMMON, "Document Type": "Stock Purchase Agreement", "File Name": SPA,
        HEADERS[2]: "Series A: $1.25", "Round of Financing": "Series A",
        "Round of Financing: Main": "Series A", "Type of Securities Issued": "Preferred",
        "Counsel of Lead Investor, Entity": "Counsel C",
        "Counsel to Lead Investor, Individual": "Attorney C",
        "Counsel to Issuer, Entity": "Counsel D", "Counsel to Issuer, Individual": "Attorney D",
        "Issuer Address": _ADDRESS, "Closings": CLOSINGS_JSON, "Investor Schedule Exists": "Yes",
        "Closing Dates": "3/14/2025; 4/14/2025", "Number of Closings": 2.0,
        "Total Preferred Shares": 6000000.0, "Total Debt": 500000.0,
        "Total New Money": 7000000.0, "Total Purchase Price": 7500000.0,
        "Additional Subsequent Closings?": "Yes", "Proceeded by Convertible Note?": "Yes",
        "Investor; Investor Representative": "Investor Alpha; Investor Alpha",
    },
    {
        **_COMMON, "Document Type": "Term Sheet", "File Name": TERM_SHEET,
        HEADERS[2]: "Series A: $1.25", "Round of Financing": "Series A",
        "Round of Financing: Main": "Series A", "Prior Round of Financing": "Seed",
        "Up/Down Round": "Silent",
        '"Qualified IPO" Definition Exists?': "yes", '"Qualified IPO" Min Proceeds': 50000000.0,
        '"Qualified IPO" Min Proceeds Calculated On': "Gross",
        '"Qualified IPO" Min Share Price': 3.75,
        "Liquidation Preference Exists?": "yes",
        "Liquidation Preferences Seniority": "Senior to Common Stock",
        "Liquidation Preference Multiple": "Series A: 1x", "Participating Preferred": "No",
        "Redeemable": "No", "Anti-Dilution Type": "Broad-Based Weighted Average",
        "Pay to Play Exists?": "no", "Dividends Provision Exists?": "yes",
        "Dividends Cumulative": "No", "Type of Securities Issued": "Preferred",
        "Counsel of Lead Investor, Entity": "Counsel C", "Counsel to Issuer, Entity": "Counsel D",
        "Total Debt": 500000.0, "Total New Money": 7000000.0, "Total Purchase Price": 7500000.0,
        "Additional Subsequent Closings?": "Yes", "Proceeded by Convertible Note?": "Yes",
        "Investor Fee Cap": 50000.0,
        "Investor; Investor Representative": "Investor Alpha; Investor Alpha",
        "Drag Along Rights Exist?": "yes", "Pre-Money Valuation": 20000000.0,
        "Post-Money Valuation": 27500000.0,
    },
    {
        **_COMMON, "Document Type": "Voting Agreement", "File Name": VOTING,
        "Drag Along Rights Exist?": "yes",
    },
]


def ideal_ocr_text() -> str:
    """The perfect OCR result for the sample deal, in the pipeline's output format."""
    documents = []
    for name in sorted(DOCUMENTS):
        pages = [ocr.format_page(name, n, text) for n, text in enumerate(DOCUMENTS[name], start=1)]
        documents.append(ocr.format_document(name, ocr.PAGE_SEPARATOR.join(pages)))
    return ocr.format_deal(documents)


def write_pdf(path: Path, pages: list[str]) -> None:
    """Render one synthetic document, one list entry per page, with generic metadata."""
    from fpdf import FPDF  # dev dependency, only needed to regenerate the PDFs

    pdf = FPDF(format="letter", unit="mm")
    pdf.set_auto_page_break(False)
    pdf.set_margins(25, 22, 25)
    pdf.set_author(GENERATOR)
    pdf.set_creator(GENERATOR)
    pdf.set_producer(GENERATOR)
    pdf.set_creation_date(FIXED_DATE)
    for number, text in enumerate(pages, start=1):
        pdf.add_page()
        pdf.set_font("Times", size=11)
        for paragraph in text.split("\n\n"):
            pdf.multi_cell(0, 5.2, paragraph, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2.5)
        if pdf.get_y() > pdf.h - 15:
            raise RuntimeError(f"{path.name} page {number} overflows; shorten its text")
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(path))


def write_answer_key(path: Path) -> None:
    """Write the 4-row answer key with the original 56 headers and generic metadata."""
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "answers"
    ws.append(HEADERS)
    for row in ROWS:
        unknown = set(row) - set(HEADERS)
        if unknown:
            raise KeyError(f"Unknown answer-key columns: {sorted(unknown)}")
        ws.append([row.get(header) for header in HEADERS])
    wb.properties.creator = GENERATOR
    wb.properties.lastModifiedBy = GENERATOR
    wb.properties.created = wb.properties.modified = FIXED_DATE.replace(tzinfo=None)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    _make_xlsx_reproducible(path)


def _make_xlsx_reproducible(path: Path) -> None:
    """Pin the timestamps openpyxl sets at save time so the .xlsx is byte-reproducible.

    ``Workbook.save`` overwrites ``modified`` in docProps/core.xml with the current
    time, and every zip entry gets the current time as well. Rewrite both.
    """
    modified = FIXED_DATE.strftime("%Y-%m-%dT%H:%M:%SZ").encode("ascii")
    with zipfile.ZipFile(path) as src:
        entries = [(info.filename, src.read(info)) for info in src.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as dst:
        for name, data in entries:
            if name == "docProps/core.xml":
                data = re.sub(
                    rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)",
                    rb"\g<1>" + modified + rb"\g<2>",
                    data,
                )
            info = zipfile.ZipInfo(name, date_time=FIXED_DATE.timetuple()[:6])
            info.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(info, data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT, help="project root (default: this repo)")
    args = parser.parse_args(argv)
    sample = args.root / "sample_data"

    for name, pages in DOCUMENTS.items():
        write_pdf(sample / "deals" / DEAL_ID / name, pages)
    write_answer_key(sample / "answer_key.xlsx")
    ocr_file = sample / "expected_output" / "ocr_text" / f"{DEAL_ID}.txt"
    ocr_file.parent.mkdir(parents=True, exist_ok=True)
    ocr_file.write_text(ideal_ocr_text(), encoding="utf-8", newline="\n")
    print(f"Wrote {len(DOCUMENTS)} PDFs, answer_key.xlsx and {ocr_file.name} under {sample}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
