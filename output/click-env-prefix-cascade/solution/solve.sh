#!/bin/bash
set -euo pipefail

cd /app
git apply - <<'__KARYA_PATCH__'
diff --git a/src/click/core.py b/src/click/core.py
index e630501..e58262e 100644
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -284,6 +284,8 @@ class Context:
         token_normalize_func: t.Optional[t.Callable[[str], str]] = None,
         color: t.Optional[bool] = None,
         show_default: t.Optional[bool] = None,
+        auto_envvar_separator: t.Optional[str] = None,
+        envvar_fallback_prefixes: t.Optional[t.Sequence[str]] = None,
     ) -> None:
         #: the parent context or `None` if none exists.
         self.parent = parent
@@ -421,6 +423,34 @@ class Context:
 
         self.auto_envvar_prefix: t.Optional[str] = auto_envvar_prefix
 
+        if auto_envvar_separator is None:
+            auto_envvar_separator = (
+                parent.auto_envvar_separator if parent is not None else "_"
+            )
+        if not auto_envvar_separator:
+            raise ValueError("auto_envvar_separator must be a non-empty string.")
+        self.auto_envvar_separator: str = auto_envvar_separator
+
+        if envvar_fallback_prefixes is None:
+            if (
+                parent is not None
+                and parent.envvar_fallback_prefixes
+                and self.info_name is not None
+            ):
+                normalized_fallbacks = [
+                    f"{p}{self.auto_envvar_separator}{self.info_name.upper().replace('-', '_')}"
+                    for p in parent.envvar_fallback_prefixes
+                ]
+            elif parent is not None:
+                normalized_fallbacks = list(parent.envvar_fallback_prefixes)
+            else:
+                normalized_fallbacks = []
+        else:
+            normalized_fallbacks = [
+                p.upper().replace("-", "_") for p in envvar_fallback_prefixes if p
+            ]
+        self.envvar_fallback_prefixes: t.List[str] = normalized_fallbacks
+
         if color is None and parent is not None:
             color = parent.color
 
@@ -457,6 +487,8 @@ class Context:
             "allow_interspersed_args": self.allow_interspersed_args,
             "ignore_unknown_options": self.ignore_unknown_options,
             "auto_envvar_prefix": self.auto_envvar_prefix,
+            "auto_envvar_separator": self.auto_envvar_separator,
+            "envvar_fallback_prefixes": self.envvar_fallback_prefixes,
         }
 
     def __enter__(self) -> "Context":
@@ -2767,13 +2799,17 @@ class Option(Parameter):
             envvar = self.envvar
 
             if envvar is None:
-                if (
-                    self.allow_from_autoenv
-                    and ctx.auto_envvar_prefix is not None
-                    and self.name is not None
-                ):
-                    envvar = f"{ctx.auto_envvar_prefix}_{self.name.upper()}"
-
+                if self.allow_from_autoenv and self.name is not None:
+                    sep = getattr(ctx, "auto_envvar_separator", "_")
+                    candidates: t.List[str] = []
+                    if ctx.auto_envvar_prefix is not None:
+                        candidates.append(f"{ctx.auto_envvar_prefix}{sep}{self.name.upper()}")
+                    for fb in getattr(ctx, "envvar_fallback_prefixes", ()):
+                        candidates.append(f"{fb}{sep}{self.name.upper()}")
+                    if len(candidates) == 1:
+                        envvar = candidates[0]
+                    elif candidates:
+                        envvar = candidates
             if envvar is not None:
                 var_str = (
                     envvar
@@ -2904,16 +2940,18 @@ class Option(Parameter):
         if rv is not None:
             return rv
 
-        if (
-            self.allow_from_autoenv
-            and ctx.auto_envvar_prefix is not None
-            and self.name is not None
-        ):
-            envvar = f"{ctx.auto_envvar_prefix}_{self.name.upper()}"
-            rv = os.environ.get(envvar)
+        if self.allow_from_autoenv and self.name is not None:
+            sep = getattr(ctx, "auto_envvar_separator", "_")
+            prefixes: t.List[str] = []
+            if ctx.auto_envvar_prefix is not None:
+                prefixes.append(ctx.auto_envvar_prefix)
+            prefixes.extend(getattr(ctx, "envvar_fallback_prefixes", ()))
 
-            if rv:
-                return rv
+            for prefix in prefixes:
+                envvar = f"{prefix}{sep}{self.name.upper()}"
+                rv = os.environ.get(envvar)
+                if rv:
+                    return rv
 
         return None
 
__KARYA_PATCH__
