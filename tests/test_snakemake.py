"""Exercise supplied projects through the real optional Snakemake engine."""

import json
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from interop_trace.databases import Database
from interop_trace.datasets import Dataset
from interop_trace.downloads import DownloadCache
from interop_trace.errors import (
    ConfigurationError,
    MissingInputError,
    MissingOutputError,
    MissingSoftwareError,
)
from interop_trace.workflows import SnakemakeWorkflow
from interop_trace.workflows.registry import registry


def test_missing_engine_reports_environment_requirement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("interop_trace.workflows._snakemake.find_spec", lambda _: None)
    workflow = SnakemakeWorkflow(
        tmp_path, result={"format": "native", "files": {"table": "result.tsv"}}
    )
    with pytest.raises(MissingSoftwareError, match="poetry install --extras snakemake"):
        workflow.setup(cache=DownloadCache(tmp_path / "cache"))


@pytest.mark.parametrize(
    "settings,bindings,error",
    [
        ("[", {}, ConfigurationError),
        ("[]", {}, ConfigurationError),
        ("samples: text", {"samples.files": "dataset.files"}, ConfigurationError),
        ("{}", {"sheet": "dataset.sample_metadata"}, MissingInputError),
    ],
)
def test_invalid_settings_and_missing_inputs(
    tmp_path: Path, settings: str, bindings: dict[str, str], error: type[Exception]
) -> None:
    project = tmp_path / "source"
    project.mkdir()
    (project / "config.yaml").write_text(settings)
    workflow = SnakemakeWorkflow(
        project,
        configuration="config.yaml",
        inputs=bindings,
        result={"format": "native", "files": {"table": "result.tsv"}},
    )
    with pytest.raises(error):
        workflow.run(
            Dataset(()),
            Database(tmp_path / "db", "native"),
            output_dir=tmp_path / "output",
        )


@pytest.mark.parametrize("mode", ["success", "command-failure", "missing-result"])
def test_project_execution_and_evidence(tmp_path: Path, mode: str) -> None:
    pytest.importorskip("snakemake")
    project = tmp_path / "pipeline with spaces"
    (project / "rules").mkdir(parents=True)
    (project / "scripts").mkdir()
    (project / "Snakefile").write_text('include: "rules/search.smk"\n')
    (project / "rules/search.smk").write_text(
        "rule search:\n"
        '    input: spectra=config["samples"]["files"],\n'
        '           fasta=config["reference"], sheet=config["sheet"]\n'
        '    output: "results/native.tsv"\n'
        '    script: "../scripts/search.py"\n'
    )
    (project / "scripts/search.py").write_text(
        "import json\nfrom pathlib import Path\n"
        "Path(snakemake.output[0]).write_text(json.dumps(snakemake.config))\n"
        "print('pipeline diagnostic', flush=True)\n"
        "if snakemake.config['mode'] == 'command-failure':\n"
        "    raise RuntimeError('intentional tool error')\n"
    )
    settings = f"label: original setting\nmode: {mode}\nsamples:\n  keep: true\n"
    (project / "config.yaml").write_text(settings)
    spectra, fasta, sheet = (tmp_path / name for name in ("a file.mgf", "db", "sheet"))
    for path in (spectra, fasta, sheet):
        path.write_text("input")
    workflow = registry.create(
        "snakemake",
        {
            "project": project.name,
            "snakefile": "Snakefile",
            "configuration": "config.yaml",
            "inputs": {
                "samples.files": "dataset.files",
                "reference": "database.path",
                "sheet": "dataset.sample_metadata",
                "cache": "cache.directory",
            },
            "result": {
                "format": "example-native",
                "files": {
                    "table": "missing.tsv"
                    if mode == "missing-result"
                    else "results/native.tsv"
                },
            },
            "targets": ["results/native.tsv"],
            "arguments": ["--latency-wait", "0"],
        },
        base_dir=tmp_path,
    )
    assert isinstance(workflow, SnakemakeWorkflow)
    workflow.setup(cache=DownloadCache(tmp_path / "cache"))
    output = tmp_path / "run with spaces"
    dataset, database = Dataset((spectra,), sheet), Database(fasta, "anything")
    if mode == "success":
        result = workflow.run(dataset, database, output_dir=output)
        assert result.format == "example-native"
        assert result.files == {"table": output / "project/results/native.tsv"}
        with pytest.raises(FileExistsError):
            workflow.run(dataset, database, output_dir=output)
    else:
        error = (
            subprocess.CalledProcessError
            if mode == "command-failure"
            else MissingOutputError
        )
        with pytest.raises(error):
            workflow.run(dataset, database, output_dir=output)
    saved = json.loads((output / "snakemake-config.json").read_text())
    assert saved["samples"] == {"keep": True, "files": [str(spectra)]}
    assert saved["reference"] == str(fasta)
    assert saved["sheet"] == str(sheet)
    assert saved["cache"] == str(tmp_path / "cache")
    assert saved["label"] == "original setting"
    assert json.loads((output / "project/results/native.tsv").read_text()) == saved
    assert "pipeline diagnostic" in (output / "snakemake.log").read_text()
    assert (output / "snakemake-version.txt").read_text().strip()
    command = json.loads((output / "snakemake.command.json").read_text())
    assert command["cwd"] == str(output / "project")
    assert command["command"][-2:] == ["--", "results/native.tsv"]
    assert (output / "project/config.yaml").read_text() == settings
    assert not (project / "results").exists()


def test_deployment_and_native_options_are_forwarded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    execute = Mock()
    monkeypatch.setattr("interop_trace.workflows._snakemake.run_command", execute)
    project = tmp_path / "source"
    project.mkdir()
    workflow = SnakemakeWorkflow(
        project,
        result={"format": "native", "files": {"table": "result.tsv"}},
        cores=3,
        deployment="conda",
        arguments=["--profile", "cluster"],
        targets=["result.tsv"],
    )
    with pytest.raises(MissingOutputError, match="result file"):
        workflow.run(
            Dataset(()),
            Database(tmp_path / "db", "native"),
            output_dir=tmp_path / "output",
        )
    command = execute.call_args.args[0]
    assert command[command.index("--cores") + 1] == "3"
    assert command[-6:] == [
        "--software-deployment-method",
        "conda",
        "--profile",
        "cluster",
        "--",
        "result.tsv",
    ]
