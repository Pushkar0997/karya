import json
from pathlib import Path
import click


def test_json_help_nested_group_and_options():
    @click.group()
    def app():
        """Root application."""

    @app.command()
    @click.option("--count", type=int, default=3, help="Repeat count.")
    @click.argument("target")
    def sync(count, target):
        """Sync target."""

    @app.command(hidden=True)
    def secret():
        """Hidden command."""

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
