"""Tiers that follow the local CLI (tiers.<tier>.follow = "cli"): the model comes from the CLI's own config file,
then its cached catalog, then the tier's own model. An owner's tier model is a pin and turns the shipped follow off.
Also the session_name fragment, which names a worker's session for the CLI's own session views."""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLEET = ROOT / "skill" / "bin" / "fleet"
for _var in ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID"):
    os.environ.pop(_var, None)
_loader = importlib.machinery.SourceFileLoader("fleet_cli_models", str(FLEET))
_spec = importlib.util.spec_from_loader(_loader.name, _loader)
fleet = importlib.util.module_from_spec(_spec)
_loader.exec_module(fleet)


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def adapter(self, **over) -> dict:
        """A Codex-shaped adapter whose account directory is this test's folder."""
        tiers = {"heavy": {"model": "pinned", "effort": "high", "follow": "cli"},
                 "light": {"model": "small", "effort": "medium"}}
        return dict({"account_env": "ACCOUNT_HOME", "env": {"ACCOUNT_HOME": str(self.home)},
                     "model_config": "config.toml", "model_catalog": "catalog.json", "tiers": tiers}, **over)

    def catalog(self, *models):
        (self.home / "catalog.json").write_text(json.dumps({"models": list(models)}))

    def follow(self, p: dict) -> dict:
        return fleet.follow_cli_models({"providers": {"x": p}})["providers"]["x"]["tiers"]


class Follow(Case):
    def test_a_following_tier_runs_the_model_in_the_clis_config(self):
        (self.home / "config.toml").write_text('model = "from-config"\n[tui]\nmodel = "other"\n')
        self.catalog({"slug": "from-catalog", "priority": 1})
        tiers = self.follow(self.adapter())
        self.assertEqual(tiers["heavy"]["model"], "from-config")
        self.assertEqual(tiers["heavy"]["effort"], "high")       # the tier's weight is still its own
        self.assertEqual(tiers["light"]["model"], "small")       # a tier that does not follow keeps its model

    def test_a_json_config_is_read_by_its_name(self):
        (self.home / "settings.json").write_text(json.dumps({"model": "fable", "effortLevel": "high"}))
        self.assertEqual(self.follow(self.adapter(model_config="settings.json"))["heavy"]["model"], "fable")

    def test_without_a_configured_model_the_catalogs_first_listed_model_runs(self):
        (self.home / "config.toml").write_text('approval_policy = "never"\n')
        self.catalog({"slug": "old", "priority": 5}, {"slug": "hidden", "priority": 1, "visibility": "hide"},
                     {"slug": "retiring", "priority": 2, "upgrade": {"model": "newest"}},
                     {"slug": "newest", "priority": 3}, {"slug": "unranked"})
        self.assertEqual(self.follow(self.adapter())["heavy"]["model"], "newest")

    def test_the_tiers_own_model_runs_when_the_clis_files_name_none(self):
        for setup in (lambda: None,
                      lambda: (self.home / "config.toml").write_text("not [toml"),
                      lambda: (self.home / "catalog.json").write_text("{not json"),
                      lambda: (self.home / "catalog.json").write_text(json.dumps({"models": "none"})),
                      lambda: (self.home / "config.toml").write_text('model = "--dangerous"\n'),
                      lambda: (self.home / "config.toml").write_text('model = "two words"\n'),
                      lambda: (self.home / "config.toml").write_text("model = 7\n")):
            with self.subTest(setup=setup):
                for name in ("config.toml", "catalog.json"):
                    (self.home / name).unlink(missing_ok=True)
                setup()
                self.assertEqual(self.follow(self.adapter())["heavy"]["model"], "pinned")

    def test_a_config_that_names_an_unusable_model_is_not_passed_over_for_the_catalogs(self):
        """The owner's CLI is set to something: running the catalog's first model instead would be a guess."""
        (self.home / "config.toml").write_text('model = "two words"\n')
        self.catalog({"slug": "from-catalog", "priority": 1})
        self.assertEqual(self.follow(self.adapter())["heavy"]["model"], "pinned")

    def test_an_adapter_that_is_off_or_a_placeholder_is_not_read(self):
        (self.home / "config.toml").write_text('model = "from-config"\n')
        for off in ({"enabled": False}, {"placeholder": True}):
            with self.subTest(off=off):
                self.assertEqual(self.follow(self.adapter(**off))["heavy"]["model"], "pinned")

    def test_a_followed_model_drops_the_family_that_described_the_pin(self):
        (self.home / "config.toml").write_text('model = "gpt-new"\n')
        p = self.adapter(family="mixed", family_prefixes={"gpt-": "openai"})
        p["tiers"]["heavy"]["family"] = "google"
        tiers = self.follow(p)
        self.assertNotIn("family", tiers["heavy"])
        self.assertEqual(fleet.model_family(p, "heavy", "gpt-new"), "openai")
        (self.home / "config.toml").write_text('model = "pinned"\n')   # the CLI names the pin itself: nothing changed
        p["tiers"]["heavy"] = {"model": "pinned", "family": "google", "follow": "cli"}
        self.assertEqual(self.follow(p)["heavy"]["family"], "google")

    def test_doctor_names_the_tiers_that_follow_and_the_file_they_read(self):
        (self.home / "config.toml").write_text('model = "from-config"\n')
        p = self.adapter()
        p["tiers"]["review"] = {"model": "pinned", "effort": "high", "follow": "cli"}
        self.assertEqual(fleet.followed_note(p), "")              # before following, the tiers run their own model
        self.follow(p)
        note = "tiers heavy, review follow the CLI's model (from-config, from its config.toml)"
        self.assertEqual(fleet.followed_note(p), note)
        self.assertEqual(fleet.model_problems(p), ([], "models unverified; " + note))
        del p["tiers"]["review"]
        self.assertIn("tier heavy follows the CLI's model", fleet.followed_note(p))
        listed = dict(p, models="printf 'from-config - A\\nsmall - B\\n'")
        self.assertEqual(fleet.model_problems(listed)[1].split("; ", 1), ["models verified", fleet.followed_note(p)])


