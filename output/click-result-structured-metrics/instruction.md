# Feature Request: Structured Execution Telemetry & Assertions on CliRunner Result

## Context
Teams writing automated CLI test suites with `click.testing.CliRunner` frequently want execution timing, environment-override visibility, JSON output parsing, and fluent success assertions directly on `click.testing.Result`.

## Requirements
Update `click.testing.Result` and `click.testing.CliRunner.invoke`:
1. `Result`:
   - Accept optional `duration_ms: float = 0.0` and `env_used: Optional[dict[str, Optional[str]]] = None` in `Result.__init__`.
   - Store `self.duration_ms: float` (non-negative float) and `self.env_used: dict[str, Optional[str]]` (copy of passed `env` or `{}`).
   - Add `Result.json(self) -> Any`: parses `self.output` with `json.loads(...)` and raises `ValueError` with a descriptive message if stdout is not valid JSON.
   - Add `Result.assert_success(self, expected_output_contains: Optional[str] = None) -> Result`:
     - Raises `AssertionError` (including `exit_code`, `output`, and `exception` details) if `self.exit_code != 0` or `self.exception is not None`.
     - If `expected_output_contains` is provided and not found in `self.output`, raises `AssertionError`.
     - Returns `self` for chaining (e.g. `data = runner.invoke(cli).assert_success().json()`).
2. `CliRunner.invoke`:
   - Measure wall-clock duration of the command invocation using `time.perf_counter()` and pass `duration_ms` and `env_used` into `Result(...)`.

## Constraints
- Existing callers instantiating `Result(...)` with only the original 7 arguments must continue working.
- All existing `tests/test_testing.py` and other Click tests must pass without regression.
