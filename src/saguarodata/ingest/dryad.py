"""Dryad t8vg3: measured years only; derived products remain separate."""
import re
import pandas as pd
from .common import observation, lineage
from ..normalize.identifiers import stable_id

PROGRAM = 'orum_section17_annual'


def ingest(entry, frame):
    observations, demographics = [], []
    for index, row in frame.iterrows():
        identity = stable_id(PROGRAM, row['SAGUAROID'])
        source = lineage(entry, 'csv', index + 2)
        excluded = row['YRDEAD'] == '-9'
        review = excluded or not row['PLOTID']
        demographics.append(dict(**source, organism_id=identity, program_id=PROGRAM,
            source_individual_id=row['SAGUAROID'], inclusion_status='review_required' if review else 'source_record',
            **row.to_dict()))
        # Review records are retained in demographics, never silently repaired or pooled.
        if review:
            continue
        fields = {}
        for column, value in row.items():
            match = re.fullmatch(r'(HT|ARMS)(\d{2}|\d{4})(INCH|FEET|CL)?', column)
            if not match or value == '':
                continue
            kind, year, unit = match.groups()
            year = int(year)
            year = (1900 + year if year >= 42 else 2000 + year) if year < 100 else year
            fields.setdefault(year, {})[column] = value
        for year, values in sorted(fields.items()):
            inch = next((c for c in values if c.endswith('INCH')), None)
            feet = next((c for c in values if c.endswith('FEET')), None)
            height = inch or feet
            arms = next((c for c in values if c.startswith('ARMS')), None)
            cls = next((c for c in values if c.startswith('HT') and c != height and not c.endswith(('INCH', 'FEET'))), None)
            obs = observation(entry, 'csv', index + 2, row, PROGRAM, year, row['PLOTID'],
                height, arms, 'in' if inch else ('ft' if feet else None),
                'documented' if height else 'unknown', individual=identity)
            obs.update(source_individual_id=row['SAGUAROID'], source_plot_id=row['PLOTID'],
                height_source_column=height, arms_source_column=arms,
                height_class_raw=row[cls] if cls else '', height_class_source_column=cls,
                needs_review=False)
            if height:
                number = float(row[height])
                if number <= 0:
                    obs['height_m'] = None
                    obs['height_missing_reason'] = ('height_class_code' if number in (-2,-3,-4,-5)
                        else 'not_measurable' if number == -9 else 'unresolved_source_code_or_zero')
                    obs['needs_review'] = number not in (-2,-3,-4,-5,-9)
                    if number in (-2,-3,-4,-5):
                        obs['height_class_raw'] = str(int(-number))
                        obs['height_class_source_column'] = height
            if arms and float(row[arms]) < 0:
                obs.update(arm_count=None, arm_count_missing_reason='unresolved_source_code', needs_review=True)
            # YRDEAD is a shared life-history field, not independent annual status observations.
            obs.update(status_raw=row['YRDEAD'], status_source='unknown')
            if row['YRDEAD'] == str(year):
                obs.update(status='dead', status_source='life_history_death_year')
            elif year == 2016 and row['YRDEAD'] == '-9999':
                obs.update(status='alive', status_source='life_history_alive_at_study_end')
            observations.append(obs)
    return observations, demographics
