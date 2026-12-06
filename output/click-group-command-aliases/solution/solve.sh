#!/bin/bash
set -euo pipefail

cd /app
git apply - <<'__KARYA_PATCH__'
diff --git a/src/click/core.py b/src/click/core.py
index e630501..8f9739a 100644
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -1217,6 +1217,7 @@ class Command(BaseCommand):
         no_args_is_help: bool = False,
         hidden: bool = False,
         deprecated: bool = False,
+        aliases: t.Optional[t.Sequence[str]] = None,
     ) -> None:
         super().__init__(name, context_settings)
         #: the callback to execute when the command fires.  This might be
@@ -1235,6 +1236,11 @@ class Command(BaseCommand):
         self.no_args_is_help = no_args_is_help
         self.hidden = hidden
         self.deprecated = deprecated
+        seen_aliases: t.List[str] = []
+        for alias in aliases or ():
+            if alias and alias != name and alias not in seen_aliases:
+                seen_aliases.append(alias)
+        self.aliases: t.Tuple[str, ...] = tuple(seen_aliases)
 
     def to_info_dict(self, ctx: Context) -> t.Dict[str, t.Any]:
         info_dict = super().to_info_dict(ctx)
@@ -1245,6 +1251,7 @@ class Command(BaseCommand):
             short_help=self.short_help,
             hidden=self.hidden,
             deprecated=self.deprecated,
+            aliases=list(self.aliases),
         )
         return info_dict
 
@@ -1638,8 +1645,14 @@ class MultiCommand(Command):
 
             rows = []
             for subcommand, cmd in commands:
+                cmd_aliases = getattr(cmd, "aliases", ())
+                display_name = (
+                    f"{subcommand} ({', '.join(cmd_aliases)})"
+                    if cmd_aliases
+                    else subcommand
+                )
                 help = cmd.get_short_help_str(limit)
-                rows.append((subcommand, help))
+                rows.append((display_name, help))
 
             if rows:
                 with formatter.section(_("Commands")):
@@ -1840,8 +1853,37 @@ class Group(MultiCommand):
 
         #: The registered subcommands by their exported names.
         self.commands: t.MutableMapping[str, Command] = commands
+        self._aliases: t.Dict[str, str] = {}
+        for cmd_name, cmd in list(self.commands.items()):
+            self._register_aliases(cmd_name, getattr(cmd, "aliases", ()))
+
+    def _register_aliases(
+        self, name: str, aliases: t.Sequence[str]
+    ) -> t.Tuple[str, ...]:
+        registered: t.List[str] = []
+        for alias in aliases:
+            if not alias or alias == name:
+                continue
+            if alias in self.commands:
+                raise ValueError(
+                    f"Alias {alias!r} conflicts with existing command {alias!r}."
+                )
+            existing = self._aliases.get(alias)
+            if existing is not None and existing != name:
+                raise ValueError(
+                    f"Alias {alias!r} is already registered for command {existing!r}."
+                )
+            self._aliases[alias] = name
+            if alias not in registered:
+                registered.append(alias)
+        return tuple(registered)
 
-    def add_command(self, cmd: Command, name: t.Optional[str] = None) -> None:
+    def add_command(
+        self,
+        cmd: Command,
+        name: t.Optional[str] = None,
+        aliases: t.Optional[t.Sequence[str]] = None,
+    ) -> None:
         """Registers another :class:`Command` with this group.  If the name
         is not provided, the name of the command is used.
         """
@@ -1849,6 +1891,13 @@ class Group(MultiCommand):
         if name is None:
             raise TypeError("Command has no name.")
         _check_multicommand(self, name, cmd, register=True)
+        merged: t.List[str] = []
+        for alias in (*getattr(cmd, "aliases", ()), *(aliases or ())):
+            if alias and alias != name and alias not in merged:
+                merged.append(alias)
+        registered = self._register_aliases(name, merged)
+        if registered:
+            cmd.aliases = registered
         self.commands[name] = cmd
 
     @t.overload
@@ -1953,7 +2002,13 @@ class Group(MultiCommand):
         return decorator
 
     def get_command(self, ctx: Context, cmd_name: str) -> t.Optional[Command]:
-        return self.commands.get(cmd_name)
+        rv = self.commands.get(cmd_name)
+        if rv is not None:
+            return rv
+        canonical = self._aliases.get(cmd_name)
+        if canonical is not None:
+            return self.commands.get(canonical)
+        return None
 
     def list_commands(self, ctx: Context) -> t.List[str]:
         return sorted(self.commands)
__KARYA_PATCH__
