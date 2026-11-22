from pathlib import Path

import pytest

from bic_util.bids.participants import BidsParticipantsTsvFile, BidsParticipantTsvRow
from bic_util.bids.scans import BidsScansTsvFile, BidsScanTsvRow
from bic_util.bids.session import BidsSession, copy_bids_participants_tsv_sessions
from bic_util.bids.sessions import BidsSessionsTsvFile, BidsSessionTsvRow
from bic_util.tsv import TabularMetadataError


def test_partial_update_preserves_values_and_is_idempotent(tmp_path: Path):
    path = tmp_path / 'participants.tsv'
    path.write_text('participant_id\tsex\tage\nsub-02\tF\t30\n', encoding='utf-8')
    table = BidsParticipantsTsvFile.read(path)
    table.upsert_row(BidsParticipantTsvRow({'participant_id': 'sub-02', 'sex': 'n/a', 'age': 'n/a', 'site': 'BIC'}))
    table.upsert_row(BidsParticipantTsvRow({'participant_id': 'sub-01'}))
    table.write()
    expected = 'participant_id\tsex\tage\tsite\nsub-01\tn/a\tn/a\tn/a\nsub-02\tF\t30\tBIC\n'
    assert path.read_text() == expected
    table = BidsParticipantsTsvFile.read(path)
    table.upsert_row(BidsParticipantTsvRow({'participant_id': 'sub-02', 'sex': 'n/a'}))
    table.write()
    assert path.read_text() == expected


def test_replacement_and_merge_copy_rows_and_retain_columns(tmp_path: Path):
    path = tmp_path / 'participants.tsv'
    row = BidsParticipantTsvRow({'participant_id': 'sub-01', 'sex': 'F'})
    table = BidsParticipantsTsvFile(path, [row])
    table.set_row(BidsParticipantTsvRow({'participant_id': 'sub-01'}))
    table.write()
    assert path.read_text() == 'participant_id\tsex\nsub-01\tn/a\n'
    other = BidsParticipantsTsvFile(path, [row], ['participant_id', 'sex', 'site'])
    table.merge(other)
    other.rows[0].data['sex'] = 'M'
    table.write()
    assert path.read_text() == 'participant_id\tsex\tsite\nsub-01\tF\tn/a\n'


def test_empty_filter_retains_header_and_does_not_touch_dictionary(tmp_path: Path):
    source = tmp_path / 'source'
    source.mkdir()
    (source / 'participants.tsv').write_text('participant_id\tsex\tsite\nsub-01\tF\tBIC\n')
    output = tmp_path / 'output'
    copy_bids_participants_tsv_sessions(source, output, [BidsSession('02', '01')])
    assert (output / 'participants.tsv').read_text() == 'participant_id\tsex\tsite\n'
    dictionary = output / 'participants.json'
    dictionary.write_text('{"site": {"Description": "Site"}}')
    before = dictionary.read_bytes()
    table = BidsParticipantsTsvFile.read(output / 'participants.tsv')
    table.upsert_row(BidsParticipantTsvRow({'participant_id': 'sub-02'}))
    table.write()
    assert dictionary.read_bytes() == before


def test_participant_filter_keeps_only_selected_subjects(tmp_path: Path):
    source = tmp_path / 'source'
    source.mkdir()
    (source / 'participants.tsv').write_text('participant_id\tsite\nsub-01\tA\nsub-02\tB\n')
    output = tmp_path / 'output'
    copy_bids_participants_tsv_sessions(source, output, [BidsSession('02', '01')])
    assert (output / 'participants.tsv').read_text() == 'participant_id\tsite\nsub-02\tB\n'


@pytest.mark.parametrize('content', [
    '',
    'sex\tparticipant_id\nF\tsub-01\n',
    'participant_id\tsex\tsex\nsub-01\tF\tM\n',
    'participant_id\t\nsub-01\tF\n',
    'participant_id\nsub-01\nsub-01\n',
    'participant_id\tsex\n\tF\n',
    'participant_id\nn/a\n',
    'participant_id\nsub-01\textra\n',
    'participant_id\tsex\nsub-01\n',
])
def test_invalid_input_is_rejected_without_overwriting(tmp_path: Path, content: str):
    path = tmp_path / 'participants.tsv'
    path.write_text(content)
    with pytest.raises(TabularMetadataError):
        BidsParticipantsTsvFile.read(path)
    assert path.read_text() == content


