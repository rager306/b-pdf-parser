"""
Tests for pdfoxide text preprocessing logic.

Verifies that the preprocessing function correctly fixes smashed text,
missing newlines, and other formatting issues specific to pdf_oxide extraction.
"""

from pdfparser.pdfoxide_parser import preprocess_text


class TestPdfoxidePreprocessing:
    """Tests for preprocess_text function."""

    def test_separates_timestamp(self):
        """Verify timestamp is separated from description with a newline."""
        raw = "02/05/25 09:38:58 Transfer Dari Rajab"
        expected = "02/05/25 09:38:58\nTransfer Dari Rajab"
        assert preprocess_text(raw) == expected

    def test_separates_smashed_amounts(self):
        """Verify smashed amounts are separated with newlines."""
        # Case: 0.00 followed by 1,000,000.00
        raw = "0.001,000,000.00"
        expected = "0.00\n1,000,000.00"
        assert preprocess_text(raw) == expected

        # Case: chain of 3 amounts
        raw = "0.001,000,000.001,061,742.00"
        expected = "0.00\n1,000,000.00\n1,061,742.00"
        assert preprocess_text(raw) == expected

    def test_separates_user_id(self):
        """Verify User ID is separated from description."""
        # Case: Description ends with text, followed immediately by User ID
        # Note: the regex requires the user ID to be followed by space or amount
        raw = "via BRImo8888049 0.00"
        expected = "via BRImo\n8888049\n 0.00"
        assert preprocess_text(raw) == expected

    def test_separates_metadata_headers(self):
        """Verify metadata headers are forced to new lines."""
        raw = "Product NameBusiness Unit Address Valuta: IDR"
        expected = "\nProduct Name\nBusiness Unit Address \nValuta: IDR"
        # The regex inserts newline before header.
        # "Product Name" -> "\nProduct Name"
        # "Business Unit Address" -> "\nBusiness Unit Address"
        # "Valuta" -> "\nValuta"

        assert preprocess_text(raw) == expected

    def test_combined_smashed_transaction(self):
        """Verify a full smashed transaction line."""
        raw = "02/05/25 09:38:58 Transfer Dari Rajab Hadi via BRImo8888049 0.001,000,000.001,061,742.00"

        processed = preprocess_text(raw)
        lines = processed.split('\n')

        # Check specific components
        assert "02/05/25 09:38:58" in lines
        assert "Transfer Dari Rajab Hadi via BRImo" in lines
        assert "8888049" in lines
        # " 0.00" might have a leading space due to how regex split it (or not)
        # Original: "...8888049 0.00..."
        # Regex replacement: r"\1\n\2\n" -> "...BRImo\n8888049\n 0.00..."
        # So yes, " 0.00" (with space)

        # Check amounts
        assert "1,000,000.00" in lines
        assert "1,061,742.00" in lines

    def test_empty_input(self):
        """Verify empty string returns empty string."""
        assert preprocess_text("") == ""

    def test_no_change_needed(self):
        """Verify text that is already correct is not mangled."""
        raw = "02/05/25 09:38:58\nDescription\n888888\n100.00"
        assert preprocess_text(raw) == raw
