# file: dataset.py
# Disk-backed join for private submission metadata and text
# This dataset is inferred to be the private submission dataset
# [USE WITH CARE]
# NOTE: sqlite3 is standard python3 library, no need to install

# import for type hinting
from __future__ import annotations

# import libraries
import json
import sqlite3
import tempfile
from pathlib import Path
from collections.abc import Iterator
from typing import Any
from dataset.dataset import Dataset, CSVDataset
from utility.dates import date_string


# [Override] Class (SubmissionDataset) - variant of `Dataset` for private submission records
class SubmissionDataset(Dataset):

    def __init__(self, submissions: str | Path, texts: str | Path) -> None:
        self.submissions = Path(submissions)
        self.texts = Path(texts)

    def __iter__(self) -> Iterator[dict[str, Any]]:
        # Join on disk so a private text table need not fit in RAM
        # Temporary data stays local
        with tempfile.TemporaryDirectory(prefix = 'novelty_submission_') as temporary:
            connection = sqlite3.connect(str(Path(temporary) / 'join.sqlite'))
            try:
                connection.execute('CREATE TABLE texts (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
                connection.execute('CREATE TABLE seen (id TEXT PRIMARY KEY)')
                for row in CSVDataset(self.texts):
                    identifier = row['submissionId'].strip()
                    if not identifier:
                        raise ValueError('Empty submissionId in text table.')
                    connection.execute('INSERT INTO texts VALUES (?, ?)', (identifier, json.dumps(row)))
                connection.commit()
                for row in CSVDataset(self.submissions):
                    identifier = row['submissionId'].strip()
                    if not identifier:
                        raise ValueError('Empty submissionId in submission table.')
                    connection.execute('INSERT INTO seen VALUES (?)', (identifier,))
                    matched = connection.execute('SELECT payload FROM texts WHERE id = ?', (identifier,)).fetchone()
                    if matched is None:
                        raise ValueError(f'Missing text for submission {identifier}.')
                    text = json.loads(matched[0])
                    # Keep metadata and labels available for evaluation, but the encoder only sees title/abstract.
                    yield {**row, 'source_text': text, 'id': identifier,
                           'title': text.get('submissionTitle', ''), 'abstract': text.get('abstractText', ''),
                           'journal': '', 'publication_date': date_string(row['submissionDate']),
                           'is_public': False}
            finally:
                connection.close()
