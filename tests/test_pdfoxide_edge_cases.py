import pytest
from unittest.mock import MagicMock, patch
from pdfparser.pdfoxide_parser import parse_pdf_pdfoxide

class TestPdfOxideEdgeCases:
    @patch('pdfparser.pdfoxide_parser.PdfDocument')
    def test_extract_text_returns_none(self, mock_pdf_document_cls, tmp_path):
        """
        Regression test for bug where extract_text returning None caused TypeError.
        """
        # Create a dummy file so validation passes
        pdf_path = tmp_path / "dummy.pdf"
        pdf_path.touch()

        # Setup mock instance
        mock_doc = MagicMock()
        mock_pdf_document_cls.return_value = mock_doc

        # Mock page_count
        mock_doc.page_count.return_value = 2

        # Mock extract_text to return None for the second page (index 1)
        # First page (index 0) returns "metadata"
        # The parser calls extract_text(0) for metadata, and then loops all pages for transactions
        def side_effect(page_num):
            if page_num == 0:
                return "No. Rekening\nAccount No\n:\n123456\nStatement Date\n:\n01/01/2023"
            return None

        mock_doc.extract_text.side_effect = side_effect

        # Call parser
        result = parse_pdf_pdfoxide(str(pdf_path))

        # Verify result structure
        assert result['metadata']['account_no'] == '123456'
        # Transactions might be empty as we didn't provide transaction text
        assert isinstance(result['transactions'], list)

        # Verify full_text handling
        # It should contain the text from page 0 and a newline for page 1
        assert "123456" in result['full_text']
