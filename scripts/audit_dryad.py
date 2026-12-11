"""Inspect a local Dryad t8vg3 deposit without changing canonical tables."""
import argparse
import hashlib
import json
from pathlib import Path
import re

import pandas as pd


def audit(source, output):
    source, output = Path(source), Path(output)
    files = list(source.glob('*.csv')) + list(source.glob('*.txt'))
    if len(files) != 6:
        raise ValueError('Expected the three CSV files and three README files')
    manifest = []
    for path in sorted(files):
        content = path.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        target = output / 'artifacts' / digest / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() != content:
            raise ValueError(f'Cached artifact integrity failure: {target}')
        target.write_bytes(content)
        manifest.append(dict(filename=path.name, byte_size=len(content), sha256=digest,
                             md5=hashlib.md5(content).hexdigest(),
                             local_filename=target.relative_to(output).as_posix()))

    def read(prefix):
        matches = [p for p in files if p.name.startswith(prefix) and p.suffix == '.csv']
        if len(matches) != 1:
            raise ValueError(f'Expected one CSV matching {prefix}')
        return pd.read_csv(matches[0], dtype=str, keep_default_na=False, encoding='utf-8-sig')

    census = read('SaguaroCensusData')
    growth = read('SaguaroYearHeightGrowth')
    survival = read('HeightClasses1942Survivorship')
    indexed = census.set_index('SAGUAROID')
    if not indexed.index.is_unique:
        raise ValueError('Census SAGUAROID must be unique before reconciling derived heights')
    height_checks = []
    for i, row in growth.iterrows():
        plant, year = row['Saguaro ID'], int(row['Year'])
        field = f'HT{year % 100:02d}INCH'
        if plant not in indexed.index or field not in census.columns:
            height_checks.append(dict(source_row=i + 2, reason='missing source identity or field'))
            continue
        expected = pd.to_numeric(indexed.loc[plant, field], errors='coerce')
        actual = pd.to_numeric(row['Height in Inches'], errors='coerce')
        if pd.isna(expected) or pd.isna(actual) or abs(expected - actual) > 1e-8:
            height_checks.append(dict(source_row=i + 2, saguaro_id=plant,
                                      source_value=indexed.loc[plant, field],
                                      derived_value=row['Height in Inches']))

    heights = [c for c in census if re.fullmatch(r'HT\d{2}INCH', c)]
    codes = {}
    for field in heights:
        values = pd.to_numeric(census[field], errors='coerce')
        codes[field] = values[values <= 0].value_counts().sort_index().to_dict()
    ht42 = pd.to_numeric(census['HT42'], errors='coerce')
    baseline = ht42.value_counts().sort_index()
    year_col = survival.columns[0]
    baseline_row = survival[survival[year_col].eq('1941')].iloc[0]
    count_columns = [c for c in survival if 'count' in c.lower()]
    baseline_matches = all(int(baseline.get(k, 0)) == int(baseline_row[col])
                           for k, col in enumerate(count_columns, 1))
    result = dict(
        dataset_doi='10.5061/dryad.t8vg3', deposit_version='20170729',
        scope='Local assessment only; canonical data and served reports unchanged',
        artifacts=manifest,
        census=dict(rows=len(census), columns=len(census.columns),
                    unique_saguaro_ids=census.SAGUAROID.nunique(),
                    duplicate_plot_plant_pairs=int(census.duplicated(['PLOTID', 'PLANTID']).sum()),
                    plots=census.PLOTID.value_counts().to_dict(),
                    missing_plot_records=census[census.PLOTID.eq('')].to_dict('records'),
                    undocumented_death_codes=census[census.YRDEAD.eq('-9')][
                        ['PLOTID', 'PLANTID', 'SAGUAROID', 'YRADDED', 'YRDEAD', 'CAUSE']].to_dict('records'),
                    alive_2016_sentinel_count=int(census.YRDEAD.eq('-9999').sum()),
                    original_cohort_sentinel_count=int(census.YRADDED.eq('-9999').sum()),
                    original_cohort_without_height_class=int((census.YRADDED.eq('-9999') & ht42.isna()).sum()),
                    nonpositive_inch_values_by_column=codes),
        growth=dict(rows=len(growth), years=sorted(growth.Year.astype(int).unique().tolist()),
                    duplicate_plant_years=int(growth.duplicated(['Saguaro ID', 'Year']).sum()),
                    height_reconciliation_mismatch_count=len(height_checks),
                    height_reconciliation_mismatches=height_checks,
                    interpretation='Derived from census heights; 1981 growth uses exponential interpolation across missing 1982'),
        survivorship=dict(rows=len(survival), first_year=int(survival[year_col].astype(int).min()),
                          last_year=int(survival[year_col].astype(int).max()),
                          census_height_class_baseline_total=int(baseline.sum()),
                          baseline_counts_match_census=baseline_matches,
                          interpretation='Derived cohort summary; preserve 1941 baseline label and fractional survival values'),
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / 'audit.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=Path('data/external/dryad_t8vg3_assessment'))
    args = parser.parse_args()
    result = audit(args.source, args.output)
    print(json.dumps({k: v for k, v in result.items() if k not in ('artifacts', 'census')}, indent=2))
    print(f'Audit and checksummed source copies: {args.output.resolve()}')