class Config(Case):
    def load(self, text: str) -> dict:
        path = self.home / "fleet.toml"
        path.write_text(text)
        with contextlib.redirect_stderr(io.StringIO()) as err:
            cfg = fleet.load_config(path)
        self.assertEqual(err.getvalue(), "")                      # follow and session_name are known keys
        return cfg

    def test_the_shipped_claude_and_codex_tiers_follow_and_the_small_ones_do_not(self):
        p = self.load("")["providers"]
        follows = {name: sorted(t for t, v in p[name]["tiers"].items() if v.get("follow") == "cli")
                   for name in ("claude", "claude-co", "codex", "agy", "cursor", "opencode")}
        self.assertEqual(follows, {"claude": ["heavy", "review"], "claude-co": ["heavy", "review"],
                                   "codex": ["heavy", "review", "standard"], "agy": [], "cursor": [], "opencode": []})
        self.assertEqual((p["claude"]["model_config"], p["claude"]["default_home"]), ("settings.json", "~/.claude"))
        self.assertEqual((p["codex"]["model_config"], p["codex"]["model_catalog"]), ("config.toml", "models_cache.json"))

    def test_an_owners_tier_model_is_a_pin_that_turns_the_shipped_follow_off(self):
        p = self.load('[providers.codex.tiers.heavy]\nmodel = "gpt-mine"\n'
                      '[providers.codex.tiers.standard]\neffort = "low"\n'
                      '[providers.codex.tiers.review]\nmodel = "gpt-mine"\nfollow = "cli"\n'
                      '[providers.claude.tiers.heavy]\nmodel = "sonnet"\n')["providers"]
        self.assertEqual(p["codex"]["tiers"]["heavy"], {"model": "gpt-mine", "effort": "high", "follow": ""})
        self.assertEqual(p["codex"]["tiers"]["standard"]["follow"], "cli")   # an effort alone pins nothing
        self.assertEqual(p["codex"]["tiers"]["review"]["follow"], "cli")     # the owner asked to keep following
        self.assertEqual(p["claude-co"]["tiers"]["heavy"]["follow"], "")     # a pin reaches an adapter that extends
        account = self.home / "account"
        account.mkdir()
        (account / "config.toml").write_text('model = "from-config"\n')
        p["codex"]["env"] = {"CODEX_HOME": str(account)}
        tiers = fleet.follow_cli_models({"providers": {"codex": p["codex"]}})["providers"]["codex"]["tiers"]
        self.assertEqual({t: v["model"] for t, v in tiers.items()},
                         {"heavy": "gpt-mine", "standard": "from-config", "light": "gpt-6-luna", "review": "from-config"})

    def test_a_second_account_follows_its_own_directory_not_its_parents(self):
        """An adapter that extends another shares its parent's tier tables until one of them changes."""
        p = self.load('[providers.claude-co]\nenabled = true\n')["providers"]
        for name, model in (("claude", "fable"), ("claude-co", "sonnet")):
            account = self.home / name
            account.mkdir()
            (account / "settings.json").write_text(json.dumps({"model": model}))
            p[name]["env"] = {"CLAUDE_CONFIG_DIR": str(account)}
        fleet.follow_cli_models({"providers": p})
        self.assertEqual([p[name]["tiers"]["heavy"]["model"] for name in ("claude", "claude-co")], ["fable", "sonnet"])
        (self.home / "claude-co" / "settings.json").write_text("{}")   # the second account names none: its own pin
        p = self.load('[providers.claude-co]\nenabled = true\n')["providers"]
        for name in ("claude", "claude-co"):
            p[name]["env"] = {"CLAUDE_CONFIG_DIR": str(self.home / name)}
        fleet.follow_cli_models({"providers": p})
        self.assertEqual([p[name]["tiers"]["heavy"]["model"] for name in ("claude", "claude-co")], ["fable", "opus"])

    def test_config_refuses_an_unknown_follow_and_a_name_fragment_without_its_slot(self):
        for text, message in (('[providers.codex.tiers.heavy]\nfollow = "latest"\n', r'follow must be "cli"'),
                              ('[providers.claude]\ntiers.heavy = "opus"\n', r"claude\.tiers must be tables"),
                              ('[providers.claude]\nsession_name = "--name"\n', r"\{name\} slot"),
                              ("[providers.claude]\nsession_name = 3\n", r"\{name\} slot")):
            with self.subTest(text=text):
                path = self.home / "bad.toml"
                path.write_text(text)
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaisesRegex(fleet.FleetError, message):
                    fleet.load_config(path)

    def test_every_command_follows_the_clis_of_this_machine(self):
        """Through the real entry point, with HOME pointing at a folder of CLI files."""
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "models_cache.json").write_text(json.dumps({"models": [{"slug": "gpt-newest"}]}))
        (self.home / ".claude").mkdir()
        (self.home / ".claude" / "settings.json").write_text(json.dumps({"model": "fable"}))
        config = self.home / "fleet.toml"
        config.write_text('[providers.codex.tiers.review]\nmodel = "gpt-mine"\n')
        env = {k: v for k, v in os.environ.items() if k not in ("CODEX_HOME", "CLAUDE_CONFIG_DIR")}
        env.update(HOME=str(self.home), FLEET_CONFIG=str(config), XDG_CACHE_HOME=str(self.home / "cache"))
        res = subprocess.run([sys.executable, str(FLEET), "providers"], capture_output=True, text=True, env=env,
                             cwd=self.home, timeout=60)
        self.assertEqual((res.returncode, res.stderr), (0, ""))
        p = json.loads(res.stdout)["providers"]
        models = lambda name: {t: v["model"] for t, v in p[name]["tiers"].items()}
        self.assertEqual(models("codex"), {"heavy": "gpt-newest", "standard": "gpt-newest", "light": "gpt-6-luna",
                                           "review": "gpt-mine"})
        self.assertEqual(models("claude"), {"heavy": "fable", "standard": "sonnet", "light": "sonnet", "review": "fable"})
        self.assertEqual(models("claude-co")["heavy"], "opus")    # off, and its own account directory names no model


