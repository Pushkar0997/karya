# Feature Request: First-Class Command Aliases on Group & Command

## Context
Large Click CLIs frequently want short aliases for common subcommands (for example, `deploy` with aliases `d` and `dep`, or `status` with `st`) without duplicating command registrations manually.

## Requirements
Update `click.core.Command` and `click.core.Group` (and `MultiCommand.format_commands`) to support:
1. `Command(..., aliases: Optional[Sequence[str]] = None)`:
   - Store `self.aliases: tuple[str, ...]` (deduplicated preserving order, excluding `self.name` if passed).
   - Expose `aliases` in `Command.to_info_dict(ctx)`.
2. `Group.add_command(self, cmd: Command, name: Optional[str] = None, aliases: Optional[Sequence[str]] = None)`:
   - Merge any explicit `aliases` argument with `cmd.aliases` (preserving order, deduplicated).
   - Register aliases in an internal mapping (`self._aliases: dict[str, str]`) pointing to the canonical command `name`.
   - Raise `ValueError` if an alias collides with an existing registered command name or an already-registered alias for a different command.
   - Also validate aliases for commands passed directly via `Group(commands=...)`.
3. `Group.get_command(self, ctx: Context, cmd_name: str)`:
   - Resolve both canonical command names and registered aliases to the underlying `Command`.
   - Respect `ctx.token_normalize_func` if configured.
4. `MultiCommand.format_commands(self, ctx: Context, formatter: HelpFormatter)`:
   - In `--help` output, display non-hidden commands that have aliases as `<name> (<alias1>, <alias2>)`.
   - Do not list aliases as separate top-level rows in `Commands:`.

## Constraints
- All existing Click tests must pass without regression.
- `Group.list_commands(ctx)` must continue returning canonical command names only.
