import json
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
