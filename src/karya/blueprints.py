"""Feature-development task blueprints and mutation specs for Harbor v0.25.x generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from karya.analyzer import RepoSnapshot


@dataclass(frozen=True)
class EditOp:
    """Exact source replacement operation used to synthesize clean unified diffs."""

    rel_path: str
    target: str
    replacement: str


@dataclass(frozen=True)
class TaskBlueprint:
    """Complete specification of a feature-development task and its verification suite."""

    task_id: str
    title: str
    subsystem: str
    target_class: str
    difficulty: str
    tags: tuple[str, ...]
    instruction_md: str
    patch_ops: tuple[EditOp, ...]
    mutant_ops: tuple[EditOp, ...]
    mutant_description: str
    feature_test_filename: str
    feature_test_code: str
    fail_to_pass: tuple[str, ...]
    pass_to_pass: tuple[str, ...]


def verify_blueprint_targets(snapshot: RepoSnapshot, bp: TaskBlueprint) -> None:
    """Ensure the blueprint's target class and regression test files exist in the snapshot."""
    found = snapshot.find_class(bp.target_class)
    if found is None:
        raise ValueError(
            f"Blueprint {bp.task_id!r} targets missing class {bp.target_class!r} in {snapshot.repo_slug}"
        )
    missing_tests = [p for p in bp.pass_to_pass if p not in snapshot.test_files]
    if missing_tests:
        raise ValueError(
            f"Blueprint {bp.task_id!r} references missing pass_to_pass files: {missing_tests}"
        )


def get_click_blueprints() -> list[TaskBlueprint]:
    """Return 5 substantively distinct feature-development blueprints for pallets/click."""
    return [
        _bp_env_prefix_cascade(),
        _bp_group_command_aliases(),
        _bp_option_mutually_exclusive(),
        _bp_json_help_formatter(),
        _bp_result_structured_metrics(),
    ]