class SessionName(Case):
    def test_the_fragment_names_the_run_and_the_worker_and_is_quoted(self):
        p = {"session_name": "--name {name}", "launch": "{bin} --model {model} {prompt}",
             "headless": "{bin} -p --model {model} {prompt}", "headless_worker": "{bin} exec -m {model} {prompt}"}
        self.assertEqual(fleet.session_name_args(p, "worker", "demo", "01"), "--name 'fleet demo/01'")
        self.assertEqual(fleet.session_name_args(p, "review", "it's", "01-review"),
                         "--name 'fleet it'\"'\"'s/01-review'")
        self.assertEqual(fleet.session_name_args(p, fleet.HEADLESS, "demo", "01"), "--name 'fleet demo/01'")
        self.assertEqual(fleet.session_name_args(p, fleet.HEADLESS_WORKER, "demo", "01"), "")   # a subcommand line
        for off in ({}, {"session_name": ""}):
            self.assertEqual(fleet.session_name_args(dict(p, **off) if off else {"launch": p["launch"]},
                                                     "worker", "demo", "01"), "")

    def test_claude_ships_named_and_the_others_ship_without(self):
        with contextlib.redirect_stderr(io.StringIO()):
            p = fleet.load_config(self.home / "none.toml")["providers"]
        self.assertEqual({name: a.get("session_name", "") for name, a in p.items() if a.get("session_name")},
                         {"claude": "--name {name}", "claude-co": "--name {name}"})
        line = fleet.build_launch(p["claude"], "opus", "high", "go",
                                  trust=fleet.session_name_args(p["claude"], "worker", "demo", "01"))
        self.assertTrue(line.startswith("env -u CLAUDE_CONFIG_DIR claude --name 'fleet demo/01' --model opus "), line)


if __name__ == "__main__":
    unittest.main()
