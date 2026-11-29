from pathlib import Path

from interop_trace.workflows._execution import run_command


rule search:
    input:
        spectra=config["spectra"],
        fasta=config["fasta"],
        settings=config["settings"],
        executable=config["command"][0],
    output:
        "results.sage.tsv",
    log:
        config["log"],
    threads:
        config["threads"]
    params:
        command=config["command"],
        cwd=config["cwd"],
    run:
        run_command(
            list(params.command),
            Path(log[0]),
            Path(params.cwd),
            {"RAYON_NUM_THREADS": str(threads)},
        )