def _bp_env_prefix_cascade() -> TaskBlueprint:
    instruction = """# Feature Request: Cascading Environment Variable Prefixes & Custom Separator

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
"""

    patch_ops = (
        EditOp(
            rel_path="src/click/core.py",
            target="""        color: t.Optional[bool] = None,
        show_default: t.Optional[bool] = None,
    ) -> None:""",
            replacement="""        color: t.Optional[bool] = None,
        show_default: t.Optional[bool] = None,
        auto_envvar_separator: t.Optional[str] = None,
        envvar_fallback_prefixes: t.Optional[t.Sequence[str]] = None,
    ) -> None:""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""        if auto_envvar_prefix is not None:
            auto_envvar_prefix = auto_envvar_prefix.replace("-", "_")

        self.auto_envvar_prefix: t.Optional[str] = auto_envvar_prefix""",
            replacement="""        if auto_envvar_prefix is not None:
            auto_envvar_prefix = auto_envvar_prefix.replace("-", "_")

        self.auto_envvar_prefix: t.Optional[str] = auto_envvar_prefix

        if auto_envvar_separator is None:
            auto_envvar_separator = (
                parent.auto_envvar_separator if parent is not None else "_"
            )
        if not auto_envvar_separator:
            raise ValueError("auto_envvar_separator must be a non-empty string.")
        self.auto_envvar_separator: str = auto_envvar_separator

        if envvar_fallback_prefixes is None:
            if (
                parent is not None
                and parent.envvar_fallback_prefixes
                and self.info_name is not None
            ):
                normalized_fallbacks = [
                    f"{p}{self.auto_envvar_separator}{self.info_name.upper().replace('-', '_')}"
                    for p in parent.envvar_fallback_prefixes
                ]
            elif parent is not None:
                normalized_fallbacks = list(parent.envvar_fallback_prefixes)
            else:
                normalized_fallbacks = []
        else:
            normalized_fallbacks = [
                p.upper().replace("-", "_") for p in envvar_fallback_prefixes if p
            ]
        self.envvar_fallback_prefixes: t.List[str] = normalized_fallbacks""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""            "ignore_unknown_options": self.ignore_unknown_options,
            "auto_envvar_prefix": self.auto_envvar_prefix,
        }""",
            replacement="""            "ignore_unknown_options": self.ignore_unknown_options,
            "auto_envvar_prefix": self.auto_envvar_prefix,
            "auto_envvar_separator": self.auto_envvar_separator,
            "envvar_fallback_prefixes": self.envvar_fallback_prefixes,
        }""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""                if (
                    self.allow_from_autoenv
                    and ctx.auto_envvar_prefix is not None
                    and self.name is not None
                ):
                    envvar = f"{ctx.auto_envvar_prefix}_{self.name.upper()}"
""",
            replacement="""                if self.allow_from_autoenv and self.name is not None:
                    sep = getattr(ctx, "auto_envvar_separator", "_")
                    candidates: t.List[str] = []
                    if ctx.auto_envvar_prefix is not None:
                        candidates.append(f"{ctx.auto_envvar_prefix}{sep}{self.name.upper()}")
                    for fb in getattr(ctx, "envvar_fallback_prefixes", ()):
                        candidates.append(f"{fb}{sep}{self.name.upper()}")
                    if len(candidates) == 1:
                        envvar = candidates[0]
                    elif candidates:
                        envvar = candidates""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""        if (
            self.allow_from_autoenv
            and ctx.auto_envvar_prefix is not None
            and self.name is not None
        ):
            envvar = f"{ctx.auto_envvar_prefix}_{self.name.upper()}"
            rv = os.environ.get(envvar)

            if rv:
                return rv

        return None""",
            replacement="""        if self.allow_from_autoenv and self.name is not None:
            sep = getattr(ctx, "auto_envvar_separator", "_")
            prefixes: t.List[str] = []
            if ctx.auto_envvar_prefix is not None:
                prefixes.append(ctx.auto_envvar_prefix)
            prefixes.extend(getattr(ctx, "envvar_fallback_prefixes", ()))

            for prefix in prefixes:
                envvar = f"{prefix}{sep}{self.name.upper()}"
                rv = os.environ.get(envvar)
                if rv:
                    return rv

        return None""",
        ),
    )

    mutant_ops = (
        EditOp(
            rel_path="src/click/core.py",
            target="""            for prefix in prefixes:
                envvar = f"{prefix}{sep}{self.name.upper()}"
                rv = os.environ.get(envvar)
                if rv:
                    return rv""",
            replacement="""            if prefixes:
                envvar = f"{prefixes[0]}{sep}{self.name.upper()}"
                rv = os.environ.get(envvar)
                if rv:
                    return rv""",
        ),
    )

    test_code = '''import pytest
import click
from click.testing import CliRunner


def test_fallback_prefix_cascade_priority():
    @click.command()
    @click.option("--token", default="none")
    def cli(token):
        click.echo(token)

    runner = CliRunner()
    res1 = runner.invoke(
        cli,
        env={"LEGACY_TOKEN": "from-legacy"},
        auto_envvar_prefix="PRIMARY",
        envvar_fallback_prefixes=["LEGACY", "OLD"],
    )
    assert res1.exit_code == 0
    assert res1.output.strip() == "from-legacy"

    res2 = runner.invoke(
        cli,
        env={"PRIMARY_TOKEN": "from-primary", "LEGACY_TOKEN": "from-legacy"},
        auto_envvar_prefix="PRIMARY",
        envvar_fallback_prefixes=["LEGACY"],
    )
    assert res2.exit_code == 0
    assert res2.output.strip() == "from-primary"


def test_custom_separator_and_empty_error():
    @click.command()
    @click.option("--port", type=int, default=8000)
    def cli(port):
        click.echo(str(port))

    runner = CliRunner()
    res = runner.invoke(
        cli,
        env={"APP__PORT": "9090"},
        auto_envvar_prefix="APP",
        auto_envvar_separator="__",
    )
    assert res.exit_code == 0
    assert res.output.strip() == "9090"

    with pytest.raises(ValueError):
        click.Context(cli, auto_envvar_separator="")


def test_explicit_envvar_overrides_cascade():
    @click.command()
    @click.option("--mode", envvar="EXPLICIT_MODE", default="dev")
    def cli(mode):
        click.echo(mode)

    runner = CliRunner()
    res = runner.invoke(
        cli,
        env={"EXPLICIT_MODE": "prod", "LEGACY_MODE": "staging"},
        auto_envvar_prefix="APP",
        envvar_fallback_prefixes=["LEGACY"],
    )
    assert res.exit_code == 0
    assert res.output.strip() == "prod"


def test_allow_from_autoenv_false_blocks_fallbacks():
    @click.command()
    @click.option("--secret", allow_from_autoenv=False, default="unset")
    def cli(secret):
        click.echo(secret)

    runner = CliRunner()
    res = runner.invoke(
        cli,
        env={"LEGACY_SECRET": "leaked"},
        envvar_fallback_prefixes=["LEGACY"],
    )
    assert res.exit_code == 0
    assert res.output.strip() == "unset"


def test_context_info_dict_and_subcommand_inheritance():
    @click.group()
    def root():
        pass

    @root.command()
    @click.option("--host", default="localhost")
    def serve(host):
        click.echo(host)

    with click.Context(
        root,
        auto_envvar_prefix="MYAPP",
        auto_envvar_separator="__",
        envvar_fallback_prefixes=["OLD-APP"],
    ) as ctx:
        info = ctx.to_info_dict()
        assert info["auto_envvar_separator"] == "__"
        assert info["envvar_fallback_prefixes"] == ["OLD_APP"]

    runner = CliRunner()
    res = runner.invoke(
        root,
        ["serve"],
        env={"OLD_APP__SERVE__HOST": "0.0.0.0"},
        auto_envvar_prefix="MYAPP",
        auto_envvar_separator="__",
        envvar_fallback_prefixes=["OLD-APP"],
    )
    assert res.exit_code == 0
    assert res.output.strip() == "0.0.0.0"
'''

    return TaskBlueprint(
        task_id="click-env-prefix-cascade",
        title="Cascading Environment Variable Prefixes & Custom Separator",
        subsystem="Context & Option Envvar Resolution",
        target_class="Context",
        difficulty="medium",
        tags=("python", "click", "envvar", "context"),
        instruction_md=instruction,
        patch_ops=patch_ops,
        mutant_ops=mutant_ops,
        mutant_description="Only checks first prefix in envvar_fallback_prefixes instead of cascading.",
        feature_test_filename="test_feature_env_cascade.py",
        feature_test_code=test_code,
        fail_to_pass=(
            "tests/test_feature_env_cascade.py::test_fallback_prefix_cascade_priority",
            "tests/test_feature_env_cascade.py::test_custom_separator_and_empty_error",
            "tests/test_feature_env_cascade.py::test_explicit_envvar_overrides_cascade",
            "tests/test_feature_env_cascade.py::test_allow_from_autoenv_false_blocks_fallbacks",
            "tests/test_feature_env_cascade.py::test_context_info_dict_and_subcommand_inheritance",
        ),
        pass_to_pass=("tests/test_context.py", "tests/test_options.py", "tests/test_basic.py"),
    )


