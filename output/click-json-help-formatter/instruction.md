# Feature Request: Machine-Readable JSON Help Schema Introspection

## Context
Modern developer tools and AI coding agents often need to introspect a Click CLI's commands, arguments, options, types, and nested subcommands programmatically without brittle regex scraping of terminal help text.

## Requirements
Add structured JSON-schema help introspection to `click.core.Command` and `click.core.Context`:
1. `Command.get_help_dict(self, ctx: Context, include_hidden: bool = False) -> dict[str, Any]`:
   - Return a JSON-serializable dictionary describing the command:
     - `name`: `ctx.info_name or self.name`
     - `help`: `self.help`
     - `short_help`: `self.get_short_help_str()`
     - `deprecated`: `self.deprecated`
     - `options`: list of dicts for each non-hidden `Option` (unless `include_hidden=True`), each containing `name`, `opts`, `secondary_opts`, `type` (`param.type.name`), `required`, `is_flag`, `multiple`, `default` (JSON-safe: `None` if `callable` or `UNSET`/unserializable, else value), `envvar`, and `help`.
     - `arguments`: list of dicts for each `Argument`, containing `name`, `type`, `required`, `nargs`, `metavar`.
     - `commands`: dict mapping subcommand name to its recursive `get_help_dict(sub_ctx, include_hidden=include_hidden)` for `MultiCommand`/`Group` (omitting hidden subcommands unless `include_hidden=True`), or `{}` for leaf commands.
2. `Context.get_help_json(self, indent: Optional[int] = 2, include_hidden: bool = False) -> str`:
   - Return `json.dumps(self.command.get_help_dict(self, include_hidden=include_hidden), indent=indent, sort_keys=True)`.

## Constraints
- Output of `Context.get_help_json()` must always be valid JSON via `json.loads(...)`, even when parameter defaults are callables or non-JSON types (like `Sentinel.UNSET` or `Path`).
- All existing Click tests must pass without regression.
