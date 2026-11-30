"""Shared execution and assessment vocabularies for records and interfaces."""

from enum import StrEnum


class ExecutionStatus(StrEnum):
    """Execution lifecycle, independent of errors and assessment results."""

    NOT_STARTED = "not_started"
    RUNNING = "running"
    FINISHED = "finished"


class MetadataStatus(StrEnum):
    """Public metadata availability, separate from experiment execution."""

    COLLECTED = "collected"
    MISSING_REFERENCE = "missing_reference"
    NOT_FOUND = "not_found"
    RETRIEVAL_FAILED = "retrieval_failed"


class AssessmentOutcome(StrEnum):
    """Assessor conclusion, separate from whether execution completed."""

    SUCCESS = "success"
    FAILURE = "failure"
    UNKNOWN = "unknown"


class PredictionConclusion(StrEnum):
    """Agreement of declarations under a rule, not observed interoperability."""

    SUPPORT = "support"
    CONFLICT = "conflict"
    UNKNOWN = "unknown"


class PredictionAspect(StrEnum):
    """The aspects of interoperability reported by the predictor."""

    TECHNICAL = "technical"
    SEMANTIC = "semantic"
    HOST = "host"


class AssessmentCategory(StrEnum):
    """Observed error category, without claiming an underlying cause."""

    PERMISSION = "permission"
    ENVIRONMENT = "environment"
    CONFIGURATION = "configuration"
    MISSING_INPUT = "missing_input"
    PROCESS_ERROR = "process_error"
    MISSING_FILE = "missing_file"
    FILESYSTEM = "filesystem"
    RESOURCE_LIMIT = "resource_limit"
    TIMEOUT = "timeout"
    NETWORK = "network"
    UNSUPPORTED_FORMAT = "unsupported_format"
    MISSING_OUTPUT = "missing_output"
    SCHEMA_MISMATCH = "schema_mismatch"
    UNSUPPORTED_EVALUATION = "unsupported_evaluation"
    BENCHMARK_INPUT_MISMATCH = "benchmark_input_mismatch"
    ACCEPTANCE_CRITERION_NOT_MET = "acceptance_criterion_not_met"
    UNKNOWN = "unknown"