def _bp_group_command_aliases() -> TaskBlueprint:
    instruction = """# Feature Request: First-Class Command Aliases on Group & Command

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
"""

    patch_ops = (
        EditOp(
            rel_path="src/click/core.py",
            target="""        hidden: bool = False,
        deprecated: bool = False,
    ) -> None:""",
            replacement="""        hidden: bool = False,
        deprecated: bool = False,
        aliases: t.Optional[t.Sequence[str]] = None,
    ) -> None:""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""        self.hidden = hidden
        self.deprecated = deprecated""",
            replacement="""        self.hidden = hidden
        self.deprecated = deprecated
        seen_aliases: t.List[str] = []
        for alias in aliases or ():
            if alias and alias != name and alias not in seen_aliases:
                seen_aliases.append(alias)
        self.aliases: t.Tuple[str, ...] = tuple(seen_aliases)""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""            hidden=self.hidden,
            deprecated=self.deprecated,
        )""",
            replacement="""            hidden=self.hidden,
            deprecated=self.deprecated,
            aliases=list(self.aliases),
        )""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""            rows = []
            for subcommand, cmd in commands:
                help = cmd.get_short_help_str(limit)
                rows.append((subcommand, help))""",
            replacement="""            rows = []
            for subcommand, cmd in commands:
                cmd_aliases = getattr(cmd, "aliases", ())
                display_name = (
                    f"{subcommand} ({', '.join(cmd_aliases)})"
                    if cmd_aliases
                    else subcommand
                )
                help = cmd.get_short_help_str(limit)
                rows.append((display_name, help))""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""        #: The registered subcommands by their exported names.
        self.commands: t.MutableMapping[str, Command] = commands

    def add_command(self, cmd: Command, name: t.Optional[str] = None) -> None:
        \"\"\"Registers another :class:`Command` with this group.  If the name
        is not provided, the name of the command is used.
        \"\"\"
        name = name or cmd.name
        if name is None:
            raise TypeError("Command has no name.")
        _check_multicommand(self, name, cmd, register=True)
        self.commands[name] = cmd""",
            replacement="""        #: The registered subcommands by their exported names.
        self.commands: t.MutableMapping[str, Command] = commands
        self._aliases: t.Dict[str, str] = {}
        for cmd_name, cmd in list(self.commands.items()):
            self._register_aliases(cmd_name, getattr(cmd, "aliases", ()))

    def _register_aliases(
        self, name: str, aliases: t.Sequence[str]
    ) -> t.Tuple[str, ...]:
        registered: t.List[str] = []
        for alias in aliases:
            if not alias or alias == name:
                continue
            if alias in self.commands:
                raise ValueError(
                    f"Alias {alias!r} conflicts with existing command {alias!r}."
                )
            existing = self._aliases.get(alias)
            if existing is not None and existing != name:
                raise ValueError(
                    f"Alias {alias!r} is already registered for command {existing!r}."
                )
            self._aliases[alias] = name
            if alias not in registered:
                registered.append(alias)
        return tuple(registered)

    def add_command(
        self,
        cmd: Command,
        name: t.Optional[str] = None,
        aliases: t.Optional[t.Sequence[str]] = None,
    ) -> None:
        \"\"\"Registers another :class:`Command` with this group.  If the name
        is not provided, the name of the command is used.
        \"\"\"
        name = name or cmd.name
        if name is None:
            raise TypeError("Command has no name.")
        _check_multicommand(self, name, cmd, register=True)
        merged: t.List[str] = []
        for alias in (*getattr(cmd, "aliases", ()), *(aliases or ())):
            if alias and alias != name and alias not in merged:
                merged.append(alias)
        registered = self._register_aliases(name, merged)
        if registered:
            cmd.aliases = registered
        self.commands[name] = cmd""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""    def get_command(self, ctx: Context, cmd_name: str) -> t.Optional[Command]:
        return self.commands.get(cmd_name)""",
            replacement="""    def get_command(self, ctx: Context, cmd_name: str) -> t.Optional[Command]:
        rv = self.commands.get(cmd_name)
        if rv is not None:
            return rv
        canonical = self._aliases.get(cmd_name)
        if canonical is not None:
            return self.commands.get(canonical)
        return None""",
        ),
    )

    mutant_ops = (
        EditOp(
            rel_path="src/click/core.py",
            target="""            existing = self._aliases.get(alias)
            if existing is not None and existing != name:
                raise ValueError(
                    f"Alias {alias!r} is already registered for command {existing!r}."
                )""",
            replacement="""            existing = self._aliases.get(alias)""",
        ),
    )

    test_code = '''import pytest
import click
from click.testing import CliRunner


def test_command_aliases_invoke_and_list():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d", "dep"])
    @click.argument("env")
    def deploy(env):
        click.echo(f"deploying:{env}")

    runner = CliRunner()
    for cmd_name in ("deploy", "d", "dep"):
        res = runner.invoke(cli, [cmd_name, "prod"])
        assert res.exit_code == 0
        assert res.output.strip() == "deploying:prod"

    with click.Context(cli) as ctx:
        assert cli.list_commands(ctx) == ["deploy"]


def test_alias_conflict_raises_value_error():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["s"])
    def status():
        pass

    with pytest.raises(ValueError):
        @cli.command(aliases=["s"])
        def sync():
            pass

    with pytest.raises(ValueError):
        @cli.command(aliases=["status"])
        def other():
            pass


def test_help_displays_aliases_without_duplicate_rows():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["ls", "l"])
    def list_items():
        \"\"\"List all items.\"\"\"

    runner = CliRunner()
    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert "list-items (ls, l)" in res.output


def test_add_command_explicit_aliases_and_info_dict():
    @click.group()
    def cli():
        pass

    @click.command()
    def build():
        click.echo("built")

    cli.add_command(build, aliases=["b", "bld"])
    runner = CliRunner()
    res = runner.invoke(cli, ["b"])
    assert res.exit_code == 0
    assert res.output.strip() == "built"

    with click.Context(cli) as ctx:
        info = build.to_info_dict(ctx)
        assert info["aliases"] == ["b", "bld"]
'''

    return TaskBlueprint(
        task_id="click-group-command-aliases",
        title="First-Class Command Aliases on Group & Command",
        subsystem="Group Command Routing & Help",
        target_class="Group",
        difficulty="medium",
        tags=("python", "click", "group", "aliases", "routing"),
        instruction_md=instruction,
        patch_ops=patch_ops,
        mutant_ops=mutant_ops,
        mutant_description="Skips duplicate-alias collision check, silently overwriting existing alias.",
        feature_test_filename="test_feature_aliases.py",
        feature_test_code=test_code,
        fail_to_pass=(
            "tests/test_feature_aliases.py::test_command_aliases_invoke_and_list",
            "tests/test_feature_aliases.py::test_alias_conflict_raises_value_error",
            "tests/test_feature_aliases.py::test_help_displays_aliases_without_duplicate_rows",
            "tests/test_feature_aliases.py::test_add_command_explicit_aliases_and_info_dict",
        ),
        pass_to_pass=("tests/test_commands.py", "tests/test_formatting.py", "tests/test_basic.py"),
    )


