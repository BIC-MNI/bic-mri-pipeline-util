"""Small TSV file abstractions inspired by loris_bids_utils.files."""

import csv
from collections.abc import Iterable
from pathlib import Path
from typing import Generic, Self, TypeVar

from bic_util.tsv import TabularMetadataError


class BidsTsvRow:
    def __init__(self, data: dict[str, str]):
        self.data = dict(data)

    def require(self, column: str) -> str:
        """Return a required field, rejecting missing values."""
        value = self.data.get(column)
        if value is None or value in ('', 'n/a'):
            raise TabularMetadataError(f"Missing {column} value.")
        return value


T = TypeVar('T', bound=BidsTsvRow)


class BidsTsvFile(Generic[T]):
    """Read, edit, and write canonical BIDS TSV data, retaining headers and custom columns.

    IDs include their prefixes, filenames are relative POSIX paths, and unknown
    values use ``n/a``. Callers handle any normalization before creating rows.
    """

    row_type: type[T]
    key_column: str

    def __init__(self, path: Path, rows: Iterable[T] = (), fieldnames: Iterable[str] = ()):
        self.path = path
        self.rows = list(rows)
        self.fieldnames = list(fieldnames) or [self.key_column]
        self.fieldnames = self.get_field_names()
        self._check_duplicate_keys()

    def _check_duplicate_keys(self):
        keys = [row.require(self.key_column) for row in self.rows]
        if len(keys) != len(set(keys)):
            raise TabularMetadataError(f"Duplicate {self.key_column} values in '{self.path}'.")

    @classmethod
    def read(cls, path: Path) -> Self:
        with path.open(encoding='utf-8', newline='') as file:
            reader = csv.DictReader(file, delimiter='\t')
            fields = reader.fieldnames or []
            if not fields or fields[0] != cls.key_column or not all(fields) or len(set(fields)) != len(fields):
                raise TabularMetadataError(f"Expected a unique header starting with {cls.key_column} in '{path}'.")
            rows: list[T] = []
            for data in reader:
                if None in data or None in data.values():
                    raise TabularMetadataError(f"Incorrect cell count on line {reader.line_num} in '{path}'.")
                rows.append(cls.row_type(data))
        return cls(path, rows, fields)

    @classmethod
    def read_or_create(cls, path: Path) -> Self:
        return cls.read(path) if path.exists() else cls(path)

    def get_field_names(self) -> list[str]:
        fields = list(self.fieldnames)
        for row in self.rows:
            fields.extend(column for column in row.data if column not in fields)
        return fields

    def get_row(self, key: str) -> T | None:
        return next((row for row in self.rows if row.data[self.key_column] == key), None)

    def set_row(self, row: T):
        """Replace a whole row by key, or append it; retain existing columns."""
        self.fieldnames = list(dict.fromkeys([*self.get_field_names(), *row.data]))
        for index, existing in enumerate(self.rows):
            if existing.data[self.key_column] == row.data[self.key_column]:
                self.rows[index] = row
                return
        self.rows.append(row)

    def upsert_row(self, row: T):
        """Update supplied columns; missing input never overwrites known values."""
        existing = self.get_row(row.require(self.key_column))
        if existing is None:
            self.set_row(row)
            return
        for column, value in row.data.items():
            if value != 'n/a' or existing.data.get(column, 'n/a') == 'n/a':
                existing.data[column] = value
        self.fieldnames = self.get_field_names()

    def merge(self, other: Self):
        """Copy rows from another file, replacing duplicates."""
        self.fieldnames = list(dict.fromkeys([*self.get_field_names(), *other.get_field_names()]))
        for row in other.rows:
            self.set_row(self.row_type(row.data))

    def write(self, path: Path | None = None):
        self._check_duplicate_keys()
        self.fieldnames = self.get_field_names()
        path = self.path if path is None else path
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w', encoding='utf-8', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=self.fieldnames, delimiter='\t', lineterminator='\n')
            writer.writeheader()
            for row in sorted(self.rows, key=lambda row: row.require(self.key_column)):
                writer.writerow({column: row.data.get(column, 'n/a') for column in writer.fieldnames})
