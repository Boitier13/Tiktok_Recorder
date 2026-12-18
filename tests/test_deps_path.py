"""deps.ensure_interpreter_scripts_on_path: venv tools found without activation."""
import json
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from msr import deps as deps_mod
from msr.deps import ensure_interpreter_scripts_on_path, interpreter_script_dirs


class ToolProbeRetryTests(unittest.TestCase):
    """A first-run antivirus scan can time out the probe — retry once, fail fast if absent."""

    _TIMEOUT = ["yt-dlp", "--version"]

    def test_timeout_is_retried_once_and_can_succeed(self):
        timeout = subprocess.TimeoutExpired(self._TIMEOUT, deps_mod.TOOL_PROBE_TIMEOUT)
        ok = mock.Mock(returncode=0, stdout="2025.1.1\n", stderr="")
        with mock.patch.object(deps_mod.subprocess, "run",
                               side_effect=[timeout, ok]) as run:
            self.assertEqual(deps_mod.check_ytdlp(), "2025.1.1")
        self.assertEqual(run.call_count, 2)

    def test_a_second_timeout_gives_up(self):
        timeout = subprocess.TimeoutExpired(self._TIMEOUT, deps_mod.TOOL_PROBE_TIMEOUT)
        with mock.patch.object(deps_mod.subprocess, "run",
                               side_effect=timeout) as run:
            self.assertIsNone(deps_mod.check_ytdlp())
        self.assertEqual(run.call_count, 2)

    def test_absent_tool_fails_fast_without_a_retry(self):
        with mock.patch.object(deps_mod.subprocess, "run",
                               side_effect=FileNotFoundError) as run:
            self.assertIsNone(deps_mod.check_ytdlp())
        self.assertEqual(run.call_count, 1)

    def test_streamlink_gets_the_same_timeout_retry(self):
        timeout = subprocess.TimeoutExpired(["streamlink", "--version"],
                                            deps_mod.TOOL_PROBE_TIMEOUT)
        ok = mock.Mock(returncode=0, stdout="streamlink 6.11.0\n", stderr="")
        with mock.patch.object(deps_mod.subprocess, "run",
                               side_effect=[timeout, ok]) as run:
            self.assertEqual(deps_mod.check_streamlink(), "6.11.0")
        self.assertEqual(run.call_count, 2)


class ToolVersionsAndRecheckTests(unittest.TestCase):
    def test_tool_versions_is_cached_in_the_env_for_workers(self):
        saved = os.environ.pop(deps_mod.TOOL_VERSIONS_ENV, None)
        try:
            with mock.patch.object(deps_mod, "check_ytdlp", return_value="2025.1.1") as ytdlp, \
                    mock.patch.object(deps_mod, "check_streamlink", return_value="6.11.0"), \
                    mock.patch.object(deps_mod, "check_ffmpeg", return_value="7.0"), \
                    mock.patch.object(deps_mod, "check_deno", return_value="2.3.1"):
                found = deps_mod._tool_versions()
            self.assertEqual(found["yt-dlp"], "2025.1.1")
            self.assertEqual(ytdlp.call_count, 1)  # the probe itself decides about retries
            cached = json.loads(os.environ[deps_mod.TOOL_VERSIONS_ENV])
            self.assertEqual(cached["yt-dlp"], "2025.1.1")
        finally:
            if saved is None:
                os.environ.pop(deps_mod.TOOL_VERSIONS_ENV, None)
            else:
                os.environ[deps_mod.TOOL_VERSIONS_ENV] = saved

    def test_recheck_updates_the_flags_and_the_child_cache(self):
        saved = os.environ.pop(deps_mod.TOOL_VERSIONS_ENV, None)
        try:
            with mock.patch.object(deps_mod, "check_ytdlp", return_value="2025.1.1"):
                self.assertTrue(deps_mod.recheck_ytdlp())
            self.assertTrue(deps_mod.HAS_YTDLP)
            cached = json.loads(os.environ[deps_mod.TOOL_VERSIONS_ENV])
            self.assertEqual(cached["yt-dlp"], "2025.1.1")
        finally:
            if saved is None:
                os.environ.pop(deps_mod.TOOL_VERSIONS_ENV, None)
            else:
                os.environ[deps_mod.TOOL_VERSIONS_ENV] = saved


class InterpreterPathTests(unittest.TestCase):
    def _fake_python(self, root, sub=None):
        d = os.path.join(root, sub) if sub else root
        os.makedirs(d, exist_ok=True)
        exe = os.path.join(d, "python.exe")
        open(exe, "w").close()
        return exe

    def test_system_install_adds_scripts_dir(self):
        with tempfile.TemporaryDirectory() as root:
            exe = self._fake_python(root)
            os.makedirs(os.path.join(root, "Scripts"))
            dirs = interpreter_script_dirs(exe)
            self.assertEqual(dirs, [root, os.path.join(root, "Scripts")])

    def test_prepends_and_dedupes(self):
        with tempfile.TemporaryDirectory() as root:
            exe = self._fake_python(root, "Scripts")
            scripts = os.path.dirname(exe)
            # Drive-letter paths are one PATH entry only where ';' is the
            # separator. On POSIX, ':' would split "C:\other" into "C" and
            # "\other", which is the same split the OS itself would do.
            other = r"C:\other" if os.name == "nt" else os.path.join(root, "other")
            env = {"PATH": os.pathsep.join([other, scripts])}
            added = ensure_interpreter_scripts_on_path(env, exe)
            self.assertEqual(added, [])
            self.assertEqual(env["PATH"].split(os.pathsep), [scripts, other])

    def test_empty_path(self):
        with tempfile.TemporaryDirectory() as root:
            exe = self._fake_python(root)
            env = {}
            added = ensure_interpreter_scripts_on_path(env, exe)
            self.assertEqual(added, [root])
            self.assertEqual(env["PATH"], root)

    def test_missing_dirs_skipped(self):
        exe = os.path.join(tempfile.gettempdir(), "no_such_dir_msr", "python.exe")
        self.assertEqual(interpreter_script_dirs(exe), [])


if __name__ == "__main__":
    unittest.main()
