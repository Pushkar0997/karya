#!/bin/bash
set -euo pipefail

cd /app
git apply - <<'__KARYA_PATCH__'
diff --git a/src/click/core.py b/src/click/core.py
index e630501..894f089 100644
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -1413,9 +1413,32 @@ class Command(BaseCommand):
         parser = self.make_parser(ctx)
         opts, args, param_order = parser.parse_args(args=args)
 
-        for param in iter_params_for_processing(param_order, self.get_params(ctx)):
+        processed_params = self.get_params(ctx)
+        for param in iter_params_for_processing(param_order, processed_params):
             value, args = param.handle_parse_result(ctx, opts, args)
 
+        if not ctx.resilient_parsing:
+            by_name = {p.name: p for p in processed_params if p.name is not None}
+            active_sources = {ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT}
+            for param in processed_params:
+                conflicts = getattr(param, "mutually_exclusive_with", ())
+                if not conflicts or param.name is None:
+                    continue
+                if ctx.get_parameter_source(param.name) not in active_sources:
+                    continue
+                for other_name in conflicts:
+                    if ctx.get_parameter_source(other_name) in active_sources:
+                        other_param = by_name.get(other_name)
+                        p_label = param.opts[0] if param.opts else param.name
+                        o_label = (
+                            other_param.opts[0]
+                            if other_param is not None and other_param.opts
+                            else other_name
+                        )
+                        ctx.fail(
+                            f"Illegal usage: '{p_label}' is mutually exclusive with '{o_label}'."
+                        )
+
         if args and not ctx.allow_extra_args and not ctx.resilient_parsing:
             ctx.fail(
                 ngettext(
@@ -2530,6 +2553,7 @@ class Option(Parameter):
         hidden: bool = False,
         show_choices: bool = True,
         show_envvar: bool = False,
+        mutually_exclusive_with: t.Optional[t.Sequence[str]] = None,
         **attrs: t.Any,
     ) -> None:
         if help:
@@ -2607,6 +2631,9 @@ class Option(Parameter):
         self.show_default = show_default
         self.show_choices = show_choices
         self.show_envvar = show_envvar
+        self.mutually_exclusive_with: t.Tuple[str, ...] = tuple(
+            mutually_exclusive_with or ()
+        )
 
         if __debug__:
             if self.nargs == -1:
@@ -2639,6 +2666,7 @@ class Option(Parameter):
             flag_value=self.flag_value,
             count=self.count,
             hidden=self.hidden,
+            mutually_exclusive_with=list(self.mutually_exclusive_with),
         )
         return info_dict
 
@@ -2763,6 +2791,11 @@ class Option(Parameter):
         help = self.help or ""
         extra = []
 
+        if getattr(self, "mutually_exclusive_with", ()):
+            extra.append(
+                f"mutually exclusive with: {', '.join(self.mutually_exclusive_with)}"
+            )
+
         if self.show_envvar:
             envvar = self.envvar
 
__KARYA_PATCH__
