"""Doctor and init report missing folder trust and login. They never write a CLI's trust file or start a sign-in."""
import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_runtime import RuntimeCase, fleet  # noqa: E402


def provider(name: str, **extra) -> dict:
    base = {"bin": name, "launch": "{bin} --model {model} {prompt}", "enabled": True,
            "profiles": {"worker": {"args": "", "level": "workspace-write"},
                         "review": {"args": "", "level": "read-only"}}}
    base.update(extra)
    return base


class TrustReads(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.repo = self.home / "repo"
        self.repo.mkdir()
        self.cache = self.home / "cache"
        env = patch.dict(os.environ, {"HOME": str(self.home), "XDG_CACHE_HOME": str(self.cache)})
        env.start()
        self.addCleanup(env.stop)
        self.cfg = {"defaults": dict(fleet.DEFAULTS), "providers": {}}
        self.assertIs(fleet.DEFAULTS["auto_trust"], False)
        self.assertIs(self.cfg["defaults"]["auto_trust"], False)

    def claude(self, **extra) -> dict:
        return provider("claude", trust="claude-config", login="claude auth status",
                        login_ok='"loggedIn": true', **extra)

    def test_a_missing_binary_is_missing_and_not_logged_out(self):
        cfg = {"defaults": dict(fleet.DEFAULTS), "providers": {
            "gone": provider("no-such-fleet-bin-xyz", login="echo nope", login_ok="Logged in")}}
        text = fleet.owner_action_block(cfg, self.repo)
        self.assertIn("- gone: missing binary 'no-such-fleet-bin-xyz'", text)
        self.assertNotIn("not logged in", text)

    def test_login_fix_names_the_sign_in_and_is_not_a_command_doctor_runs(self):
        self.assertEqual(fleet.login_fix("claude", self.claude()), "fix: claude auth login")
        self.assertEqual(fleet.login_fix("codex", {"login": "codex login status", "bin": "codex"}), "fix: codex login")
        self.assertEqual(fleet.login_fix("co", {"bin": "claude", "login": "claude auth status",
                                                "account_env": "CLAUDE_CONFIG_DIR",
                                                "env": {"CLAUDE_CONFIG_DIR": "~/claude-co"}}),
                         "fix: CLAUDE_CONFIG_DIR=" + __import__("shlex").quote(str(Path("~/claude-co").expanduser()))
                         + " claude auth login")

    def test_missing_claude_trust_names_the_checkout_and_writes_nothing(self):
        gaps = fleet.untrusted_labels(self.cfg, self.claude(), self.repo)
        self.assertEqual(gaps, [f"checkout {self.repo}"])
        self.assertFalse(any("worktree" in gap for gap in gaps))
        self.assertFalse((self.home / ".claude.json").exists())

    def test_a_broken_trust_file_is_named_and_left_alone(self):
        path = self.home / ".claude.json"
        path.write_text("{not json")
        before = path.read_bytes()
        gaps = fleet.untrusted_labels(self.cfg, self.claude(), self.repo)
        self.assertIn("could not read trust data", gaps[0])
        self.assertEqual(path.read_bytes(), before)

    def test_trusted_paths_and_auto_trust_leave_no_gap(self):
        root = str(fleet.worktree_home(self.cfg).resolve())
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            str(self.repo.resolve()): {"hasTrustDialogAccepted": True},
            root: {"hasTrustDialogAccepted": True}}}))
        self.assertEqual(fleet.untrusted_labels(self.cfg, self.claude(), self.repo), [])
        self.cfg["defaults"]["auto_trust"] = True
        (self.home / ".claude.json").write_text("{}")  # launch will write the trust into it
        self.assertEqual(fleet.untrusted_labels(self.cfg, self.claude(), self.repo), [])
        (self.home / ".claude.json").unlink()  # nothing for auto_trust to write: the trust screen still shows
        self.assertEqual(fleet.untrusted_labels(self.cfg, self.claude(), self.repo),
                         [f"checkout {self.repo.resolve()}"])
        self.assertFalse((self.home / ".claude.json").exists())

    def linked_worktree(self) -> Path:
        """self.repo as a git checkout with one commit, and a linked worktree of it (`git worktree add`)."""
        git = lambda *args: subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)
        git("init", "-q")
        git("-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "base")
        linked = self.home / "linked"
        git("worktree", "add", "-q", "--detach", str(linked))
        return linked

    def test_claude_trusts_a_linked_worktree_through_its_main_checkout(self):
        """Claude Code reads a linked worktree's trust from its main checkout (checked on 2.1.334: no trust screen in
        a worktree of a trusted checkout), so doctor run from one must not report it untrusted."""
        linked = self.linked_worktree()
        self.assertEqual(fleet.main_checkout(str(linked)), str(self.repo))
        self.assertIsNone(fleet.main_checkout(str(self.repo)))            # a main checkout has none
        self.assertIsNone(fleet.main_checkout(str(self.home)))            # nor a folder outside any repository
        self.assertEqual(fleet.untrusted_labels(self.cfg, self.claude(), linked),
                         [f"main checkout {self.repo} (this checkout is a git worktree of it)"])
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            str(self.repo): {"hasTrustDialogAccepted": True}}}))
        self.assertEqual(fleet.untrusted_labels(self.cfg, self.claude(), linked), [])
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            str(linked): {"hasTrustDialogAccepted": True}}}))            # trusted by its own path: also no gap
        self.assertEqual(fleet.untrusted_labels(self.cfg, self.claude(), linked), [])

    def test_codex_reads_a_linked_worktrees_own_trust(self):
        """Only Claude is known to follow the main checkout; Codex is still checked on the worktree's own path."""
        linked = self.linked_worktree()
        codex = provider("codex", trust="codex-flag", account_env="CODEX_HOME", default_home=str(self.home / "codex"))
        (self.home / "codex").mkdir()
        (self.home / "codex" / "config.toml").write_text(f'[projects."{self.repo}"]\ntrust_level = "trusted"\n')
        self.assertEqual(fleet.untrusted_labels(self.cfg, codex, linked), [f"checkout {linked}"])

    def test_auto_trust_from_a_linked_worktree_marks_the_main_checkout_too(self):
        linked = self.linked_worktree()
        (self.home / ".claude.json").write_text("{}")
        self.cfg["defaults"]["auto_trust"] = True
        self.assertEqual(fleet.prepare_trust(self.cfg, "claude", self.claude(), linked), "")
        projects = json.loads((self.home / ".claude.json").read_text())["projects"]
        self.assertEqual({path for path, entry in projects.items() if entry["hasTrustDialogAccepted"]},
                         {str(linked), str(self.repo)})

    def test_codex_and_agy_read_their_own_stores(self):
        codex = provider("codex", trust="codex-flag", account_env="CODEX_HOME", default_home=str(self.home / "codex"))
        agy = provider("agy", trust="agy-settings")
        checkout, tree = str(self.repo.resolve()), str(fleet.worktree_home(self.cfg).resolve())
        codex_home = self.home / "codex"
        codex_home.mkdir()
        (codex_home / "config.toml").write_text(f'[projects."{checkout}"]\ntrust_level = "trusted"\n')
        agy_file = Path(fleet.AGY_SETTINGS).expanduser()
        agy_file.parent.mkdir(parents=True)
        agy_file.write_text(json.dumps({"trustedWorkspaces": [checkout, tree]}))
        self.assertEqual(fleet.untrusted_labels(self.cfg, codex, self.repo), [])
        self.assertEqual(fleet.untrusted_labels(self.cfg, agy, self.repo), [])
        self.assertEqual((codex_home / "config.toml").read_text().count("trust_level"), 1)


