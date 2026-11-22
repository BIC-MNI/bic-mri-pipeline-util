"""BIDS sessions.tsv rows and files."""

from typing import Self

from bic_util.bids.tsv import BidsTsvFile, BidsTsvRow


class BidsSessionTsvRow(BidsTsvRow):
    def __init__(self, data: dict[str, str]):
        super().__init__(data)
        self.session_id = self.require('session_id').removeprefix('ses-')

    def with_session_id(self, session_id: str) -> Self:
        return type(self)({**self.data, 'session_id': session_id})


class BidsSessionsTsvFile(BidsTsvFile[BidsSessionTsvRow]):
    row_type = BidsSessionTsvRow
    key_column = 'session_id'
