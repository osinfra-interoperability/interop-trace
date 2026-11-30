"""Run supplied Snakemake projects without pipeline-specific Python adapters."""

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from interop_trace.databases import Database
from interop_trace.datasets import Dataset
from interop_trace.downloads import DownloadCache
from interop_trace.errors import (
    ConfigurationError,
    MissingInputError,
    MissingOutputError,
)
from interop_trace.workflows._snakemake import require_snakemake, run_snakemake
from interop_trace.workflows.base import WorkflowResult
from interop_trace.workflows.registry import registry


@registry.register(
    "snakemake",
    summary="Supplied Snakemake projects with native configuration and results",
    documentation="components.md#snakemake",
    paths=("project",),
)
@dataclass
class SnakemakeWorkflow:
    """Connect prepared inputs to a project's config and expose its native files.

    Project paths are relative to ``project``. Input keys use dot-separated
    configuration paths; values select ``dataset.files``,
    ``dataset.sample_metadata``, ``database.path`` or ``cache.directory``.
    Result settings contain
    ``format`` and a ``files`` mapping from evaluator roles to project paths.
    """

    project: Path
    result: dict[str, Any]
    snakefile: str = "workflow/Snakefile"
    configuration: str | None = None
    cores: int = 2
    deployment: str | None = None
    inputs: dict[str, str] = field(default_factory=dict)
    targets: list[str] = field(default_factory=list)
    arguments: list[str] = field(default_factory=list)
    _cache: Path | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if type(self.cores) is not int or self.cores < 1:
            raise ConfigurationError("Snakemake cores must be a positive integer.")
        if self.deployment not in {None, "conda", "apptainer"}:
            raise ConfigurationError("Snakemake deployment must be conda or apptainer.")
        if not isinstance(self.inputs, dict) or any(
            not isinstance(key, str)
            or not all(key.split("."))
            or value
            not in {
                "dataset.files",
                "dataset.sample_metadata",
                "database.path",
                "cache.directory",
            }
            for key, value in self.inputs.items()
        ):
            raise ConfigurationError(
                "Snakemake inputs must map config keys to prepared inputs."
            )
        if (
            not isinstance(self.result, dict)
            or set(self.result) != {"format", "files"}
            or not isinstance(self.result["format"], str)
            or not self.result["format"].strip()
            or not isinstance(self.result["files"], dict)
            or not self.result["files"]
        ):
            raise ConfigurationError(
                "Snakemake result requires a format and named files."
            )
        for name, path in self.result["files"].items():
            if not isinstance(name, str) or not name.strip():
                raise ConfigurationError(
                    "Snakemake result file names must be nonempty strings."
                )
            _project_path(self.project, path)
        _project_path(self.project, self.snakefile)
        if self.configuration is not None:
            _project_path(self.project, self.configuration)
        for values in (self.targets, self.arguments):
            if not isinstance(values, list) or any(
                not isinstance(value, str) for value in values
            ):
                raise ConfigurationError(
                    "Snakemake targets and arguments must be string lists."
                )

    def setup(self, *, cache: DownloadCache) -> None:
        """Check the engine; Snakemake handles the project's declared software."""
        require_snakemake()
        self._cache = cache.root

    def run(
        self, dataset: Dataset, database: Database, *, output_dir: Path
    ) -> WorkflowResult:
        """Execute a saved project copy, retaining evidence even if execution fails."""
        project = self.project.resolve()
        output_dir = output_dir.resolve()
        if output_dir.is_relative_to(project):
            raise ConfigurationError(
                "Snakemake output directory must be outside its project."
            )
        output_dir.mkdir(parents=True, exist_ok=False)
        working = output_dir / "project"
        shutil.copytree(
            project,
            working,
            ignore=shutil.ignore_patterns(".git", ".snakemake", "__pycache__"),
        )
        configuration = output_dir / "snakemake-config.json"
        configuration.write_text(
            json.dumps(self._configuration(working, dataset, database), indent=2)
            + "\n",
            encoding="utf-8",
        )
        arguments = list(self.arguments)
        if self.deployment:
            arguments = ["--software-deployment-method", self.deployment, *arguments]
        run_snakemake(
            _project_path(working, self.snakefile),
            configuration,
            cores=self.cores,
            cwd=working,
            records=output_dir,
            arguments=arguments,
            targets=self.targets,
        )
        named = {
            name: _project_path(working, path)
            for name, path in self.result["files"].items()
        }
        for path in named.values():
            if not path.is_file():
                raise MissingOutputError(f"Snakemake result file not found: {path}")
        return WorkflowResult(self.result["format"], named)

    def _configuration(
        self, project: Path, dataset: Dataset, database: Database
    ) -> dict[str, Any]:
        try:
            configuration = (
                yaml.safe_load(_project_path(project, self.configuration).read_text())
                if self.configuration is not None
                else {}
            )
        except yaml.YAMLError as error:
            raise ConfigurationError(
                f"Invalid Snakemake configuration {self.configuration}: {error}"
            ) from error
        if not isinstance(configuration, dict):
            raise ConfigurationError("Snakemake configuration must be a mapping.")
        sources = {
            "cache.directory": str(self._cache) if self._cache is not None else None,
            "dataset.files": [str(path.resolve()) for path in dataset.files],
            "database.path": str(database.path.resolve()),
            "dataset.sample_metadata": (
                str(dataset.sample_metadata.resolve())
                if dataset.sample_metadata
                else None
            ),
        }
        for key, source in self.inputs.items():
            if sources[source] is None:
                raise MissingInputError(f"Snakemake input {source!r} is unavailable.")
            current = configuration
            *parents, leaf = key.split(".")
            for parent in parents:
                current = current.setdefault(parent, {})
                if not isinstance(current, dict):
                    raise ConfigurationError(
                        f"Snakemake config path {key!r} is not a mapping."
                    )
            current[leaf] = sources[source]
        return configuration


def _project_path(project: Path, relative: str) -> Path:
    """Keep entrypoints, configuration and selected results inside the snapshot."""
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ConfigurationError("Snakemake project paths must be relative paths.")
    path = (project / relative).resolve()
    if not path.is_relative_to(project.resolve()):
        raise ConfigurationError(f"Snakemake path leaves its project: {relative}")
    return path
