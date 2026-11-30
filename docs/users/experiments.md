# Configure experiments

Experiment YAML files live directly in `experiments/`. Each can contain several
experiments with globally unique IDs. Reusable component settings live in
`experiments/components/`; native workflow settings live in `experiments/settings/`.

Each experiment selects one dataset, database, workflow and required benchmark.
A dataset can contain several measurements. For example, `simple.yaml` contains:

```yaml
components:
  datasets: components/datasets.yaml
  databases: components/databases.yaml
  workflows: components/workflows.yaml
  benchmarks: components/benchmarks.yaml

experiments:
  - id: erwinia_sage
    dataset: erwinia_tmt
    database: erwinia_and_spikes
    workflow: sage_erwinia_tmt
    benchmark: erwinia_spike_peptides
    acceptance:
      expected_recovery_at_threshold:
        min: 1.0
```

## Component profiles

Each component reference names a profile in the corresponding component file.
Profiles select a registered `type` and implementation-specific `parameters`:

```yaml
erwinia_and_spikes:
  type: uniprot
  metadata:
    biotools: uniprotkb
  parameters:
    query: >-
      (organism_id:218491) OR (accession:P00924) OR (accession:P02769)
      OR (accession:P00489) OR (accession:P62894)
    format: fasta
```

Reuse a profile across experiments, or add a profile for different settings.
Paths resolve relative to the YAML file containing them. Workflow search settings
remain in native files, such as Sage JSON. See [components](components.md) for
parameters and supported formats; the runner does not convert inputs or generate
all possible component combinations.

Optional `metadata.biotools` names the public entry for a resource or tool,
separately from its scientific parameters. New runs save these references for
selected datasets, databases and workflows; benchmark descriptions are excluded.
The selected file, query and native settings remain experiment configuration.

## Snakemake projects

There are two ways to add a Snakemake workflow:

- **Supply a project:** use `type: snakemake` and configure its inputs and outputs;
  no new Python adapter is needed.
- **Write a Python adapter:** register an implementation that prepares and invokes
  bundled rules, as [`sage_snakemake`](components.md#sage-snakemake) does. Use this
  when the integration needs custom Python setup or configuration logic.

The supplied-project example in `components/workflows.yaml` is:

```yaml
sage_snakemake_erwinia_tmt:
  type: snakemake
  parameters:
    project: ../settings/sage
    snakefile: Snakefile
    configuration: snakemake.yaml
    cores: 2
    inputs:
      spectra: dataset.files
      fasta: database.path
      cache: cache.directory
    result:
      format: sage
      files:
        results.sage.tsv: results/results.sage.tsv
        results.json: results/results.json
```

The project contains the Snakefile and native settings. The adapter supplies
`spectra`, `fasta` and `cache`; the Snakefile downloads or reuses Sage and produces
the named outputs. Evaluation receives them in the `sage` dialect. See the
[first experiment](first-experiment.md#run-through-a-supplied-snakefile) for commands.
Other projects can use their own configuration, dependency deployment and targets.

Input bindings overwrite the selected native settings. Dotted keys address nested
settings: `samples.files: dataset.files` sets `config["samples"]["files"]` to the
prepared file paths. A binding to `dataset.sample_metadata` requires the dataset
to supply that file. Otherwise, sample sheets can be supplied within the project
and referenced by its native configuration; the adapter does not generate them.

The pipeline keeps responsibility for interpreting its inputs and declaring its
tools. Conda or Apptainer must be installed separately when selected. Other
parameters, including optional native Snakemake arguments, are listed under
[components](components.md#snakemake).

## Acceptance criteria

Optional `acceptance` entries set inclusive, finite numeric `min` and/or `max`
bounds on named benchmark metrics. In the example, classification requires full
reference-peptide recovery at the configured confidence threshold.

Evaluation produces metrics; classification checks the saved criteria against
them. Passing means those criteria were met, not that all results are
scientifically correct. Missing criteria or unavailable metrics leave the outcome
unknown unless an error or another failed criterion establishes failure.

## Selection and validation

```bash
poetry run interop-trace experiments
poetry run interop-trace run erwinia_sage --check
poetry run interop-trace run --all --check
```

Selection uses IDs, not filenames. Pass several IDs to run them in that order,
or `--all` to use filename order followed by experiment order within each file.
Discovery reads only immediate `*.yaml` and `*.yml` files. Use `--directory` for
another experiment folder.

The complete catalogue is validated before selection. `--check` validates YAML,
references, parameters and criteria without downloads or native-tool execution;
it does not establish remote availability or scientific compatibility.

A created run saves the YAML and criteria it uses. Editing configuration affects
new runs. Native settings and input paths remain references until execution.
See [CLI commands](usage.md) or the [local interface](interface.md) to run and assess.
