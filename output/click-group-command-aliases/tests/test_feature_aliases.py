import pytest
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
        """List all items."""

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