class DoctorTrust(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.repo = self.home / "repo"
        self.repo.mkdir()
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.log = self.home / "cli.log"
        script = self.bin / "claude"
        script.write_text("#!/bin/bash\n"
                          f"echo \"$*\" >> {self.log}\n"
                          "if [ \"$1\" = auth ]; then\n"
                          "  if read -t 1 dummy; then echo stdin-had-data >> " + str(self.log) + "; fi\n"
                          "  echo '{\"loggedIn\": false}'\n"
                          "  exit 1\n"
                          "fi\n"
                          "echo '--model'\n")
        script.chmod(0o755)
        (self.bin / "cursor-agent").write_text("#!/bin/sh\necho '--model'\n")
        (self.bin / "cursor-agent").chmod(0o755)
        env = patch.dict(os.environ, {"HOME": str(self.home), "XDG_CACHE_HOME": str(self.home / "cache"),
                                      "PATH": f"{self.bin}:{os.environ['PATH']}"})
        env.start()
        self.addCleanup(env.stop)

    def doctor(self, providers: dict, outside: bool = False, **defaults) -> tuple[int, str]:
        cfg = {"defaults": dict(fleet.DEFAULTS, **defaults), "providers": providers}
        out = io.StringIO()
        root = (patch.object(fleet, "repo_root", side_effect=fleet.FleetError("not a git repository")) if outside
                else patch.object(fleet, "repo_root", return_value=self.repo))
        with root, \
                patch.object(fleet, "cmux", return_value=""), patch.object(fleet.Tmux, "check", return_value="tmux"), \
                patch.object(fleet, "skill_dirs", return_value={}), patch.object(fleet, "companion_skills", return_value={}), \
                patch.object(fleet, "trust_claude", side_effect=AssertionError("doctor wrote claude trust")), \
                patch.object(fleet, "trust_agy", side_effect=AssertionError("doctor wrote agy trust")), \
                contextlib.redirect_stdout(out):
            code = fleet.cmd_doctor(type("A", (), {"providers": list(providers)})(), cfg)
        return code, out.getvalue()

    def test_doctor_fails_untrusted_and_logged_out_and_names_the_fix(self):
        (self.home / ".claude.json").write_text('{"projects": {}}')  # the CLI ran once, elsewhere
        code, text = self.doctor({"claude": provider("claude", trust="claude-config", login="claude auth status",
                                                     login_ok='"loggedIn": true')})
        self.assertEqual(code, 1, text)
        self.assertEqual(text.count("owner action needed"), 0)
        self.assertIn(f"NOT TRUSTED: checkout {self.repo.resolve()}", text)
        self.assertNotIn("worktree root", text)
        self.assertIn("open the CLI once in the checkout and accept", text)
        self.assertIn("set auto_trust = true under [defaults]", text)
        self.assertIn("~/.claude.json", text)
        self.assertIn("explicit owner opt-in", text)
        self.assertIn("the default stays false", text)
        self.assertIn("LOGIN CHECK FAILED", text)
        self.assertIn("fix: claude auth login", text)
        log = self.log.read_text()
        self.assertNotIn("auth login", log)
        self.assertIn("auth status", log)
        self.assertNotIn("stdin-had-data", log)
        self.assertEqual((self.home / ".claude.json").read_text(), '{"projects": {}}')  # doctor writes nothing

    def test_a_missing_cli_config_file_is_fixed_by_opening_the_cli_not_by_auto_trust(self):
        code, text = self.doctor({"claude": provider("claude", trust="claude-config", login="claude auth status",
                                                     login_ok='"loggedIn": true')})
        self.assertEqual(code, 1, text)
        self.assertIn("fix: run claude once in the checkout and accept its trust screen (~/.claude.json does not "
                      "exist yet, so auto_trust has no file to write)", text)
        self.assertNotIn("set auto_trust = true", text)
        self.assertFalse((self.home / ".claude.json").exists())

    def test_auto_trust_does_not_fail_the_trust_check_or_write(self):
        (self.home / ".claude.json").write_text("{}")  # the CLI ran once, so launch has a file to write
        code, text = self.doctor({"claude": provider("claude", trust="claude-config", login="echo ok", login_ok="ok")},
                                 auto_trust=True)
        self.assertEqual(code, 0, text)
        self.assertNotIn("NOT TRUSTED", text)
        self.assertEqual((self.home / ".claude.json").read_text(), "{}")
        self.assertIs(fleet.DEFAULTS["auto_trust"], False)

    def test_auto_trust_cannot_cover_a_cli_that_never_ran(self):
        code, text = self.doctor({"claude": provider("claude", trust="claude-config", login="echo ok", login_ok="ok")},
                                 auto_trust=True)
        self.assertEqual(code, 1, text)
        self.assertIn("NOT TRUSTED", text)
        self.assertIn("fix: run claude once in the checkout", text)
        self.assertFalse((self.home / ".claude.json").exists())

    def test_a_second_account_that_never_ran_is_told_to_run_its_own_cli(self):
        second = provider("claude", trust="claude-config", login="echo ok", login_ok="ok",
                          account_env="CLAUDE_CONFIG_DIR", env={"CLAUDE_CONFIG_DIR": str(self.home / "claude-co")})
        code, text = self.doctor({"claude-2": second})
        self.assertEqual(code, 1, text)
        self.assertIn(f"fix: run CLAUDE_CONFIG_DIR={self.home / 'claude-co'} claude once in the checkout", text)
        self.assertIn("claude-co/.claude.json does not exist yet", text)

    def test_a_cli_without_folder_trust_is_not_failed_for_it(self):
        code, text = self.doctor({"cursor": provider("cursor-agent", login="cursor-agent status", login_ok="Logged in")})
        self.assertEqual(code, 1, text)
        self.assertNotIn("NOT TRUSTED", text)
        self.assertIn("fix: cursor-agent login", text)

    def test_a_disabled_cli_is_not_checked(self):
        code, text = self.doctor({"claude": provider("claude", enabled=False, trust="claude-config",
                                                     login="claude auth status", login_ok='"loggedIn": true')})
        self.assertEqual(code, 0, text)
        self.assertIn("off", text)
        self.assertNotIn("NOT TRUSTED", text)
        self.assertFalse(self.log.exists())

    def test_a_trusted_checkout_with_no_worktrees_exits_0(self):
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            str(self.repo.resolve()): {"hasTrustDialogAccepted": True}}}))
        code, text = self.doctor({"claude": provider("claude", trust="claude-config", login="echo ok", login_ok="ok")})
        self.assertEqual(code, 0, text)
        self.assertNotIn("NOT TRUSTED", text)
        self.assertNotIn("worktree root", text)
        self.assertNotIn("note:", text)
        self.assertFalse(any("worktrees" in line for line in text.splitlines()))

    def test_a_claude_worktree_run_has_no_trust_note(self):
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            str(self.repo.resolve()): {"hasTrustDialogAccepted": True}}}))
        run = self.repo / ".fleet" / "runs" / "demo"
        run.mkdir(parents=True)
        (run / "run.json").write_text(json.dumps({"schema": 2, "run": "demo", "options": {"isolation": "worktree"}}))
        code, text = self.doctor({"claude": provider("claude", trust="claude-config", login="echo ok", login_ok="ok")})
        self.assertEqual(code, 0, text)
        self.assertNotIn("NOT TRUSTED", text)
        self.assertNotIn("each worker tree", text)

    def test_a_codex_worktree_run_names_the_trust_screen(self):
        checkout = str(self.repo.resolve())
        codex_home = self.home / "codex"
        codex_home.mkdir()
        (codex_home / "config.toml").write_text(f'[projects."{checkout}"]\ntrust_level = "trusted"\n')
        (self.bin / "codex").write_text("#!/bin/sh\necho ok\n")
        (self.bin / "codex").chmod(0o755)
        run = self.repo / ".fleet" / "runs" / "demo"
        run.mkdir(parents=True)
        (run / "run.json").write_text(json.dumps({"schema": 2, "run": "demo", "options": {"isolation": "worktree"}}))
        code, text = self.doctor({"codex": provider(
            "codex", trust="codex-flag", account_env="CODEX_HOME", default_home=str(codex_home),
            login="echo ok", login_ok="ok")})
        self.assertEqual(code, 0, text)
        self.assertIn("each worker tree may need trust for codex", text)
        self.assertIn("fleet agents", text)
        self.assertIn("sets auto_trust", text)
        self.assertNotIn("~/.claude.json", text)
        self.assertNotIn("Open the CLI once in that tree", text)

    def test_doctor_names_an_unconfirmed_login_without_sending_the_lead_back_to_doctor(self):
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            str(self.repo.resolve()): {"hasTrustDialogAccepted": True}}}))

        def unconfirmed(p, timeout=60):
            return ("unconfirmed", "")
        unconfirmed.__defaults__ = fleet.login_check.__defaults__
        with patch.object(fleet, "login_check", unconfirmed):
            code, text = self.doctor({"claude": provider(
                "claude", trust="claude-config", login="claude auth status", login_ok='"loggedIn": true')})
        self.assertEqual(code, 1, text)
        seconds = f"{fleet.login_check.__defaults__[0]:g}"
        self.assertIn(f"claude: login not confirmed within {seconds} s; retry, or run claude auth status", text)
        self.assertNotIn("run fleet doctor", text)
        self.assertNotIn("LOGIN CHECK FAILED", text)

    def test_an_unconfirmed_second_account_names_its_env_prefix(self):
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            str(self.repo.resolve()): {"hasTrustDialogAccepted": True}}}))
        second = provider(
            "claude", trust="claude-config", login="claude auth status", login_ok='"loggedIn": true',
            account_env="CLAUDE_CONFIG_DIR", env={"CLAUDE_CONFIG_DIR": "~/claude-co"})
        prefix = fleet.shown_env_prefix(second)
        self.assertTrue(prefix.startswith("CLAUDE_CONFIG_DIR="))

        def unconfirmed(p, timeout=60):
            return ("unconfirmed", "")
        unconfirmed.__defaults__ = fleet.login_check.__defaults__
        with patch.object(fleet, "login_check", unconfirmed):
            code, text = self.doctor({"claude-2": second})
        self.assertEqual(code, 1, text)
        seconds = f"{fleet.login_check.__defaults__[0]:g}"
        self.assertIn(f"claude-2: login not confirmed within {seconds} s; retry, or run {prefix}claude auth status", text)
        self.assertNotIn("retry, or run claude auth status", text)

    def test_doctor_outside_a_git_repo_skips_trust_and_exits_0(self):
        code, text = self.doctor({"claude": provider("claude", trust="claude-config", login="echo ok", login_ok="ok")},
                                 outside=True)
        self.assertEqual(code, 0, text)
        self.assertIn("no git checkout here, so the folder trust check is skipped", text)
        self.assertNotIn("NOT TRUSTED", text)

    def test_a_second_claude_account_names_its_own_config_file(self):
        named = fleet.trust_fix_line(provider(
            "claude", trust="claude-config", account_env="CLAUDE_CONFIG_DIR",
            env={"CLAUDE_CONFIG_DIR": "~/claude-co"}))
        self.assertIn("~/claude-co/.claude.json", named)
        self.assertNotIn("~/.claude.json", named)
        self.assertIn("~/.claude.json", fleet.trust_fix_line(provider("claude", trust="claude-config")))

    def test_a_sleeping_login_is_not_an_owner_action_and_its_child_dies(self):
        import time
        pidfile = self.home / "child.pid"
        script = self.bin / "sleeper"
        script.write_text("#!/bin/sh\nsleep 45 &\necho $! > " + json.dumps(str(pidfile)) + "\nwait\n")
        script.chmod(0o755)
        cfg = {"defaults": dict(fleet.DEFAULTS), "providers": {
            "claude": provider("sleeper", login="sleeper", login_ok="logged in")}}
        started = time.monotonic()
        text = fleet.owner_action_block(cfg, self.repo, login_timeout=8)
        self.assertLess(time.monotonic() - started, 20, text)
        self.assertIn("claude: login not confirmed within 8 s; run fleet doctor claude", text)
        self.assertNotIn("owner action needed", text)
        self.assertNotIn("not logged in", text)
        pid = int(pidfile.read_text().strip())
        stat = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
        self.assertTrue(stat.returncode != 0 or stat.stdout.strip().startswith("Z"), stat.stdout)

    def test_a_login_probe_reports_logged_in_and_logged_out(self):
        self.assertEqual(fleet.login_check({"login": "echo logged-in", "login_ok": "logged-in"}, 8)[0], "logged-in")
        self.assertEqual(fleet.login_check({"login": "echo nope; exit 1", "login_ok": "logged-in"}, 8)[0], "logged-out")

    def test_a_missing_binary_says_missing(self):
        code, text = self.doctor({"claude": provider("no-such-fleet-bin-xyz", trust="claude-config",
                                                     login="no-such-fleet-bin-xyz auth status", login_ok="x")})
        self.assertEqual(code, 1, text)
        self.assertIn("MISSING binary 'no-such-fleet-bin-xyz'", text)
        self.assertNotIn("NOT TRUSTED", text)
        self.assertNotIn("not logged in", text)
        self.assertNotIn("LOGIN CHECK FAILED", text)


