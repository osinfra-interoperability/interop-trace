"""Execute a Sage search through a bundled Snakemake workflow."""

import json
from importlib.resources import files
from pathlib import Path

from interop_trace.databases import Database
from interop_trace.datasets import Dataset
from interop_trace.downloads import DownloadCache
from interop_trace.workflows._execution import workflow_result
from interop_trace.workflows._snakemake import require_snakemake, run_snakemake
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
        require_snakemake()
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
        run_snakemake(
            snakefile,
            configuration,
            cores=self.threads,
            cwd=output_dir,
            records=output_dir,
            arguments=["--workflow-profile", "none"],
        )
        return workflow_result("sage", output_dir)