def _bp_option_mutually_exclusive() -> TaskBlueprint:
    instruction = """# Feature Request: Declarative Mutually Exclusive Options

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
"""

    patch_ops = (
        EditOp(
            rel_path="src/click/core.py",
            target="""        show_choices: bool = True,
        show_envvar: bool = False,
        **attrs: t.Any,
    ) -> None:""",
            replacement="""        show_choices: bool = True,
        show_envvar: bool = False,
        mutually_exclusive_with: t.Optional[t.Sequence[str]] = None,
        **attrs: t.Any,
    ) -> None:""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""        self.show_choices = show_choices
        self.show_envvar = show_envvar""",
            replacement="""        self.show_choices = show_choices
        self.show_envvar = show_envvar
        self.mutually_exclusive_with: t.Tuple[str, ...] = tuple(
            mutually_exclusive_with or ()
        )""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""            count=self.count,
            hidden=self.hidden,
        )""",
            replacement="""            count=self.count,
            hidden=self.hidden,
            mutually_exclusive_with=list(self.mutually_exclusive_with),
        )""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""        if self.show_envvar:""",
            replacement="""        if getattr(self, "mutually_exclusive_with", ()):
            extra.append(
                f"mutually exclusive with: {', '.join(self.mutually_exclusive_with)}"
            )

        if self.show_envvar:""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""        for param in iter_params_for_processing(param_order, self.get_params(ctx)):
            value, args = param.handle_parse_result(ctx, opts, args)""",
            replacement="""        processed_params = self.get_params(ctx)
        for param in iter_params_for_processing(param_order, processed_params):
            value, args = param.handle_parse_result(ctx, opts, args)

        if not ctx.resilient_parsing:
            by_name = {p.name: p for p in processed_params if p.name is not None}
            active_sources = {ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT}
            for param in processed_params:
                conflicts = getattr(param, "mutually_exclusive_with", ())
                if not conflicts or param.name is None:
                    continue
                if ctx.get_parameter_source(param.name) not in active_sources:
                    continue
                for other_name in conflicts:
                    if ctx.get_parameter_source(other_name) in active_sources:
                        other_param = by_name.get(other_name)
                        p_label = param.opts[0] if param.opts else param.name
                        o_label = (
                            other_param.opts[0]
                            if other_param is not None and other_param.opts
                            else other_name
                        )
                        ctx.fail(
                            f"Illegal usage: '{p_label}' is mutually exclusive with '{o_label}'."
                        )""",
        ),
    )

    mutant_ops = (
        EditOp(
            rel_path="src/click/core.py",
            target="""            active_sources = {ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT}""",
            replacement="""            active_sources = {ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT, ParameterSource.DEFAULT}""",
        ),
    )

    test_code = '''import click
from click.testing import CliRunner


def test_mutually_exclusive_conflict_raises_usage_error():
    @click.command()
    @click.option("--json-out", is_flag=True, mutually_exclusive_with=["yaml_out"])
    @click.option("--yaml-out", is_flag=True, mutually_exclusive_with=["json_out"])
    def export(json_out, yaml_out):
        click.echo(f"json={json_out},yaml={yaml_out}")

    runner = CliRunner()
    bad = runner.invoke(export, ["--json-out", "--yaml-out"])
    assert bad.exit_code == 2
    assert "mutually exclusive" in bad.output.lower()
    assert "--json-out" in bad.output
    assert "--yaml-out" in bad.output


def test_defaults_do_not_trigger_false_positive():
    @click.command()
    @click.option("--fast", is_flag=True, default=True, mutually_exclusive_with=["thorough"])
    @click.option("--thorough", is_flag=True, default=False, mutually_exclusive_with=["fast"])
    def run(fast, thorough):
        click.echo(f"fast={fast},thorough={thorough}")

    runner = CliRunner()
    ok1 = runner.invoke(run, [])
    assert ok1.exit_code == 0
    assert ok1.output.strip() == "fast=True,thorough=False"

    ok2 = runner.invoke(run, ["--thorough"])
    assert ok2.exit_code == 0
    assert ok2.output.strip() == "fast=True,thorough=True"


def test_envvar_and_cli_conflict():
    @click.command()
    @click.option("--token", envvar="API_TOKEN", mutually_exclusive_with=["anonymous"])
    @click.option("--anonymous", is_flag=True, mutually_exclusive_with=["token"])
    def auth(token, anonymous):
        click.echo("ok")

    runner = CliRunner()
    res = runner.invoke(auth, ["--anonymous"], env={"API_TOKEN": "secret"})
    assert res.exit_code == 2
    assert "mutually exclusive" in res.output.lower()


def test_help_and_info_dict_include_mutual_exclusion():
    @click.command()
    @click.option("--alpha", help="Alpha mode.", mutually_exclusive_with=["beta"])
    @click.option("--beta", help="Beta mode.")
    def cli(alpha, beta):
        pass

    runner = CliRunner()
    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert "mutually exclusive with: beta" in res.output

    with click.Context(cli) as ctx:
        info = cli.params[0].to_info_dict()
        assert info["mutually_exclusive_with"] == ["beta"]
'''

    return TaskBlueprint(
        task_id="click-option-mutually-exclusive",
        title="Declarative Mutually Exclusive Options",
        subsystem="Option Constraint Validation",
        target_class="Option",
        difficulty="medium",
        tags=("python", "click", "options", "validation"),
        instruction_md=instruction,
        patch_ops=patch_ops,
        mutant_ops=mutant_ops,
        mutant_description="Treats ParameterSource.DEFAULT as active, causing false-positive UsageErrors when defaults exist.",
        feature_test_filename="test_feature_mutually_exclusive.py",
        feature_test_code=test_code,
        fail_to_pass=(
            "tests/test_feature_mutually_exclusive.py::test_mutually_exclusive_conflict_raises_usage_error",
            "tests/test_feature_mutually_exclusive.py::test_defaults_do_not_trigger_false_positive",
            "tests/test_feature_mutually_exclusive.py::test_envvar_and_cli_conflict",
            "tests/test_feature_mutually_exclusive.py::test_help_and_info_dict_include_mutual_exclusion",
        ),
        pass_to_pass=("tests/test_options.py", "tests/test_commands.py", "tests/test_basic.py"),
    )


