"""
pdf_oxide-based parser for Indonesian bank statement PDFs.

This implementation uses the pdf_oxide library for text extraction.
It is optimized for performance and multiprocessing safety.
"""

import re
from pathlib import Path
from typing import Any, Dict

from pdf_oxide import PdfDocument

from pdfparser.utils import extract_metadata, extract_summary_totals, extract_transactions


def preprocess_text(text: str) -> str:
    """
    Preprocess raw text from pdf_oxide to fix formatting issues.

    Handles:
    1. Separation of timestamp from description
    2. Separation of smashed amounts (e.g., 0.001,000.00)
    3. Separation of User ID from description
    4. Isolation of metadata headers
    """
    if not text:
        return ""

    # 1. Separate Date/Time from description
    # Insert newline after timestamp: DD/MM/YY HH:MM:SS
    text = re.sub(r"(\d{2}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2})\s*", r"\1\n", text)

    # 2. Fix smashed amounts - run twice to handle chains of 3+ amounts
    # Matches a valid amount ending (digit.digit digit) immediately followed by start of another amount
    amount_separator = r"(\.\d{2})([\d,]+\.\d{2})"
    text = re.sub(amount_separator, r"\1\n\2", text)
    text = re.sub(amount_separator, r"\1\n\2", text)

    # 3. Separate User ID from description (if smashed)
    # Ends with letter, followed immediately by 6-8 digits
    # Lookahead ensures we only split if followed by space or amount, to avoid over-matching
    text = re.sub(r"([A-Za-z])(\d{6,8})(?=\s|[\d,]+\.\d{2})", r"\1\n\2\n", text)

    # 4. Ensure metadata headers start on new lines
    # Case-insensitive match for known headers
    headers = [
        "Unit Kerja",
        "Business Unit",
        "Nama Produk",
        "Product Name",
        "Statement Date",
        "Valuta",
        "Currency",
        "Periode Transaksi",
        "Transaction Period",
        "Alamat Unit Kerja",
        "Business Unit Address",
    ]
    # Escape headers for regex safety (though these are simple strings)
    headers_pattern = "|".join(re.escape(h) for h in headers)
    pattern = r"(?i)(?<!\n)(" + headers_pattern + ")"
    text = re.sub(pattern, r"\n\1", text)

    return text


def parse_pdf_pdfoxide(path: str) -> Dict[str, Any]:
    """
    Parse Indonesian bank statement PDF using pdf_oxide.

    Extracts metadata from first page header and transactions from all pages.
    Uses regex patterns from utils module for parsing.

    Args:
        path: Path to PDF file (string or Path-like)

    Returns:
        Dict with keys:
            - 'metadata': Dict[str, str] with account_no, business_unit,
                         product_name, statement_date
            - 'transactions': List[Dict[str, str]] with date, description,
                             user, debit, credit, balance

    Raises:
        FileNotFoundError: If PDF file doesn't exist
        ValueError: If PDF is corrupted, invalid, or has no pages
        RuntimeError: For other PDF processing errors
    """
    # Convert to Path for validation
    path_obj = Path(path)

    # Validate file existence
    if not path_obj.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")
    if not path_obj.is_file():
        raise FileNotFoundError(f"Path is not a file: {path}")

    try:
        # Open PDF document
        doc = PdfDocument(str(path))

        # Handle empty document
        page_count = doc.page_count()
        if page_count == 0:
            raise ValueError(f"PDF has no pages: {path}")

        # Extract metadata from first page
        header_text = doc.extract_text(0)  # type: ignore[attr-defined]
        header_text = header_text or ""
        header_text = preprocess_text(header_text)
        metadata = extract_metadata(header_text)

        # Fallback: extract account_no from filename if not found in text
        if not metadata.get("account_no"):
            acct_match = re.search(r"(\d{10,16})", path_obj.stem)
            if acct_match:
                metadata["account_no"] = acct_match.group(1)

        # Extract transactions from all pages
        all_text = ""
        for page_num in range(page_count):
            page_text = doc.extract_text(page_num)  # type: ignore[attr-defined] or ""
            page_text = preprocess_text(page_text or "")
            all_text += page_text + "\n"
        transactions = extract_transactions(all_text)

        # Extract summary totals and add to metadata
        summary = extract_summary_totals(all_text)
        if summary.get("total_debit"):
            metadata["total_debit"] = summary["total_debit"]
        if summary.get("total_credit"):
            metadata["total_credit"] = summary["total_credit"]
        if summary.get("opening_balance"):
            metadata["opening_balance"] = summary["opening_balance"]
        if summary.get("closing_balance"):
            metadata["closing_balance"] = summary["closing_balance"]

        return {"metadata": metadata, "transactions": transactions, "full_text": all_text}

    except FileNotFoundError:
        raise
    except ValueError:
        raise
    except Exception as e:
        raise RuntimeError(f"Failed to parse PDF with pdf_oxide: {path}") from e
