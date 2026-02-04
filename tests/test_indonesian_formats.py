
from pdfparser.utils import _AMOUNT_PATTERN, extract_transactions


def test_amount_pattern_matches_indonesian_format():
    """Verify _AMOUNT_PATTERN matches Indonesian currency format (comma decimal)."""
    # Standard format: 1.000.000,00
    assert _AMOUNT_PATTERN.match("1.000.000,00")
    assert _AMOUNT_PATTERN.match("1.000,00")
    assert _AMOUNT_PATTERN.match("0,00")
    assert _AMOUNT_PATTERN.match("123,45")

def test_amount_pattern_matches_us_format():
    """Verify _AMOUNT_PATTERN matches US currency format (dot decimal)."""
    # Standard format: 1,000,000.00
    assert _AMOUNT_PATTERN.match("1,000,000.00")
    assert _AMOUNT_PATTERN.match("1,000.00")
    assert _AMOUNT_PATTERN.match("0.00")
    assert _AMOUNT_PATTERN.match("123.45")

def test_extract_transactions_indonesian_format_numeric_user():
    """Verify extraction works for transactions using Indonesian number format and numeric User ID."""
    # Text block simulating PDF extraction output
    # Numeric User ID (6-8 digits) should be extracted as user
    text_id = """
10/01/24 12:00:00
Transfer ke Budi
123456
1.000,00
0,00
1.000,00
"""
    transactions = extract_transactions(text_id)
    assert len(transactions) == 1
    txn = transactions[0]

    assert txn['description'] == "Transfer ke Budi"
    assert txn['user'] == "123456"
    assert txn['debit'] == "1.000,00"
    assert txn['credit'] == "0,00"
    assert txn['balance'] == "1.000,00"

def test_extract_transactions_us_format_alphanumeric_user():
    """Verify extraction works for transactions using US number format with alphanumeric text."""
    # Alphanumeric 'USER123' should be part of description, user field empty
    text_us = """
10/01/24 12:00:00
Transfer to Bob
USER123
1,000.00
0.00
1,000.00
"""
    transactions = extract_transactions(text_us)
    assert len(transactions) == 1
    txn = transactions[0]

    assert "Transfer to Bob" in txn['description']
    assert "USER123" in txn['description']
    assert txn['user'] == ""
    assert txn['debit'] == "1,000.00"
    assert txn['credit'] == "0.00"
    assert txn['balance'] == "1,000.00"

def test_extract_transactions_indonesian_format_no_user():
    """Verify extraction works for transactions without User ID (Indonesian format)."""
    # Sometimes User ID is missing, so description is followed directly by amounts
    text_id = """
10/01/24 12:00:00
Biaya Admin
5.000,00
0,00
995.000,00
"""
    transactions = extract_transactions(text_id)
    assert len(transactions) == 1
    txn = transactions[0]

    assert txn['user'] == ""
    assert txn['debit'] == "5.000,00"
    assert txn['credit'] == "0,00"
    assert txn['balance'] == "995.000,00"
