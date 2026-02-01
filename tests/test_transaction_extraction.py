
from pdfparser.utils import extract_transactions

class TestTransactionExtractionFormat:
    """Test transaction extraction with different number formats."""

    def test_extract_transactions_indonesian_format(self):
        """Test extraction of transactions with Indonesian number format (dot thousands, comma decimal)."""
        text = """
01/01/23 10:00:00
Transfer
1234567
1.000.000,00
0,00
10.000.000,00
"""
        transactions = extract_transactions(text)
        assert len(transactions) == 1
        txn = transactions[0]
        assert txn['date'] == "01/01/23 10:00:00"
        assert txn['user'] == "1234567"
        assert txn['debit'] == "1.000.000,00"
        assert txn['credit'] == "0,00"
        assert txn['balance'] == "10.000.000,00"

    def test_extract_transactions_us_format(self):
        """Test extraction of transactions with US number format (comma thousands, dot decimal)."""
        text = """
01/01/23 10:00:00
Transfer
1234567
1,000,000.00
0.00
10,000,000.00
"""
        transactions = extract_transactions(text)
        assert len(transactions) == 1
        txn = transactions[0]
        assert txn['date'] == "01/01/23 10:00:00"
        assert txn['user'] == "1234567"
        assert txn['debit'] == "1,000,000.00"
        assert txn['credit'] == "0.00"
        assert txn['balance'] == "10,000,000.00"

    def test_extract_transactions_no_user_indonesian(self):
        """Test extraction when user ID is missing (Indonesian format)."""
        text = """
01/01/23 10:00:00
Transfer
1.000.000,00
0,00
10.000.000,00
"""
        transactions = extract_transactions(text)
        assert len(transactions) == 1
        txn = transactions[0]
        assert txn['date'] == "01/01/23 10:00:00"
        assert txn['user'] == ""
        assert txn['debit'] == "1.000.000,00"
        assert txn['credit'] == "0,00"
        assert txn['balance'] == "10.000.000,00"

    def test_extract_transactions_no_user_us(self):
        """Test extraction when user ID is missing (US format)."""
        text = """
01/01/23 10:00:00
Transfer
1,000,000.00
0.00
10,000,000.00
"""
        transactions = extract_transactions(text)
        assert len(transactions) == 1
        txn = transactions[0]
        assert txn['date'] == "01/01/23 10:00:00"
        assert txn['user'] == ""
        assert txn['debit'] == "1,000,000.00"
        assert txn['credit'] == "0.00"
        assert txn['balance'] == "10,000,000.00"
