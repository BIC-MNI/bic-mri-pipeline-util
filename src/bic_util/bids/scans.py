"""BIDS scans.tsv rows and files."""

from pathlib import Path

from bic_util.bids.tsv import BidsTsvFile, BidsTsvRow


class BidsScanTsvRow(BidsTsvRow):
    def __init__(self, data: dict[str, str]):
        super().__init__(data)
        self.file_path = Path(self.require('filename'))

    def set_file_name(self, file_name: str):
        self.file_path = self.file_path.with_name(file_name)
        self.data['filename'] = self.file_path.as_posix()


class BidsScansTsvFile(BidsTsvFile[BidsScanTsvRow]):
    """Look up rows by their exact relative POSIX filename."""

    row_type = BidsScanTsvRow
    key_column = 'filename'