def test_unicode_round_trip(tmp_path: Path):
    path = tmp_path / 'participants.tsv'
    path.write_text('participant_id\tsite\tsex\r\nsub-01\tMontréal\tn/a\r\n', encoding='utf-8')
    table = BidsParticipantsTsvFile.read(path)
    table.write()
    assert path.read_text(encoding='utf-8') == 'participant_id\tsite\tsex\nsub-01\tMontréal\tn/a\n'


def test_id_attributes_are_extracted_without_changing_data(tmp_path: Path):
    data = {'participant_id': 'sub-01', 'site': 'BIC'}
    participant = BidsParticipantTsvRow(data)
    assert participant.data == data
    assert participant.participant_id == '01'
    renamed_participant = participant.with_participant_id('sub-02')
    assert renamed_participant.participant_id == '02'
    assert renamed_participant.data == {'participant_id': 'sub-02', 'site': 'BIC'}
    assert participant.participant_id == '01'
    assert participant.data == data
    participants = BidsParticipantsTsvFile(tmp_path / 'participants.tsv', [renamed_participant])
    assert participants.get_row('sub-02') is renamed_participant
    assert participants.get_row('02') is None

    data = {'session_id': 'ses-01', 'note': 'custom'}
    session = BidsSessionTsvRow(data)
    assert session.data == data
    assert session.session_id == '01'
    renamed_session = session.with_session_id('ses-02')
    assert renamed_session.session_id == '02'
    assert renamed_session.data == {'session_id': 'ses-02', 'note': 'custom'}
    assert session.session_id == '01'
    assert session.data == data
    sessions = BidsSessionsTsvFile(tmp_path / 'sub-01_sessions.tsv', [renamed_session])
    assert sessions.get_row('ses-02') is renamed_session
    assert sessions.get_row('02') is None


def test_scan_lookup_is_exact_and_rename_updates_data(tmp_path: Path):
    path = tmp_path / 'sub-01/ses-01/sub-01_ses-01_scans.tsv'
    data = {'filename': 'anat/old.nii.gz', 'acq_time': 'n/a'}
    row = BidsScanTsvRow(data)
    assert row.data == data
    assert row.file_path == Path('anat/old.nii.gz')
    row.set_file_name('new.nii.gz')
    assert row.data['filename'] == 'anat/new.nii.gz'
    assert row.file_path == Path('anat/new.nii.gz')
    scans = BidsScansTsvFile(path, [row])
    assert scans.get_row('anat/new.nii.gz') is row
    assert scans.get_row('./anat/new.nii.gz') is None
    assert scans.get_row(str(path.parent / row.file_path)) is None
    scans.write()
    assert BidsScansTsvFile.read(path).get_row('anat/new.nii.gz') is not None


def test_read_missing_raises_but_read_or_create_stays_in_memory(tmp_path: Path):
    path = tmp_path / 'participants.tsv'
    with pytest.raises(FileNotFoundError):
        BidsParticipantsTsvFile.read(path)
    table = BidsParticipantsTsvFile.read_or_create(path)
    assert not path.exists()
    table.write()
    assert path.read_text() == 'participant_id\n'


def test_new_columns_survive_clearing_all_rows(tmp_path: Path):
    path = tmp_path / 'participants.tsv'
    table = BidsParticipantsTsvFile(path)
    table.set_row(BidsParticipantTsvRow({'participant_id': 'sub-01', 'site': 'BIC'}))
    table.rows.clear()
    table.write()
    assert path.read_text() == 'participant_id\tsite\n'


def test_duplicates_are_rejected_before_write(tmp_path: Path):
    path = tmp_path / 'participants.tsv'
    participants = BidsParticipantsTsvFile(path, [BidsParticipantTsvRow({'participant_id': 'sub-02'})])
    participants.write()
    participants.rows.append(BidsParticipantTsvRow({'participant_id': 'sub-02'}))
    with pytest.raises(TabularMetadataError):
        participants.write()
    assert path.read_text() == 'participant_id\nsub-02\n'
