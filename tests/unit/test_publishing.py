import gzip
import json
import pytest
from saguarodata.reports.publish import publish
from saguarodata.reports.storage import report_lock


def complete_report(root):
    folder=root/'reports'
    (folder/'explorer').mkdir(parents=True)
    for name in ['manifest.json','data.json','sources.json']:
        (folder/'explorer'/name).write_text('{}')
    for name in ['app.js','app.css']:
        (folder/'explorer'/name).write_text('test')
    (folder/'data_quality_report.html').write_text('complete report')
    return folder


def test_publication_preserves_previous_release_and_compresses(tmp_path):
    root=tmp_path/'project'
    report=complete_report(root)
    destination=tmp_path/'published'
    first=publish(root,destination)
    first_path=destination/'releases'/first['release']
    assert gzip.decompress((first_path/'explorer/data.json.gz').read_bytes())==b'{}'
    (report/'data_quality_report.html').write_text('second report')
    second=publish(root,destination)
    assert second['release'] in (destination/'index.html').read_text()
    assert (first_path/'data_quality_report.html').read_text()=='complete report'
    previous=(destination/'index.html').read_bytes()
    (report/'.incomplete').touch()
    with pytest.raises(ValueError):
        publish(root,destination)
    assert (destination/'index.html').read_bytes()==previous


def test_publication_cannot_overlap_report_or_publish_into_source(tmp_path):
    root=tmp_path/'project'
    complete_report(root)
    with report_lock(root):
        with pytest.raises(RuntimeError):
            publish(root,tmp_path/'published')
    with pytest.raises(ValueError):
        publish(root,root/'reports/published')
    assert not (root/'reports/.export.lock').exists()
