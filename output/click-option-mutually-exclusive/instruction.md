# Feature Request: Declarative Mutually Exclusive Options

## Context
Click options often represent mutually exclusive modes (for example, `--json` vs `--yaml`, or `--file` vs `--stdin`). Currently developers must write manual validation inside every command callback.

## Requirements
Update `click.core.Option` and `click.core.Command.parse_args` to support:
1. `Option(..., mutually_exclusive_with: Optional[Sequence[str]] = None)`:
   - Store `self.mutually_exclusive_with: tuple[str, ...]` (parameter Python names, e.g. `("yaml",)`).
   - Include `mutually_exclusive_with` in `Option.to_info_dict()`.
2. `Command.parse_args(self, ctx: Context, args: list[str])`:
   - After parsing all parameters, validate mutual-exclusion constraints for any `Option` with `mutually_exclusive_with`.
   - Only treat an option as "provided" when its `ParameterSource` is **not** `ParameterSource.DEFAULT` (and not `ParameterSource.DEFAULT_MAP` unless explicitly set, i.e., `COMMANDLINE` or `ENVIRONMENT`).
   - If two mutually exclusive options are both explicitly provided (and `not ctx.resilient_parsing`), raise `click.UsageError` (via `ctx.fail(...)`) with a clear message naming both conflicting options (e.g. `"Illegal usage: '--json' is mutually exclusive with '--yaml'."`).
3. `Option.get_help_record(self, ctx: Context)`:
   - When `mutually_exclusive_with` is non-empty, include `mutually exclusive with: <names>` inside the option's bracketed help metadata.

## Constraints
- Default values must NOT trigger false-positive mutual-exclusion errors when the user did not supply the option.
- All existing Click tests must pass without regression.