def _bp_json_help_formatter() -> TaskBlueprint:
    instruction = """# Feature Request: Machine-Readable JSON Help Schema Introspection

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
"""

    patch_ops = (
        EditOp(
            rel_path="src/click/core.py",
            target="""    def get_help(self) -> str:
        \"\"\"Helper method to get formatted help page for the current
        context and command.
        \"\"\"
        return self.command.get_help(self)""",
            replacement="""    def get_help(self) -> str:
        \"\"\"Helper method to get formatted help page for the current
        context and command.
        \"\"\"
        return self.command.get_help(self)

    def get_help_json(
        self, indent: t.Optional[int] = 2, include_hidden: bool = False
    ) -> str:
        \"\"\"Return a deterministic JSON representation of this command's help.\"\"\"
        import json

        data = self.command.get_help_dict(self, include_hidden=include_hidden)
        return json.dumps(data, indent=indent, sort_keys=True)""",
        ),
        EditOp(
            rel_path="src/click/core.py",
            target="""    def get_help(self, ctx: Context) -> str:
        \"\"\"Formats the help into a string and returns it.

        Calls :meth:`format_help` internally.
        \"\"\"
        formatter = ctx.make_formatter()
        self.format_help(ctx, formatter)
        return formatter.getvalue().rstrip("\\n")""",
            replacement="""    def get_help(self, ctx: Context) -> str:
        \"\"\"Formats the help into a string and returns it.

        Calls :meth:`format_help` internally.
        \"\"\"
        formatter = ctx.make_formatter()
        self.format_help(ctx, formatter)
        return formatter.getvalue().rstrip("\\n")

    def get_help_dict(
        self, ctx: Context, include_hidden: bool = False
    ) -> t.Dict[str, t.Any]:
        \"\"\"Return a JSON-serializable schema dictionary for this command.\"\"\"
        import json

        def _json_safe(val: t.Any) -> t.Any:
            if val is None or isinstance(val, (bool, int, float, str)):
                return val
            if isinstance(val, (list, tuple)):
                return [_json_safe(v) for v in val]
            if isinstance(val, dict):
                return {str(k): _json_safe(v) for k, v in val.items()}
            try:
                json.dumps(val)
                return val
            except TypeError:
                return str(val) if not callable(val) else None

        options_out: t.List[t.Dict[str, t.Any]] = []
        arguments_out: t.List[t.Dict[str, t.Any]] = []
        for param in self.get_params(ctx):
            if isinstance(param, Option):
                if param.hidden and not include_hidden:
                    continue
                raw_default = param.default
                if callable(raw_default):
                    safe_default = None
                else:
                    safe_default = _json_safe(raw_default)
                options_out.append(
                    {
                        "name": param.name,
                        "opts": list(param.opts),
                        "secondary_opts": list(param.secondary_opts),
                        "type": param.type.name,
                        "required": param.required,
                        "is_flag": param.is_flag,
                        "multiple": param.multiple,
                        "default": safe_default,
                        "envvar": _json_safe(param.envvar),
                        "help": param.help,
                    }
                )
            elif isinstance(param, Argument):
                arguments_out.append(
                    {
                        "name": param.name,
                        "type": param.type.name,
                        "required": param.required,
                        "nargs": param.nargs,
                        "metavar": param.make_metavar(),
                    }
                )

        commands_out: t.Dict[str, t.Any] = {}
        if isinstance(self, MultiCommand):
            for sub_name in self.list_commands(ctx):
                sub_cmd = self.get_command(ctx, sub_name)
                if sub_cmd is None or (sub_cmd.hidden and not include_hidden):
                    continue
                sub_ctx = Context(sub_cmd, parent=ctx, info_name=sub_name)
                commands_out[sub_name] = sub_cmd.get_help_dict(
                    sub_ctx, include_hidden=include_hidden
                )

        return {
            "name": ctx.info_name or self.name,
            "help": self.help,
            "short_help": self.get_short_help_str(),
            "deprecated": self.deprecated,
            "options": options_out,
            "arguments": arguments_out,
            "commands": commands_out,
        }""",
        ),
    )

    mutant_ops = (
        EditOp(
            rel_path="src/click/core.py",
            target="""        if isinstance(self, MultiCommand):
            for sub_name in self.list_commands(ctx):
                sub_cmd = self.get_command(ctx, sub_name)
                if sub_cmd is None or (sub_cmd.hidden and not include_hidden):
                    continue
                sub_ctx = Context(sub_cmd, parent=ctx, info_name=sub_name)
                commands_out[sub_name] = sub_cmd.get_help_dict(
                    sub_ctx, include_hidden=include_hidden
                )""",
            replacement="""        if isinstance(self, MultiCommand):
            for sub_name in self.list_commands(ctx):
                commands_out[sub_name] = {"name": sub_name}""",
        ),
    )

    test_code = '''import json
from pathlib import Path
import click


def test_json_help_nested_group_and_options():
    @click.group()
    def app():
        \"\"\"Root application.\"\"\"

    @app.command()
    @click.option("--count", type=int, default=3, help="Repeat count.")
    @click.argument("target")
    def sync(count, target):
        \"\"\"Sync target.\"\"\"

    @app.command(hidden=True)
    def secret():
        \"\"\"Hidden command.\"\"\"

    with click.Context(app, info_name="app") as ctx:
        raw = ctx.get_help_json()
        parsed = json.loads(raw)
        assert parsed["name"] == "app"
        assert "sync" in parsed["commands"]
        assert "secret" not in parsed["commands"]
        sync_schema = parsed["commands"]["sync"]
        assert any(o["name"] == "count" and o["default"] == 3 for o in sync_schema["options"])
        assert any(a["name"] == "target" and a["required"] is True for a in sync_schema["arguments"])

        with_hidden = json.loads(ctx.get_help_json(include_hidden=True))
        assert "secret" in with_hidden["commands"]


def test_json_help_handles_callable_and_path_defaults():
    @click.command()
    @click.option("--dynamic", default=lambda: "computed")
    @click.option("--workdir", default=Path("/tmp/work"))
    def tool(dynamic, workdir):
        pass

    with click.Context(tool, info_name="tool") as ctx:
        data = json.loads(ctx.get_help_json())
        opts = {o["name"]: o for o in data["options"]}
        assert opts["dynamic"]["default"] is None
        assert isinstance(opts["workdir"]["default"], str)
'''

    return TaskBlueprint(
        task_id="click-json-help-formatter",
        title="Machine-Readable JSON Help Schema Introspection",
        subsystem="Help Formatting & Schema Introspection",
        target_class="Command",
        difficulty="medium",
        tags=("python", "click", "help", "json", "introspection"),
        instruction_md=instruction,
        patch_ops=patch_ops,
        mutant_ops=mutant_ops,
        mutant_description="Does not recurse into subcommands for MultiCommand/Group, returning shallow stubs.",
        feature_test_filename="test_feature_json_help.py",
        feature_test_code=test_code,
        fail_to_pass=(
            "tests/test_feature_json_help.py::test_json_help_nested_group_and_options",
            "tests/test_feature_json_help.py::test_json_help_handles_callable_and_path_defaults",
        ),
        pass_to_pass=("tests/test_formatting.py", "tests/test_info_dict.py", "tests/test_basic.py"),
    )


