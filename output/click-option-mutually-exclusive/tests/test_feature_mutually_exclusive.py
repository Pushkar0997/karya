import click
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
