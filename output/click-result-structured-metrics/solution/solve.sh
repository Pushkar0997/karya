#!/bin/bash
set -euo pipefail

cd /app
git apply - <<'__KARYA_PATCH__'
diff --git a/src/click/testing.py b/src/click/testing.py
index 772b215..7de0c6a 100644
--- a/src/click/testing.py
+++ b/src/click/testing.py
@@ -1,10 +1,12 @@
 import contextlib
 import io
+import json
 import os
 import shlex
 import shutil
 import sys
 import tempfile
+import time
 import typing as t
 from types import TracebackType
 
@@ -113,6 +115,8 @@ class Result:
         exc_info: t.Optional[
             t.Tuple[t.Type[BaseException], BaseException, TracebackType]
         ] = None,
+        duration_ms: float = 0.0,
+        env_used: t.Optional[t.Mapping[str, t.Optional[str]]] = None,
     ):
         #: The runner that created the result
         self.runner = runner
@@ -130,6 +134,10 @@ class Result:
         self.exception = exception
         #: The traceback
         self.exc_info = exc_info
+        #: Execution duration in milliseconds.
+        self.duration_ms: float = float(duration_ms)
+        #: Environment overrides passed to invoke.
+        self.env_used: t.Dict[str, t.Optional[str]] = dict(env_used) if env_used else {}
 
     @property
     def output(self) -> str:
@@ -152,6 +160,27 @@ class Result:
             "\r\n", "\n"
         )
 
+    def json(self) -> t.Any:
+        """Parse command stdout as JSON."""
+        try:
+            return json.loads(self.output)
+        except json.JSONDecodeError as exc:
+            raise ValueError(f"Output is not valid JSON: {exc}") from exc
+
+    def assert_success(
+        self, expected_output_contains: t.Optional[str] = None
+    ) -> "Result":
+        """Assert exit_code == 0 and optionally check substring in output."""
+        if self.exit_code != 0 or self.exception is not None:
+            raise AssertionError(
+                f"Command failed (exit_code={self.exit_code}, exception={self.exception!r}): {self.output}"
+            )
+        if expected_output_contains is not None and expected_output_contains not in self.output:
+            raise AssertionError(
+                f"Expected {expected_output_contains!r} in output, got: {self.output!r}"
+            )
+        return self
+
     def __repr__(self) -> str:
         exc_str = repr(self.exception) if self.exception else "okay"
         return f"<{type(self).__name__} {exc_str}>"
@@ -395,6 +424,7 @@ class CliRunner:
             traceback if available.
         """
         exc_info = None
+        started_at = time.perf_counter()
         with self.isolation(input=input, env=env, color=color) as outstreams:
             return_value = None
             exception: t.Optional[BaseException] = None
@@ -441,6 +471,7 @@ class CliRunner:
                 else:
                     stderr = outstreams[1].getvalue()  # type: ignore
 
+        duration_ms = (time.perf_counter() - started_at) * 1000.0
         return Result(
             runner=self,
             stdout_bytes=stdout,
@@ -449,6 +480,8 @@ class CliRunner:
             exit_code=exit_code,
             exception=exception,
             exc_info=exc_info,  # type: ignore
+            duration_ms=duration_ms,
+            env_used=env,
         )
 
     @contextlib.contextmanager
__KARYA_PATCH__
