"""Disk-backed report staging and streaming JSON shards."""
from contextlib import contextmanager
import os
import gzip
import json
import pickle
import shutil
import sqlite3
import tempfile
from pathlib import Path
from ..jsonutil import dumps


class Records:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix='saguaro-report-')
        self.conn = sqlite3.connect(str(Path(self.temp.name) / 'records.sqlite'))
        self.conn.execute('CREATE TABLE records (id TEXT PRIMARY KEY, value BLOB)')

    def __setitem__(self, key, value):
        self.conn.execute('INSERT OR REPLACE INTO records VALUES (?,?)', (key, pickle.dumps(value)))

    def get(self, key, default=None):
        row = self.conn.execute('SELECT value FROM records WHERE id=?', (key,)).fetchone()
        return pickle.loads(row[0]) if row else default

    def items(self):
        self.conn.commit()
        for key, value in self.conn.execute('SELECT id,value FROM records ORDER BY id'):
            yield key, pickle.loads(value)

    def __len__(self):
        return self.conn.execute('SELECT count(*) FROM records').fetchone()[0]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self.conn.close()
        self.temp.cleanup()


def write_shards(folder, records, transform=lambda key, value: value):
    """Keep only one record/graph and an open shard in memory."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stream = None
    prefix = None
    try:
        for key, value in records.items():
            if key[:2] != prefix:
                if stream:
                    stream.write('}')
                    stream.close()
                prefix = key[:2]
                stream = (folder / (prefix + '.json')).open('w', encoding='utf8', newline='\n')
                stream.write('{')
                first = True
            if not first:
                stream.write(',')
            stream.write(json.dumps(key) + ':' + dumps(transform(key, value), separators=(',', ':'), default=str))
            first = False
        if stream:
            stream.write('}')
    finally:
        if stream:
            stream.close()


def precompress(folder):
    for path in Path(folder).rglob('*'):
        if path.is_file() and path.suffix in {'.json', '.html', '.js', '.css', '.svg'}:
            compressed_path = path.with_name(path.name + '.gz')
            if compressed_path.exists() and compressed_path.stat().st_mtime_ns >= path.stat().st_mtime_ns:
                continue
            with path.open('rb') as source, compressed_path.open('wb') as target:
                with gzip.GzipFile(filename='', fileobj=target, mode='wb', mtime=0) as compressed:
                    shutil.copyfileobj(source, compressed)


@contextmanager
def report_lock(root):
    folder = Path(root) / 'reports'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / '.export.lock'
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as error:
        raise RuntimeError('Another report or publication owns reports/.export.lock') from error
    try:
        os.close(descriptor)
        yield folder
    finally:
        path.unlink()
