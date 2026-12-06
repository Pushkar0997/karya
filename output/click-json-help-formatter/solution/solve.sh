#!/bin/bash
set -euo pipefail

cd /app
git apply - <<'__KARYA_PATCH__'
diff --git a/src/click/core.py b/src/click/core.py
index e630501..4481025 100644
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -710,6 +710,15 @@ class Context:
         """
         return self.command.get_help(self)
 
+    def get_help_json(
+        self, indent: t.Optional[int] = 2, include_hidden: bool = False
+    ) -> str:
+        """Return a deterministic JSON representation of this command's help."""
+        import json
+
+        data = self.command.get_help_dict(self, include_hidden=include_hidden)
+        return json.dumps(data, indent=indent, sort_keys=True)
+
     def _make_sub_context(self, command: "Command") -> "Context":
         """Create a new context of the same type as this context, but
         for a new command.
@@ -1334,6 +1343,82 @@ class Command(BaseCommand):
         self.format_help(ctx, formatter)
         return formatter.getvalue().rstrip("\n")
 
+    def get_help_dict(
+        self, ctx: Context, include_hidden: bool = False
+    ) -> t.Dict[str, t.Any]:
+        """Return a JSON-serializable schema dictionary for this command."""
+        import json
+
+        def _json_safe(val: t.Any) -> t.Any:
+            if val is None or isinstance(val, (bool, int, float, str)):
+                return val
+            if isinstance(val, (list, tuple)):
+                return [_json_safe(v) for v in val]
+            if isinstance(val, dict):
+                return {str(k): _json_safe(v) for k, v in val.items()}
+            try:
+                json.dumps(val)
+                return val
+            except TypeError:
+                return str(val) if not callable(val) else None
+
+        options_out: t.List[t.Dict[str, t.Any]] = []
+        arguments_out: t.List[t.Dict[str, t.Any]] = []
+        for param in self.get_params(ctx):
+            if isinstance(param, Option):
+                if param.hidden and not include_hidden:
+                    continue
+                raw_default = param.default
+                if callable(raw_default):
+                    safe_default = None
+                else:
+                    safe_default = _json_safe(raw_default)
+                options_out.append(
+                    {
+                        "name": param.name,
+                        "opts": list(param.opts),
+                        "secondary_opts": list(param.secondary_opts),
+                        "type": param.type.name,
+                        "required": param.required,
+                        "is_flag": param.is_flag,
+                        "multiple": param.multiple,
+                        "default": safe_default,
+                        "envvar": _json_safe(param.envvar),
+                        "help": param.help,
+                    }
+                )
+            elif isinstance(param, Argument):
+                arguments_out.append(
+                    {
+                        "name": param.name,
+                        "type": param.type.name,
+                        "required": param.required,
+                        "nargs": param.nargs,
+                        "metavar": param.make_metavar(),
+                    }
+                )
+
+        commands_out: t.Dict[str, t.Any] = {}
+        if isinstance(self, MultiCommand):
+            for sub_name in self.list_commands(ctx):
+                sub_cmd = self.get_command(ctx, sub_name)
+                if sub_cmd is None or (sub_cmd.hidden and not include_hidden):
+                    continue
+                sub_ctx = Context(sub_cmd, parent=ctx, info_name=sub_name)
+                commands_out[sub_name] = sub_cmd.get_help_dict(
+                    sub_ctx, include_hidden=include_hidden
+                )
+
+        return {
+            "name": ctx.info_name or self.name,
+            "help": self.help,
+            "short_help": self.get_short_help_str(),
+            "deprecated": self.deprecated,
+            "options": options_out,
+            "arguments": arguments_out,
+            "commands": commands_out,
+        }
+
     def get_short_help_str(self, limit: int = 45) -> str:
         """Gets short help for the command or makes it by shortening the
         long help string.
__KARYA_PATCH__
