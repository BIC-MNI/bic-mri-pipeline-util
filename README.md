# BIC utility library

This project contains a set of project-agnostic Python utility modules used by other projects at the BIC.

It can be installed using the following command:

```sh
pip install git+https://github.com/BIC-MNI/bic-mri-pipeline-util
```

## BIDS tabular metadata

`bic_util.bids.participants`, `.sessions`, and `.scans` provide typed rows and
file abstractions inspired by the corresponding `loris_bids_utils.files`
modules, without adding dependencies. The shared implementation lives in
`bic_util.bids.tsv`.

```python
from pathlib import Path

from bic_util.bids.participants import BidsParticipantsTsvFile, BidsParticipantTsvRow

participants = BidsParticipantsTsvFile.read_or_create(Path('bids/participants.tsv'))
participants.upsert_row(BidsParticipantTsvRow({'participant_id': 'sub-01', 'sex': 'F'}))
participant = participants.get_row('sub-01')
# Custom columns remain available through participant.data.
participants.write()
```

- `read()` requires an existing file; `read_or_create()` creates an empty table
  in memory if the path does not exist. Neither writes until `write()` is called.
- `upsert_row()` updates supplied columns while preserving other values.
  Incoming `n/a` values do not overwrite known values.
- `set_row()` replaces the entire matching row. `merge()` copies rows from another
  table, replacing duplicates; these operations preserve columns, but omitted
  values in replaced rows become `n/a` when written.
- Headers and custom columns are retained even after filtering the rows to
  an empty list. Writes sort rows by key, use UTF-8, and represent missing values
  as `n/a`.
- Missing identifiers, duplicate keys, ambiguous headers, and surplus cells
  raise `bic_util.tsv.TabularMetadataError`. This is structural checking, not
  full BIDS validation. Invalid files must be repaired before updating them.
- Row data must already use canonical BIDS values: prefixed IDs such as `sub-01`
  and `ses-01`, relative POSIX scan filenames, and `n/a` for unknown values.
  Constructors preserve supplied values; callers handle normalization.
- `participant_id` and `session_id` attributes contain unprefixed labels;
  `file_path` is a `Path` relative to the scans file's directory. The original
  values remain in `data`. Use `with_participant_id()`, `with_session_id()`, or
  `set_file_name()` to change identity rather than editing these fields directly.
- `get_row()` matches the exact stored ID or filename. ID rename methods also
  expect prefixed values.
- JSON data dictionaries are left untouched. These classes do not parse dates
  or interpret study-specific metadata fields.

The general `bic_util.tsv.upsert_tsv_row()` helper remains available for other
TSV files, including tables with composite keys.
