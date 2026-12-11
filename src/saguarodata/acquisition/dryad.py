"""Register an offline Dryad deposit, preserving content-addressed originals."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from .downloader import read_manifest


def import_local(root, source):
    root, source = Path(root), Path(source)
    paths = sorted(list(source.glob('*.csv')) + list(source.glob('*.txt')))
    if len(paths) != 6:
        raise ValueError('Expected three Dryad CSVs and their three READMEs')
    manifest = read_manifest(root)
    file_ids = {'SaguaroCensusData': 23403, 'README_for_SaguaroCensusData': 23404,
                'SaguaroYearHeightGrowth': 23405, 'README_for_SaguaroYearHeightGrowth': 23406,
                'HeightClasses1942Survivorship': 23407, 'README_for_HeightClasses1942Survivorship': 23408}
    if {p.name.split('+')[0].split(' ')[0] for p in paths} != set(file_ids):
        raise ValueError('Files must match the six published t8vg3 deposit names')
    for path in paths:
        file_id = file_ids[path.name.split('+')[0].split(' ')[0]]
        download_url = f'https://datadryad.org/downloads/file_stream/{file_id}'
        content = path.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        target = root / 'data/raw/orum_section17_annual' / digest / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() != content:
            raise ValueError(f'Integrity failure: {target}')
        target.write_bytes(content)
        if any(e['sha256'] == digest and e['dataset'] == 'orum_section17_annual' and e['filename'] == path.name for e in manifest):
            for existing in manifest:
                if existing['sha256'] == digest and existing['dataset'] == 'orum_section17_annual' and existing['filename'] == path.name:
                    existing['direct_download_url'] = download_url
            continue
        manifest.append(dict(dataset='orum_section17_annual', filename=path.name,
            local_filename=target.relative_to(root).as_posix(), sha256=digest, byte_size=len(content),
            source_reference_id='doi:10.5061/dryad.t8vg3',
            source_url='https://datadryad.org/dataset/doi:10.5061/dryad.t8vg3',
            direct_download_url=download_url,
            downloaded_at=datetime.now(timezone.utc).isoformat(), acquisition_method='local_deposit',
            license='CC0-1.0', deposit_version='20170729',
            notes='Local Dryad deposit; README semantics retained; overlapping Section17 sampling frame'))
    destination = root / 'data/raw/manifest.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(manifest, indent=2), encoding='utf8')
    return {'registered_files': sum(e['dataset']=='orum_section17_annual' for e in manifest)}
