# saguarodata

Historical scientific datasets rarely retain one schema, sampling protocol, unit system or identifier scheme for decades. `saguarodata` is a Python research-software case study in making those changes explicit and reproducible, using Saguaro National Park monitoring records.

The package discovers official public holdings, preserves original bytes with SHA-256 provenance, inventories every spreadsheet sheet and shapefile layer, builds relational Parquet tables, and applies structural, temporal and spatial validation. Findings retain source lineage and remain review candidates. No anomalies are automatically corrected and no cross-survey cactus identities are invented.

## Rebuild

Python 3.11+; the recorded environment uses Python 3.12. From this repository:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
python -m pip install -e ".[dev]" --no-deps
saguarodata all
python -m pytest -q
```

This installs the recorded dependency versions; the lock was tested with Python 3.12 on Windows. For an unpinned development environment, use `python -m pip install -e ".[dev]"` instead. Network access is needed for discovery and first acquisition. Subsequent downloads verify cached raw bytes. To build entirely offline after acquisition:

```powershell
saguarodata inventory
saguarodata build
saguarodata validate
saguarodata report
```

`saguarodata sources list` prints the cached discovery catalog, discovering sources if none is present. `sources discover` refreshes metadata. `download --refresh` checks upstream bytes again and preserves changed versions. Every command accepts a project directory through the **global** option, e.g. `saguarodata --root C:\code\saguaro_new validate`.

`saguarodata all` and `saguarodata download` always run live discovery, even when the artifact bytes are cached. The four explicit offline commands above do not. A manifest-only checkout downloads missing files from the current upstream holdings; it cannot recover an older version that NPS no longer serves. For exact historical reconstruction, retain the matching raw artifacts along with the manifest, source revision, configuration and dependency lock. The default build selects the latest acquired version per download URL. Acquisition times and build metadata can differ between equivalent runs; byte-identical Parquet output across environments is not promised.

To audit a fresh acquisition against this checkout's existing build:

```powershell
python scripts/check_reproducibility.py
```

This verifies cached hashes, discovers and downloads sources into a separate directory under `data/interim/`, compares upstream artifact hashes with the baseline manifest, rebuilds there, and compares canonical observation, organism, aggregate, vegetation and spatial tables plus validation findings. It leaves the primary data and served reports unchanged. It uses live NPS services and retains its audit files in ignored interim storage.

Verified November 1, 2026: all 25 freshly downloaded artifact hashes matched. The isolated rebuild matched 63,432 organism observations, 3,169 linked organisms, 340 plot summaries, 1,554 vegetation summaries, 86,901 spatial features and 8,412 validation findings. All 32 offline tests passed. See [provenance and reproducibility](docs/provenance.md) for the scope and limitations of this comparison.

## Use the data

```python
import saguarodata as sd

ds = sd.load("data/processed")
print(ds.programs())
print(ds.surveys())
observations = ds.observations(program="historic_plots", year=2010)
linked = observations[observations.organism_id.notna()].iloc[0]
print(ds.history(organism_id=linked.organism_id))
print(ds.provenance(observation_id=linked.observation_id))
print(ds.validation_findings(severity="warning"))
print(ds.validation_findings(severity="warning", finding_category="biological_transition"))
# Every table is also an ordinary pandas DataFrame:
print(ds.table("vegetation_observations"))
```

DuckDB is optional:

```powershell
python -m pip install -e ".[duckdb]"
saguarodata duckdb
```

```python
with ds.duckdb() as conn:
    print(conn.sql("select program_id, count(*) from organism_observations group by 1").df())
```

Geometry is WKB plus an explicit CRS in Parquet/DuckDB; no DuckDB Spatial extension installation is required. Convert known-CRS geometries with GeoPandas/Shapely for spatial queries. Local-coordinate maps with no documented CRS are not treated as geographic data.

## Results and scope

Serve the interactive explorer locally:

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory reports
```

Open http://127.0.0.1:8765/data_quality_report.html. Click through sampling-frame and missingness summaries, linked before/after measurements, individual histories, findings, map positions and source profiles. Filtered CSV and full evidence JSON exports are available. The explorer uses local assets and bundled Tucson boundaries, roads and regional terrain snapshots. Optional live USGS topography and Esri shaded relief add terrain detail as you zoom; plain coordinates uses local assets only. It is regenerated by `saguarodata report` or `saguarodata all`; a [static fallback](reports/data_quality_report_static.html) remains available. See [interaction and interpretation details](docs/interactive_report.md).