def _bp_result_structured_metrics() -> TaskBlueprint:
    instruction = """# Feature Request: Structured Execution Telemetry & Assertions on CliRunner Result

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
"""

    patch_ops = (
        EditOp(
            rel_path="src/click/testing.py",
            target="""import io
import os
import shlex
import shutil
import sys
import tempfile""",
            replacement="""import io
import json
import os
import shlex
import shutil
import sys
import tempfile
import time""",
        ),
        EditOp(
            rel_path="src/click/testing.py",
            target="""        exc_info: t.Optional[
            t.Tuple[t.Type[BaseException], BaseException, TracebackType]
        ] = None,
    ):""",
            replacement="""        exc_info: t.Optional[
            t.Tuple[t.Type[BaseException], BaseException, TracebackType]
        ] = None,
        duration_ms: float = 0.0,
        env_used: t.Optional[t.Mapping[str, t.Optional[str]]] = None,
    ):""",
        ),
        EditOp(
            rel_path="src/click/testing.py",
            target="""        #: The traceback
        self.exc_info = exc_info""",
            replacement="""        #: The traceback
        self.exc_info = exc_info
        #: Execution duration in milliseconds.
        self.duration_ms: float = float(duration_ms)
        #: Environment overrides passed to invoke.
        self.env_used: t.Dict[str, t.Optional[str]] = dict(env_used) if env_used else {}""",
        ),
        EditOp(
            rel_path="src/click/testing.py",
            target="""    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
""",
            replacement="""    def json(self) -> t.Any:
        \"\"\"Parse command stdout as JSON.\"\"\"
        try:
            return json.loads(self.output)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Output is not valid JSON: {exc}") from exc

    def assert_success(
        self, expected_output_contains: t.Optional[str] = None
    ) -> "Result":
        \"\"\"Assert exit_code == 0 and optionally check substring in output.\"\"\"
        if self.exit_code != 0 or self.exception is not None:
            raise AssertionError(
                f"Command failed (exit_code={self.exit_code}, exception={self.exception!r}): {self.output}"
            )
        if expected_output_contains is not None and expected_output_contains not in self.output:
            raise AssertionError(
                f"Expected {expected_output_contains!r} in output, got: {self.output!r}"
            )
        return self

    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
""",
        ),
        EditOp(
            rel_path="src/click/testing.py",
            target="""        exc_info = None
        with self.isolation(input=input, env=env, color=color) as outstreams:""",
            replacement="""        exc_info = None
        started_at = time.perf_counter()
        with self.isolation(input=input, env=env, color=color) as outstreams:""",
        ),
        EditOp(
            rel_path="src/click/testing.py",
            target="""        return Result(
            runner=self,
            stdout_bytes=stdout,
            stderr_bytes=stderr,
            return_value=return_value,
            exit_code=exit_code,
            exception=exception,
            exc_info=exc_info,  # type: ignore
        )""",
            replacement="""        duration_ms = (time.perf_counter() - started_at) * 1000.0
        return Result(
            runner=self,
            stdout_bytes=stdout,
            stderr_bytes=stderr,
            return_value=return_value,
            exit_code=exit_code,
            exception=exception,
            exc_info=exc_info,  # type: ignore
            duration_ms=duration_ms,
            env_used=env,
        )""",
        ),
    )

    mutant_ops = (
        EditOp(
            rel_path="src/click/testing.py",
            target="""        if self.exit_code != 0 or self.exception is not None:""",
            replacement="""        if False:""",
        ),
    )

    test_code = '''import json
import pytest
import click
from click.testing import CliRunner


def test_result_duration_env_and_json_chaining():
    @click.command()
    def status():
        click.echo(json.dumps({"ok": True, "items": [1, 2]}))

    runner = CliRunner()
    res = runner.invoke(status, env={"APP_ENV": "ci"}).assert_success('"ok": true')
    assert res.duration_ms > 0.0
    assert res.env_used == {"APP_ENV": "ci"}
    assert res.json() == {"ok": True, "items": [1, 2]}


def test_result_assert_success_failures():
    @click.command()
    def fail_cmd():
        click.echo("boom")
        raise click.ClickException("bad state")

    runner = CliRunner()
    res = runner.invoke(fail_cmd)
    with pytest.raises(AssertionError):
        res.assert_success()

    @click.command()
    def ok_cmd():
        click.echo("hello")

    with pytest.raises(AssertionError):
        runner.invoke(ok_cmd).assert_success("missing-substring")


def test_result_json_invalid_raises_value_error():
    @click.command()
    def plain():
        click.echo("not-json")

    runner = CliRunner()
    with pytest.raises(ValueError):
        runner.invoke(plain).json()
'''

    return TaskBlueprint(
        task_id="click-result-structured-metrics",
        title="Structured Execution Telemetry & Assertions on CliRunner Result",
        subsystem="Testing & Observability",
        target_class="Result",
        difficulty="easy",
        tags=("python", "click", "testing", "telemetry"),
        instruction_md=instruction,
        patch_ops=patch_ops,
        mutant_ops=mutant_ops,
        mutant_description="Disables exit_code/exception check in Result.assert_success().",
        feature_test_filename="test_feature_result_metrics.py",
        feature_test_code=test_code,
        fail_to_pass=(
            "tests/test_feature_result_metrics.py::test_result_duration_env_and_json_chaining",
            "tests/test_feature_result_metrics.py::test_result_assert_success_failures",
            "tests/test_feature_result_metrics.py::test_result_json_invalid_raises_value_error",
        ),
        pass_to_pass=("tests/test_testing.py", "tests/test_basic.py"),
    )
