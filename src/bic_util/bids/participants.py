"""BIDS participants.tsv rows and files."""

from typing import Self

from bic_util.bids.tsv import BidsTsvFile, BidsTsvRow


class BidsParticipantTsvRow(BidsTsvRow):
    def __init__(self, data: dict[str, str]):
        super().__init__(data)
        self.participant_id = self.require('participant_id').removeprefix('sub-')

    def with_participant_id(self, participant_id: str) -> Self:
        return type(self)({**self.data, 'participant_id': participant_id})


class BidsParticipantsTsvFile(BidsTsvFile[BidsParticipantTsvRow]):
    row_type = BidsParticipantTsvRow
    key_column = 'participant_id'
