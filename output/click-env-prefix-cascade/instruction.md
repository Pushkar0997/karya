# Feature Request: Cascading Environment Variable Prefixes & Custom Separator

## Context
Click currently supports `auto_envvar_prefix` on `Context` using a fixed `"_"` separator. Multi-tenant and migrating CLI applications frequently need to:
1. Check an ordered cascade of fallback environment variable prefixes (for example, `["NEW_APP", "LEGACY_APP"]`) when resolving automatic environment variables for options.
2. Customize the separator between the prefix and the option name (for example, `"__"` instead of `"_"`).

## Requirements
Update `click.core.Context` and `click.core.Option` to support:
1. `Context(..., auto_envvar_separator: str = "_", envvar_fallback_prefixes: Optional[Sequence[str]] = None)`:
   - Store `self.auto_envvar_separator` (inheriting from `parent.auto_envvar_separator` when not explicitly overridden on child contexts, defaulting to `"_"`).
   - Store `self.envvar_fallback_prefixes` as a normalized `list[str]` (uppercased, `"-"` replaced with `"_"`; inheriting from `parent` with `_{info_name.upper()}` appended when `parent.envvar_fallback_prefixes` is set and `info_name` is present, or `[]` when unset).
   - Raise `ValueError` if `auto_envvar_separator` is an empty string `""`.
   - Include `auto_envvar_separator` and `envvar_fallback_prefixes` in `Context.to_info_dict()`.
2. `Option.resolve_envvar_value(self, ctx: Context)`:
   - Preserve existing priority: explicit `envvar=` first, then `ctx.auto_envvar_prefix` (using `ctx.auto_envvar_separator`), then each prefix in `ctx.envvar_fallback_prefixes` in order (also using `ctx.auto_envvar_separator`).
   - Respect `self.allow_from_autoenv` for both primary and fallback auto-envvar prefixes.
3. `Option.get_help_record(self, ctx: Context)`:
   - When `show_envvar=True` and `envvar is None` and `auto_envvar_prefix` is set, display the primary auto-envvar using `ctx.auto_envvar_separator`, plus any fallback envvar names if `ctx.envvar_fallback_prefixes` is non-empty.

## Constraints
- All existing Click tests must continue to pass without regression.
- Do not break existing `auto_envvar_prefix` behavior when the new parameters are omitted.
