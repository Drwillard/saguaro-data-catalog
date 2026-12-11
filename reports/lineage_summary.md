# Lineage graph summary

Derived evidence-flow node/edge tables; canonical tables and the raw manifest remain authoritative. SQLite is a local index over typed tables, not an external graph service. Parquet exports are the portable graph representation.

| Node type | Count |
|---|---:|
| canonical_field | 4,099,356 |
| canonical_observation | 177,542 |
| organism | 5,517 |
| plot | 616 |
| source_artifact | 31 |
| source_field | 236,464 |
| source_reference | 16 |
| source_row | 147,673 |
| source_sheet | 766 |
| survey_event | 66 |
| transformation | 315,247 |
| validation_finding | 31,222 |

| Edge type | Count |
|---|---:|
| belongs_to | 4,099,356 |
| contains | 384,903 |
| contributes | 549 |
| derives | 334,489 |
| geometry_for | 165 |
| has_observation | 215,986 |
| references | 31 |
| represents | 177,542 |
| row_lineage_only | 3,764,867 |
| transformed_by | 276,681 |
| triggered | 31,222 |
| uncollected_or_unmapped_input | 38,566 |
| validated_by | 34,338 |

## Provenance coverage

- observations: 90,641
- observations_row_lineage_complete: 90,641
- expected_normalized_fields: 299,797
- normalized_fields_with_transformation: 299,797
- normalized_fields_with_verified_source_mapping: 290,501
- observations_complete_field_lineage: 81,345
- observations_all_expected_transforms: 90,641
- canonical_fields_without_explicit_mapping: 3,243,461
- findings: 31,222
- findings_complete_source_row_lineage: 31,222
- findings_complete_evidence_lineage: 6,347

Orphan edges: 0; longest recorded evidence-flow path: 8 edges; nodes without a resolved acyclic depth: 0.

Row-lineage completeness means an existing manifest artifact, inventoried sheet/layer and physical source row are recorded. Transformation coverage is measured separately for explicitly normalized fields. Other canonical fields retain source-row lineage only; no cell-level transformation is invented. Coverage is not proof that the recorded source values are correct.

## Example observation traces

- `ef61b89ddc3093bbfadf36df`
- `1182fbd52e7e57b5e7c5cbae`
- `b45230de82354ce6b5881656`

## Executed temporal finding trace

Finding `da7a103cd6d8ed6e4c574ef4` (`TEMPORAL_SHRINKAGE`) has 120 nodes and 210 edges in its upstream evidence slice.

Canonical records (including boundary context): `spatial_features/e25ddc69682f4e9c19d738fa`, `organism_observations/b2948765148316bd69993086`, `organism_observations/8d23997dd017594d7091a10c`

The trace includes each explicit contributing observation, its canonical fields, recorded transformations, source cells/rows, sheets, artifact SHA and NPS reference. Shared-row observations can legitimately converge on the same source row; this is not independent repeated GPS evidence.

Provenance-integrity findings are separately identifiable by `PROVENANCE_` rule IDs. Scientific findings remain review candidates, not verified errors. See `docs/lineage_graph.md` for semantics, expected transformation fields and remaining gaps.