class InitOwnerAction(RuntimeCase):
    def setUp(self):
        super().setUp()
        self.home = self.cache / "home"
        self.home.mkdir()
        bindir = self.home / "bin"
        bindir.mkdir()
        codex = bindir / "codex"
        codex.write_text("#!/bin/sh\nexit 1\n")
        codex.chmod(0o755)
        stub = bindir / "unused-test-agent"
        stub.write_text("#!/bin/sh\nexit 0\n")
        stub.chmod(0o755)
        env = patch.dict(os.environ, {"HOME": str(self.home), "PATH": f"{bindir}:/usr/bin:/bin"})
        env.start()
        self.addCleanup(env.stop)
        self.cfg["providers"]["writer"].update(trust="claude-config", login="echo no", login_ok="Logged in")
        self.cfg["providers"]["reviewer"].update(trust="codex-flag", login="codex login status", login_ok="Logged in",
                                                 bin="codex", default_home=str(self.home / "codex"))

    def test_init_prints_one_owner_action_block_and_still_creates_the_run(self):
        with patch.object(fleet, "trust_claude", side_effect=AssertionError("init wrote trust")):
            out = self.call("init", "demo", "--workspace", "workspace:1", "--review", "off", *self.off_reason("off"))
        self.assertEqual(out.count("owner action needed"), 1)
        self.assertIn("- writer: not trusted: checkout ", out)
        self.assertNotIn("worktree root", out)
        self.assertIn(str(self.repo.resolve()), out)
        self.assertIn("open the CLI once in the checkout and accept", out)
        self.assertIn("set auto_trust = true under [defaults]", out)
        self.assertIn("~/.claude.json", out)
        self.assertIn("explicit owner opt-in", out)
        self.assertIn("the default stays false", out)
        self.assertIn("- writer: not logged in.", out)
        self.assertIn("- reviewer: not logged in. fix: codex login", out)
        self.assertIn("Next: fleet plan demo", out)
        self.assertTrue((self.repo / ".fleet/runs/demo/run.json").exists())
        self.assertFalse((self.home / ".claude.json").exists())
        # Trusted and logged in: the next run prints no second block.
        checkout = str(self.repo.resolve())
        tree = str(fleet.worktree_home(self.cfg).resolve())
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            checkout: {"hasTrustDialogAccepted": True}, tree: {"hasTrustDialogAccepted": True}}}))
        codex = self.home / "codex"
        codex.mkdir()
        (codex / "config.toml").write_text(
            "\n".join(f'[projects."{path}"]\ntrust_level = "trusted"' for path in (checkout, tree)) + "\n")
        self.cfg["providers"]["writer"]["login"] = "echo Logged in"
        self.cfg["providers"]["reviewer"]["login"] = "echo Logged in"
        again = self.call("init", "other", "--workspace", "workspace:1", "--review", "off", *self.off_reason("off"))
        self.assertNotIn("owner action needed", again)

    def test_init_can_skip_login_probes(self):
        self.assertEqual(fleet.login_check.__defaults__, (60,))
        log = self.home / "ran"
        codex = self.home / "bin" / "codex"
        codex.write_text(f"#!/bin/sh\necho ran >> {log}\nexit 1\n")
        codex.chmod(0o755)
        out = self.call("init", "demo", "--no-login-check", "--workspace", "workspace:1", "--review", "off",
                        *self.off_reason("off"))
        self.assertIn("not trusted", out)
        self.assertNotIn("not logged in", out)
        self.assertNotIn("missing binary", out)
        self.assertFalse(log.exists())
        self.assertTrue((self.repo / ".fleet/runs/demo/run.json").exists())

    def test_no_login_check_still_names_a_missing_binary(self):
        self.cfg["providers"]["writer"].update(bin="no-such-fleet-bin-xyz", login="no-such-fleet-bin-xyz auth status")
        out = self.call("init", "demo", "--no-login-check", "--workspace", "workspace:1", "--review", "off",
                        *self.off_reason("off"))
        self.assertIn("- writer: missing binary 'no-such-fleet-bin-xyz'", out)
        self.assertNotIn("not logged in", out)
        self.assertNotIn("login not confirmed", out)
        self.assertTrue((self.repo / ".fleet/runs/demo/run.json").exists())


