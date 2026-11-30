"""Shared invocation of the optional Snakemake installation."""

import sys
from importlib.util import find_spec
from pathlib import Path

from interop_trace.errors import MissingSoftwareError
from interop_trace.workflows._execution import run_command


def require_snakemake() -> None:
    """Explain how to install the optional engine before preparing resources."""
    if find_spec("snakemake") is None:
        raise MissingSoftwareError(
            "Install Snakemake with: poetry install --extras snakemake"
        )


def run_snakemake(
    snakefile: Path,
    configuration: Path,
    *,
    cores: int,
    cwd: Path,
    records: Path,
    arguments: list[str] | None = None,
    targets: list[str] | None = None,
) -> None:
    """Preserve the engine version, invocation, logs and incomplete outputs."""
    command = [sys.executable, "-m", "snakemake"]
    run_command([*command, "--version"], records / "snakemake-version.txt", cwd)
    run_command(
        [
            *command,
            "--snakefile",
            str(snakefile),
            "--configfile",
            str(configuration),
            "--cores",
            str(cores),
            "--keep-incomplete",
            "--printshellcmds",
            "--executor",
            "local",
            *(arguments or []),
            *(["--", *targets] if targets else []),
        ],
        records / "snakemake.log",
        cwd,
    )
