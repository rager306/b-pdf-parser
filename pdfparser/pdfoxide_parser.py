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
    Preprocess raw text from pdf_oxide to handle specific parsing issues.

    pdf_oxide often returns text in draw order rather than visual order,
    which can cause columns to be smashed together without spacing.
    This function separates concatenated transaction amounts by inserting newlines.

    Args:
        text: Raw text extracted from PDF

    Returns:
        Cleaned text with proper separators
    """
    # 1. Date/Time separator: 09:38:58 Transfer -> 09:38:58\nTransfer
    # Insert newline if time is followed by space/tab and then non-newline
    text = re.sub(r'(\d{2}:\d{2}:\d{2})[ \t]+([^\n])', r'\1\n\2', text)

    # 2. Header and Summary labels separation (Case insensitive)
    # :Unit Kerja -> :\nUnit Kerja
    labels = [
        "Unit Kerja", "Business Unit",
        "Nama Produk", "Product Name",
        "Alamat Unit", "Unit Address",
        "Valuta", "Currency",
        "Statement Date", "Periode Transaksi", "Transaction Period",
        "No. Rekening", "Account No",
        # Summary labels
        "Total Transaksi Debet", "Total Debit Transaction",
        "Total Transaksi Kredit", "Total Credit Transaction",
        "Saldo Awal", "Opening Balance",
        "Saldo Akhir", "Closing Balance"
    ]
    # Build a combined pattern for labels to improve performance
    label_pattern = "|".join(re.escape(label) for label in labels)

    # If label is smashed against previous text (e.g. :Label)
    # We look for non-whitespace char before label
    text = re.sub(fr'(\S)({label_pattern})', r'\1\n\2', text, flags=re.IGNORECASE)

    # 3. User ID separation from Description
    # ...BRImo8888049 -> ...BRImo\n8888049
    # ... - 8888397 -> ... - \n8888397
    # ...87407 8888429 -> ...87407\n8888429 (Digit followed by UserID)

    # Match letter or hyphen or digit, optional space, then 7-8 digits
    # Negative lookahead (?!\d) ensures we don't split middle of a number
    text = re.sub(r'([A-Za-z\-\d])[ \t]*(\d{7,8})(?!\d)', r'\1\n\2', text)

    # 4. User ID separation from Amounts (Support . and , decimals)
    # 8888049 0.00 -> 8888049\n0.00
    # 8888397 6,00 -> 8888397\n6,00
    text = re.sub(r'(\d{7,8})[ \t]+(\d+[\.,]\d{2})', r'\1\n\2', text)

    # 5. Amount separation from Amount (Debit Credit Balance)
    # 0.00 6,00 -> 0.00\n6,00
    # 0.00 297930854 -> 0.00\n297930854 (Balance might be integer-like in extraction?)
    # But usually balances have decimals.
    text = re.sub(r'(\d+[\.,]\d{2})[ \t]+(\d+[\.,]\d{2})', r'\1\n\2', text)

    # 6. Text separation from Amounts
    # ATM2500.00 -> ATM\n2500.00
    text = re.sub(r'([A-Za-z])(\d+[\.,]\d{2})', r'\1\n\2', text)

    # 7. Fix smashed amounts (US and Indonesian format)
    # 123.45678.90 -> 123.45\n678.90
    # Pattern: ends with .XX followed immediately by digit or comma
    text = re.sub(r"(\.\d{2})([\d,])", r"\1\n\2", text)
    # Pattern: ends with ,XX followed immediately by digit or dot
    text = re.sub(r"(\,\d{2})([\d.])", r"\1\n\2", text)

    # Apply again to handle chains of 3+ smashed amounts
    text = re.sub(r"(\.\d{2})([\d,])", r"\1\n\2", text)
    text = re.sub(r"(\,\d{2})([\d.])", r"\1\n\2", text)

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

        # Preprocess header text (important for label separation)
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
            all_text += page_text + "\n"

        # Preprocess text to fix smashed columns
        all_text = preprocess_text(all_text)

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
