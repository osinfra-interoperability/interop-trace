"""Execute a Sage search through a bundled Snakemake workflow."""

import json
import sys
from importlib.resources import files
from importlib.util import find_spec
from pathlib import Path

from interop_trace.databases import Database
from interop_trace.datasets import Dataset
from interop_trace.downloads import DownloadCache
from interop_trace.workflows._execution import run_command, workflow_result
from interop_trace.workflows.base import WorkflowResult
from interop_trace.workflows.registry import registry
from interop_trace.workflows.sage import SageWorkflow


@registry.register(
    "sage_snakemake",
    summary="Sage search executed with Snakemake",
    documentation="components.md#sage-snakemake",
    paths=("configuration", "executable"),
)
class SageSnakemakeWorkflow(SageWorkflow):
    """Use Sage's settings, downloads and output dialect with a Snakemake rule."""

    def setup(self, *, cache: DownloadCache) -> None:
        if find_spec("snakemake") is None:
            raise RuntimeError(
                "Install Snakemake with: poetry install --extras snakemake"
            )
        super().setup(cache=cache)

    def run(
        self, dataset: Dataset, database: Database, *, output_dir: Path
    ) -> WorkflowResult:
        """Save the complete rule, inputs, command and logs for a fresh execution."""
        output_dir = self._prepare_run(dataset, output_dir)
        snakefile = output_dir / "sage.smk"
        snakefile.write_text(
            files("interop_trace.workflows")
            .joinpath("snakefiles/sage.smk")
            .read_text(),
            encoding="utf-8",
        )
        configuration = output_dir / "pipeline.json"
        configuration.write_text(
            json.dumps(
                {
                    "spectra": [str(path.resolve()) for path in dataset.files],
                    "fasta": str(database.path.resolve()),
                    "settings": str(output_dir / "sage-settings.json"),
                    "command": self._command(dataset, database, output_dir),
                    "cwd": str(self.configuration.resolve().parent),
                    "log": str(output_dir / "sage.log"),
                    "threads": self.threads,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        snakemake = [sys.executable, "-m", "snakemake"]
        run_command(
            [*snakemake, "--version"], output_dir / "snakemake-version.txt", output_dir
        )
        run_command(
            [
                *snakemake,
                "--snakefile",
                str(snakefile),
                "--configfile",
                str(configuration),
                "--cores",
                str(self.threads),
                "--keep-incomplete",
                "--printshellcmds",
                "--executor",
                "local",
                "--workflow-profile",
                "none",
            ],
            output_dir / "snakemake.log",
            output_dir,
        )
        return workflow_result("sage", output_dir)
