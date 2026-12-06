import pytest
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
