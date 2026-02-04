
from pdfparser.pdfoxide_parser import preprocess_text


def test_preprocess_separates_smashed_us_amounts():
    """Verify US format smashed amounts are separated."""
    # "100.00200.00" -> "100.00\n200.00"
    text = "Amount: 100.00200.00"
    processed = preprocess_text(text)
    assert processed == "Amount: 100.00\n200.00"

def test_preprocess_separates_smashed_indonesian_amounts():
    """Verify Indonesian format smashed amounts are separated."""
    # "100,00200,00" -> "100,00\n200,00"
    text = "Amount: 100,00200,00"
    processed = preprocess_text(text)
    assert processed == "Amount: 100,00\n200,00"

def test_preprocess_separates_chained_smashed_amounts():
    """Verify chain of smashed amounts are separated."""
    # "100.00200.00300.00" -> "100.00\n200.00\n300.00"
    text = "100.00200.00300.00"
    processed = preprocess_text(text)
    assert processed == "100.00\n200.00\n300.00"

def test_preprocess_separates_amount_from_next_digit():
    """Verify amount is separated from following unrelated digit."""
    # "100.005" -> "100.00\n5" (e.g. balance followed by next line date or something)
    text = "100.005"
    processed = preprocess_text(text)
    assert processed == "100.00\n5"

def test_preprocess_leaves_valid_text_alone():
    """Verify valid text is not modified."""
    text = "100.00\n200.00"
    processed = preprocess_text(text)
    assert processed == "100.00\n200.00"

    text = "Just some text with 100.00 value."
    processed = preprocess_text(text)
    assert processed == "Just some text with 100.00 value."