class ShownPrefix(unittest.TestCase):
    """One rule for login fixes and doctor hints: VAR=value for a variable the adapter sets, env -u only for an
    account variable set in this shell, nothing for a default account in a clean shell."""

    def test_default_account(self):
        shipped = {"account_env": "CLAUDE_CONFIG_DIR", "bin": "claude", "login": "claude auth status"}
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
            self.assertEqual(fleet.shown_env_prefix(shipped), "")
            self.assertEqual(fleet.login_fix("claude", shipped), "fix: claude auth login")
        with patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": "/elsewhere"}):
            self.assertEqual(fleet.shown_env_prefix(shipped), "env -u CLAUDE_CONFIG_DIR ")
            self.assertEqual(fleet.login_fix("claude", shipped), "fix: env -u CLAUDE_CONFIG_DIR claude auth login")

    def test_second_account(self):
        second = {"account_env": "CLAUDE_CONFIG_DIR", "env": {"CLAUDE_CONFIG_DIR": "/x/claude-co"}}
        with patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": "/elsewhere"}):
            self.assertEqual(fleet.shown_env_prefix(second), "CLAUDE_CONFIG_DIR=/x/claude-co ")


class InitMissingBinary(RuntimeCase):
    def test_a_missing_binary_gets_no_trust_line(self):
        home = self.cache / "home"
        home.mkdir()
        self.cfg["providers"]["writer"].update(bin="no-such-fleet-bin-xyz", trust="claude-config",
                                                login="echo no", login_ok="Logged in")
        with patch.dict(os.environ, {"HOME": str(home)}):
            text = fleet.owner_action_block(self.cfg, self.repo, skip_login=True)
        self.assertIn("- writer: missing binary 'no-such-fleet-bin-xyz'", text)
        self.assertNotIn("- writer: not trusted", text)
