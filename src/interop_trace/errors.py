"""Errors describing requirements a component consumer could not satisfy."""


class MissingSoftwareError(RuntimeError):
    """Software required by a component is unavailable in the environment."""


class ConfigurationError(ValueError):
    """A component's settings or input bindings are invalid."""


class MissingInputError(ValueError):
    """A component requires input information that was not supplied."""


class UnsupportedFormatError(ValueError):
    """The consumer cannot read the supplied format."""


class MissingOutputError(ValueError):
    """A required workflow output is absent."""


class ResultSchemaError(ValueError):
    """An output lacks the structure required by its consumer."""


class UnsupportedEvaluationError(ValueError):
    """The supplied information cannot support the requested evaluation."""


class BenchmarkInputMismatchError(ValueError):
    """Supplied inputs do not match the benchmark's required reference selection."""
