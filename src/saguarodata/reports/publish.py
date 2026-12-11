"""Publish completed static reports as immutable releases with an atomic entry page."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import uuid
from .storage import precompress, report_lock


def publish(root, destination):
    with report_lock(root):
        if (Path(root) / "reports/.incomplete").exists():
            raise ValueError("Previous report export did not complete; run report again")
        return _publish(root, destination)


def _publish(root, destination):
    reports = Path(root).resolve() / 'reports'
    destination = Path(destination).resolve()
    if destination == reports or reports in destination.parents:
        raise ValueError('Publish destination must be outside the reports directory')
    required = ['data_quality_report.html', 'explorer/manifest.json', 'explorer/data.json',
                'explorer/app.js', 'explorer/app.css', 'explorer/sources.json']
    for name in required:
        if not (reports / name).is_file():
            raise ValueError(f'Incomplete report: missing {name}; run report first')
    json.loads((reports / 'explorer/manifest.json').read_text(encoding='utf8'))
    release = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:12]
    releases = destination / 'releases'
    releases.mkdir(parents=True, exist_ok=True)
    staging = releases / ('.staging-' + release)
    try:
        staging.mkdir()
        shutil.copytree(reports / 'explorer', staging / 'explorer',
                        ignore=shutil.ignore_patterns('qa', '*.log', '*preview*'))
        for name in ['data_quality_report.html', 'data_quality_report_static.html']:
            if (reports / name).exists():
                shutil.copyfile(reports / name, staging / name)
        precompress(staging)
        staging.rename(releases / release)
        # URLs retain a release ID, so a browser never mixes old indexes with new evidence.
        entry = destination / ('.index-' + release)
        entry.write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" '
                         'content="0;url=releases/' + release + '/data_quality_report.html">'
                         '<a href="releases/' + release + '/data_quality_report.html">Open explorer</a>', encoding='utf8')
        os.replace(entry, destination / 'index.html')
    except Exception:
        if staging.exists():
            shutil.rmtree(staging)
        raise
    return {'release': release, 'path': str(releases / release)}