On **Spatial view**, saguaro icons use progressively darker greens for one through four distinct survey rounds. Hollow gray cacti mean individual history is unknown. Hover shows exact counts and years; page year filters do not change the full-history count. Use **Tucson region** for the park/city overview, **Fit selected records** for the filtered cacti, and the layer checkboxes for roads, boundaries and labels. Topographic contours describe ground elevation; cactus height is a separate measurement.

**Photos & original sources** links to NPS/USGS historical landscape photography and 548 iNaturalist photos from 300 observations in the separate morphology pilot. Search photo IDs, observation IDs or photographer attribution, filter licenses, and export original-source links as CSV. The app does not download or embed these photographs. Nine physical NPS source rows mention photos without supplying verified image URLs; these references open their observation evidence and original workbook. No photo-to-NPS-individual crosswalk is inferred. See [photo sources and link metadata](docs/photo_sources.md).

The bundled map context is part of the source assets. `saguarodata all` does not refresh it. To refresh it separately, follow the cache and acquisition instructions in [Geographic context and terrain](docs/interactive_report.md#geographic-context-and-terrain), then run `saguarodata report`. Live terrain images are contextual and are not reproducible historical research inputs.

Optional browser checks require Playwright and an installed Microsoft Edge browser, plus the running HTTP server:

```powershell
python -m pip install playwright
python scripts/check_explorer.py
```

[Build results](reports/results.md) contain counts, rule frequencies, ten source-linked examples, limitations and supported conference claims. [Source inventory](reports/source_inventory.md) enumerates all parsed sheets/layers; its Parquet counterpart includes per-column missingness, inferred types, categories, candidate IDs and units.

The acquired public records cover Census, Historic Plots, Section17, vegetation subplots, plot boundaries/corners, and Ecotone. The Census workbook includes core and auxiliary sampling frames; they remain distinct. `plot_observations` preserves aggregate representations, normalized source count estimates and densities. The 1990 Census contains density-derived fractional estimates, not individual cactus records. Historic's shared rows support individual histories **except plot 71G**, where the original report explicitly documents failed tracking. Source duplicate identifiers further restrict temporal checks. Section17 has no verified cross-round individual crosswalk.

Vegetation 1990 workbook sheets are header-only. Its historical mapped attributes are preserved in `spatial_features`; the 2000/2010 tabular summaries are in `vegetation_observations`. These representations are not appended as independent duplicate measurements. Two 2020 Census reports were downloaded, but no raw individual workbook was exposed by the inspected holdings. Historic's coordinate columns are a shared source location, not independent GPS measurements in every year: this dataset cannot support a real temporal-displacement result.

Finding category distinguishes integrity violations, semantic contradictions, biological transitions, data-quality warnings and information; severity remains a separate review priority. Observation drawers show temporal pairs side by side with original notes, status basis, measurements and Verify context. The Historic Verify cell is shared by several survey rounds, not evidence of independent per-year verification. Descriptive notes do not become formal life/death status.

The executed [temporal interpretation](reports/temporal_interpretation.md) includes per-rule context counts and source-checked L130/L167 histories, with CSV/JSON companions. The current build has 502 temporal findings, including 94 height decreases, 226 arm decreases and zero explicit dead-to-alive contradictions. Decreases can reflect real breakage; positive height after death can describe a standing dead cactus. No finding automatically proves a source error or ecological conclusion. Unresolved cover units, inferred Historic height units, ambiguous zero heights, missing spatial references, inconsistent plot descriptions and dated notes remain visible limitations. See [protocol evidence](docs/protocol_differences.md), [canonical schema](docs/canonical_model.md), [validation rules](docs/validation_rules.md), [provenance](docs/provenance.md), and [research notes](docs/research_notes.md).

## Synthetic intervention benchmark and evidence graph

The project compares conventional validation with identity, temporal, spatial and
provenance context using 30 deterministic synthetic intervention scenarios. Trials
run on isolated canonical copies, subtract unchanged-cohort findings, and preserve
ground truth and detector outcomes. Results are benchmark evidence, not ecological
conclusions or estimates of natural source-error prevalence.

`scenario_semantics` separates integrity interventions, plausible biological transitions, semantic contradictions and statistical anomalies in configuration, truth and results. Height/arm loss is screened without calling it intrinsically invalid. The legacy corruption CLI and ID fields remain supported; TEMPORAL_RESURRECTION input aliases resolve to TEMPORAL_STATUS_CONTRADICTION, the warning emitted for conflicting explicit dead/alive records.

```powershell
saguarodata validate
saguarodata benchmark corruption --seeds 1,2,3 --count 100 --sample-size 1200
saguarodata benchmark corruption --seed 42 --count 30 --sample-size 1200 --intensity 0.25 --append
saguarodata benchmark report
saguarodata lineage build
saguarodata lineage export --format graphml
saguarodata lineage trace --observation-id fbc090fb9c5184f1043c1027 --field height_m
saguarodata report
```

Run validation **before** the benchmark and graph build; do not change the normal
processed tables while either is running. `--sample-size 0` benchmarks the entire
corpus. Count controls independent injected trials, not simultaneous damage density.
The real-data provenance audit found 9,296 status traces naming an absent source
column; these are mapping review findings, with no source or canonical value
silently repaired. Total findings after the added checks: 17,708.

```python
graph = ds.lineage_graph()
trace = graph.trace_field(observation_id, "height_m")
finding = ds.validation_findings().query("rule_id == 'TEMPORAL_SHRINKAGE'").iloc[0]
evidence = graph.trace_finding(finding.finding_id)
```

Observation drawers offer **Explore executable evidence lineage**; finding cards
offer **Trace finding evidence**, including explicitly referenced prior records.
The graph uses typed local tables and streaming exports, with no graph server or
new runtime dependency. Canonical/provenance tables remain authoritative.

Read [benchmark methods](docs/corruption_benchmark.md), [graph semantics and gaps](docs/lineage_graph.md),
[executed benchmark results](reports/corruption_benchmark.md), and
[executed lineage coverage](reports/lineage_summary.md). Large benchmark/graph files
live under ignored `data/benchmark/` and `data/lineage/`; small reports can be tracked.

## Repository contents

Track `src/` (including bundled map JSON/JPEG assets), `configs/`, `tests/`, `scripts/`, `docs/`, `notebooks/`, `.gitignore`, `pyproject.toml`, `requirements-lock.txt`, `README.md`, `LICENSE`, `CITATION.cff`, and `data/raw/manifest.json`. The small generated `data/processed/build_metadata.json`, static report, results, inventory and repository-tree snapshots can also be retained as review evidence; regenerate them when source inputs or relevant code change.

`.gitignore` excludes environments, wheel/build caches, original raw artifact directories, interim/external downloads, processed Parquet/DuckDB, server logs and generated interactive assets. It also excludes `reports/data_quality_report.html`, whose `reports/explorer/` data is generated locally. A fresh checkout must run the rebuild before serving the interactive app. The tracked static fallback can be read without that generated data. Original downloaded data should be backed up outside Git if historical byte recovery matters.

```text
configs/                 source discovery, collection semantics, validation thresholds
data/raw/manifest.json   checksummed artifact/version manifest; original files untracked
data/interim/            discovery pages, report text, extracted spatial layers
data/processed/          canonical Parquet, schema history, build metadata, optional DuckDB
docs/                    evidence, model, validation and provenance documentation
notebooks/               four reproducible API/report examples
reports/                 inventory, quality report, results, source catalog and tree
scripts/                 development reconnaissance/bootstrap utilities
src/saguarodata/
  acquisition/           public holding discovery and immutable downloads
  ingest/                explicit Excel, spatial and program-specific adapters
  model/                 canonical contracts
  normalize/             units, missing reasons and identifiers
  validation/            structural, temporal and spatial finding engine
  api/                   pandas access and optional DuckDB
  reports/               standalone HTML and machine-readable results
  pipeline.py            relational build and transformation lineage
  schema_history.py      source snapshots and explicit schema-evolution changes
  cli.py                 complete command-line pipeline
tests/                   offline unit/integration tests with synthetic acquisition
```

Full file listing: [repository tree](reports/repository_tree.txt). Software is MIT licensed; upstream data/reports retain their own rights. Cite both the software and the NPS sources used in your build.


## Dryad annual Section 17 study

Import the six files of the Orum, Ferguson & Mihail deposit (Dryad DOI
[10.5061/dryad.t8vg3](https://datadryad.org/dataset/doi:10.5061/dryad.t8vg3),
20170729 version, CC0) from a local directory:

```powershell
python -m saguarodata.cli import-dryad --source "E:\code2\saguaro_data_75years\doi_10_5061_dryad_t8vg3__v20170729"
python -m saguarodata.cli inventory
python -m saguarodata.cli build
python -m saguarodata.cli validate
python -m saguarodata.cli report
```

Raw files and all three READMEs are copied with SHA-256 provenance. The program
`orum_section17_annual` has study-scoped SAGUAROID identities. Measurements are
unpivoted only for populated source years, not expanded into an annual status
panel. Inches and feet convert to meters; negative codes and ambiguous zeros
never become continuous heights. Class values remain source classes, without
midpoint conversion. YRDEAD supports death status in that year and the -9999
sentinel supports alive status at study end only; it does not manufacture annual
observations. Demographic fields, both estimated germination-year models, nurse
plants and original causes remain in `dryad_demographics` with source-row lineage.
Three YRDEAD=-9 records and the missing-plot record remain review records there,
excluded from canonical measurements. No missing plot is silently inferred.

`dryad_growth_reference` and `dryad_survivorship_reference` retain the two derived
products separately; their rows are not additional field observations. Growth
includes interpolation across missing 1982, and survival percentages are stored
as original fractions. `plot_relationships` links exact grid labels B2, B7, C7,
F2, F3 and F5 to Section 17 while preserving separate program identities. These
sampling frames overlap: do not sum population totals or infer cross-program
individual identity. Plot geometry is not copied into individual coordinates.

Run `python scripts/audit_dryad.py --source PATH` to reproduce the height and
baseline-summary reconciliation. The audit currently reconciles all 9,300 growth
heights and the 1,437-plant baseline. This does not establish that every growth
calculation or every subsequent survival summary is correct. The existing
benchmark and lineage graph must be rebuilt after canonical data change before
using them against this expanded corpus.


## Docker Compose hosting

The default Compose service is a static Nginx web server. The Python pipeline is
an explicit one-off tool; web startup never downloads data or rebuilds a report.
Both use separate images, and only published reports are mounted into Nginx.
Run from the repository root with Docker Compose v2:

```sh
docker compose build
# With an existing local canonical build:
docker compose run --rm pipeline report
docker compose run --rm pipeline publish --destination /publish
docker compose up -d web
```

If Docker cannot traverse a restricted Windows cache directory even with the
build ignore rules, use `python scripts/build_containers.py` instead of
`docker compose build`; it builds the same image tags from a minimal temporary
context.

Open http://127.0.0.1:8080/. For a fresh checkout, first acquire/import the source
files, then run `inventory`, `build`, and `validate` through the pipeline service
before `report`. For example, put the six Dryad deposit files in
`imports/dryad/` and run:

```sh
docker compose run --rm pipeline import-dryad --source /imports/dryad
docker compose run --rm pipeline download
docker compose run --rm pipeline inventory
docker compose run --rm pipeline build
docker compose run --rm pipeline validate
docker compose run --rm pipeline report
docker compose run --rm pipeline publish --destination /publish
```

NPS acquisition needs network access. Cached `inventory`, `build`, `validate`,
and `report` are offline commands. `download` does not acquire the Dryad deposit;
its local import remains explicit. Keep backups of raw artifacts and manifests.
The Linux pipeline image installs the dependency lock on Python 3.12. Its bind
mounts persist `data/` and `reports/`, use `configs/` and `imports/` read-only,
and publish to `published/`. No source data or local credentials are baked into
either image. Rebuild the pipeline image after changing package code.

`WEB_PORT` changes port 8080; `WEB_BIND` defaults to 127.0.0.1. For a hosted
reverse proxy, put the service on the proxy's Docker network, or explicitly set
`WEB_BIND=0.0.0.0` to expose the selected port. Configure your existing proxy for
TLS and forward to this web service. These files do not configure a domain or TLS.

Each publication copies a completed report into an immutable release directory
and atomically replaces the small entry page. In-flight readers keep using their
release's assets. JSON, JavaScript, CSS and HTML have precompressed gzip versions;
Nginx serves gzip to clients that accept it, with immutable caching for release
URLs and no-store on the entry page. A failed publication leaves the previous
entry page intact. Old releases remain available; remove them only after deciding
that old links and browser sessions no longer need them. Disk use grows per
publication. `published/` and `imports/` are deliberately ignored by Git.

Report generation and publication share `reports/.export.lock`; a failed report
leaves `reports/.incomplete` and cannot be published until a successful rerun.
If a process is killed, check that no report/publish process remains before
manually removing its stale lock. Do not mutate canonical inputs during a report
build. Run graph generation separately when required:

```sh
docker compose run --rm pipeline lineage build
```

The evidence exporter stages records in temporary SQLite storage and writes
one graph at a time. Repeated organism source rows are shared; the browser loads
source-column profiles only when opened, bounds evidence caches, and reuses
filtered scopes across tab changes. The main observation/finding index still
loads into browser memory; gzip reduces transfer size, not decoded memory. An API
with paginated queries remains a separate future option for larger corpora.

To publish without Docker, use `saguarodata publish --destination PATH` after a
successful report. For local Python HTTP serving, uncompressed JSON remains
available alongside gzip files.
