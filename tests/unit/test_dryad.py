import pandas as pd
import pytest
from saguarodata.ingest.dryad import ingest


def entry():
    return dict(dataset='orum_section17_annual', local_filename='census.csv',
                source_reference_id='doi:test', sha256='abc')


def row(**changes):
    result = dict(PLOTID='B2', PLANTID='1', SAGUAROID='1', YRDEAD='-9999',
                  HT81INCH='-3', HT83INCH='10', HT2016='2', ARMS2016='0')
    result.update(changes)
    return result


def test_codes_classes_identity_and_no_invented_years():
    observations, demographics = ingest(entry(), pd.DataFrame([row()]))
    assert [r['survey_year'] for r in observations] == [1981, 1983, 2016]
    assert observations[0]['height_m'] is None
    assert observations[0]['height_class_raw'] == '3'
    assert observations[1]['height_m'] == pytest.approx(.254)
    assert observations[0]['status'] == 'unknown'
    assert observations[-1]['status'] == 'alive'
    assert observations[-1]['arm_count'] == 0
    assert len({r['organism_id'] for r in observations}) == 1
    assert observations[0]['source_row'] == 2
    assert len(demographics) == 1


def test_review_records_retained_outside_measurements():
    observations, demographics = ingest(entry(), pd.DataFrame([
        row(PLOTID=''), row(SAGUAROID='2', YRDEAD='-9')]))
    assert not observations
    assert len(demographics) == 2
    assert all(r['inclusion_status']=='review_required' for r in demographics)


def test_undocumented_negative_height_is_not_growth():
    observations, _ = ingest(entry(), pd.DataFrame([row(HT81INCH='-99')]))
    assert observations[0]['height_m'] is None
    assert observations[0]['needs_review']


def test_local_registration_is_idempotent_and_validates_file_set(tmp_path):
    import json
    from saguarodata.acquisition.dryad import import_local
    source = tmp_path / 'deposit'
    source.mkdir()
    for name in ['SaguaroCensusData', 'SaguaroYearHeightGrowth', 'HeightClasses1942Survivorship']:
        (source / (name + '+csv.csv')).write_text('id\n1\n')
        (source / ('README_for_' + name + '+csv.txt')).write_text(name)
    root = tmp_path / 'project'
    assert import_local(root, source)['registered_files'] == 6
    assert import_local(root, source)['registered_files'] == 6
    manifest = json.loads((root / 'data/raw/manifest.json').read_text())
    assert all((root / e['local_filename']).exists() for e in manifest)
    assert all('/downloads/file_stream/' in e['direct_download_url'] for e in manifest)
    (source / 'SaguaroCensusData+csv.csv').rename(source / 'wrong.csv')
    with pytest.raises(ValueError):
        import_local(root, source)
