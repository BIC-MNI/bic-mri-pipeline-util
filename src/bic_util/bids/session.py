import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from bic_util.bids.participants import BidsParticipantsTsvFile


@dataclass
class BidsSession:
    """A pair of subject and session labels found in a BIDS dataset."""

    subject: str
    session: str


def get_bids_sessions(bids_path: Path) -> list[BidsSession]:
    """Get the subject and session pairs present in a BIDS dataset."""

    bids_sessions: list[BidsSession] = []

    for subject_dir_path in bids_path.iterdir():
        if not subject_dir_path.is_dir():
            continue

        subject_match = re.search(r'^sub-(.*)', subject_dir_path.name)
        if not subject_match:
            continue

        for session_dir_path in subject_dir_path.iterdir():
            if not session_dir_path.is_dir():
                continue

            session_match = re.search(r'ses-(.*)', session_dir_path.name)
            if not session_match:
                continue

            bids_sessions.append(BidsSession(subject=subject_match.group(1), session=session_match.group(1)))

    return bids_sessions


def copy_bids_sessions(input_bids_path: Path, output_bids_path: Path, bids_sessions: list[BidsSession]):
    """Copy a BIDS dataset, retaining only the specified sessions."""

    for file_1_path in input_bids_path.iterdir():
        subject_match = re.search(r'sub-(.+)', file_1_path.name)
        if subject_match:
            subject_label = subject_match.group(1)
            if not any(subject_label == bids_session.subject for bids_session in bids_sessions):
                continue

        file_1_output_path = output_bids_path / file_1_path.name

        if not file_1_path.is_dir():
            shutil.copy(file_1_path, file_1_output_path)
            continue

        file_1_output_path.mkdir()

        for file_2_path in file_1_path.iterdir():
            session_match = re.search(r'ses-(.*)', file_2_path.name)
            if session_match:
                session_label = session_match.group(1)
                if not any(session_label == bids_session.session for bids_session in bids_sessions):
                    continue

            file_2_output_path = output_bids_path / file_1_path.name / file_2_path.name

            if not file_2_path.is_dir():
                shutil.copy(file_2_path, file_2_output_path)
                continue

            shutil.copytree(file_2_path, file_2_output_path)

    copy_bids_participants_tsv_sessions(input_bids_path, output_bids_path, bids_sessions)


def copy_bids_participants_tsv_sessions(
    input_bids_path: Path,
    output_bids_path: Path,
    bids_sessions: list[BidsSession],
):
    """Copy participants.tsv, retaining only subjects in the specified sessions."""

    subject_labels = {bids_session.subject for bids_session in bids_sessions}
    input_participants_path = input_bids_path / 'participants.tsv'
    output_participants_path = output_bids_path / 'participants.tsv'

    if not input_participants_path.exists():
        return

    participants = BidsParticipantsTsvFile.read(input_participants_path)
    participants.rows = [row for row in participants.rows if row.participant_id in subject_labels]
    participants.write(output_participants_path)


def has_bids_session(bids_path: Path, bids_session: BidsSession) -> bool:
    """Return whether a subject/session directory exists in a BIDS dataset."""

    return (bids_path / f'sub-{bids_session.subject}' / f'ses-{bids_session.session}').exists()
