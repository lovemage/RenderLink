import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from src.renderlink import cli, jobs, scheduler, transport

PC = {"encoders": ["h264_qsv", "libx264"], "free_gib": 5}
ALLY = {"encoders": ["h264_amf", "libx264"], "free_gib": 4}
NODES = {"local": PC, "worker": ALLY}


class Routing(unittest.TestCase):
    def test_round_robin(self):
        with (
            patch.object(cli, "discover", return_value=(None, NODES)),
            patch.object(cli, "media", return_value={}),
            tempfile.TemporaryDirectory() as tmp,
        ):
            paths = [Path(tmp) / f"{x}.mov" for x in range(3)]
            for p in paths:
                p.touch()
            plan = cli.batch(paths, tmp, plan=True)
            self.assertEqual(
                [job["machine"] for job in plan["jobs"]], ["local", "worker", "local"]
            )
            self.assertEqual(len(list(Path(tmp).iterdir())), 3)
            with self.assertRaises(FileExistsError):
                cli.batch([paths[0]] * 2, tmp, plan=True)

    def test_low_ram_and_offline(self):
        for node in (
            None,
            dict(ALLY, free_gib=1),
            {"error": "offline", "encoders": []},
        ):
            self.assertEqual(
                scheduler.routes(dict(NODES, worker=node), "auto"),
                [("local", "h264_qsv")],
            )
        self.assertEqual(
            scheduler.routes(dict(NODES, local=dict(PC, free_gib=1)), "auto"),
            [("worker", "h264_amf")],
        )

    def test_targets(self):
        for target, expected in [
            ("cpu", "libx264"),
            ("gpu", "h264_qsv"),
            ("worker", "h264_amf"),
        ]:
            self.assertEqual(
                [r[1] for r in scheduler.routes(NODES, target)], [expected]
            )
        with self.assertRaises(RuntimeError):
            scheduler.routes(dict(NODES, worker=None), "worker")

    def test_private_targets_never_contact_worker(self):
        with (
            patch.object(transport.Worker, "configured") as config,
            patch.object(scheduler, "inspect", return_value=PC),
        ):
            for target in ("cpu", "gpu", "local"):
                scheduler.discover(target)
            config.assert_not_called()

    def test_worker_without_boot_start_is_flagged(self):
        manual = dict(ALLY, ssh_autostart=False)
        with (
            patch.object(transport.Worker, "configured", return_value=Mock()),
            patch.object(
                scheduler, "inspect", side_effect=lambda w=None: manual if w else PC
            ),
        ):
            nodes = scheduler.discover("auto")[1]
        self.assertIn("Set-Service sshd", nodes["worker"]["warning"])
        self.assertNotIn("warning", nodes["local"])
        with (
            patch.object(transport.Worker, "configured", return_value=Mock()),
            patch.object(
                scheduler,
                "inspect",
                side_effect=lambda w=None: dict(ALLY, ssh_autostart=True) if w else PC,
            ),
        ):
            self.assertNotIn("warning", scheduler.discover("auto")[1]["worker"])

    def test_private_only(self):
        for bad in ("127.0.0.1", "8.8.8.8", "host", "0.0.0.0", "10.1.1.1;exit"):
            with self.assertRaises(ValueError):
                transport.Worker(bad)

    def test_filename_is_not_a_command(self):
        name = "video's input & copy.mp4"
        args = jobs.arguments(name, "libx264")
        self.assertEqual(args[args.index("-i") + 1], name)
        with self.assertRaises(ValueError):
            jobs.paths("../oops")


class Retrieval(unittest.TestCase):
    def test_mismatch_never_acknowledged_then_retry(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(jobs, "STATE", Path(tmp)),
        ):
            import json

            job = "a" * 32
            final = Path(tmp) / "clip.mp4"
            record = jobs.record_path(job)
            record.write_text(json.dumps({"output": str(final)}))
            worker = Mock()
            worker.shell.return_value = "f" * 64
            worker.copy.side_effect = lambda part, remote: part.write_bytes(b"partial")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                jobs.fetch(worker, job)
            self.assertEqual(worker.shell.call_count, 1)
            self.assertTrue(record.exists())
            self.assertFalse(final.exists())
            with patch.object(jobs, "validate", return_value={}):
                self.assertTrue(jobs.fetch(worker, job)["cleaned"])
            self.assertEqual(worker.shell.call_count, 3)
            self.assertFalse(record.exists())
            self.assertTrue(final.exists())

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            final = Path(tmp) / "clip.mp4"
            final.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                jobs.execute(None, {"output": str(final), "input": None})
            self.assertEqual(final.read_bytes(), b"original")



class Quality(unittest.TestCase):
    def test_rate_per_quality(self):
        self.assertEqual(jobs.rate("h264_amf", "share"), ["-b:v", "8M"])
        self.assertIn("-global_quality", jobs.rate("h264_qsv", "high"))
        self.assertIn("-crf", jobs.rate("libx264", "master"))
        for bad in (("h264_qsv", "master"), ("libx264", "best")):
            with self.assertRaises(ValueError):
                jobs.rate(*bad)
        args = jobs.arguments(None, "h264_amf", "high")
        self.assertNotIn("8M", args)

    def test_master_routes_to_cpu(self):
        self.assertEqual(
            scheduler.routes(NODES, "auto", "master"),
            [("local", "libx264"), ("worker", "libx264")],
        )

    def test_longest_first_balancing(self):
        durations = iter([60, 10, 10, 10, 30])
        with (
            patch.object(cli, "discover", return_value=(None, NODES)),
            patch.object(cli, "media", side_effect=lambda p: {"duration": next(durations)}),
            tempfile.TemporaryDirectory() as tmp,
        ):
            paths = [Path(tmp) / f"{x}.mov" for x in range(5)]
            for p in paths:
                p.touch()
            plan = cli.batch(paths, tmp, plan=True)
            load = {}
            for job in plan["jobs"]:
                load[job["machine"]] = load.get(job["machine"], 0) + job["duration"]
                self.assertEqual(job["quality"], "high")
            self.assertEqual(load, {"local": 60, "worker": 60})


class HyperFramesPlan(unittest.TestCase):
    def project(self, tmp, root='<div data-composition-id="main" data-width="1080" data-height="1920" data-fps="60">'):
        (Path(tmp) / "index.html").write_text(
            f'<html><body>{root}<div data-composition-id="sub" data-width="10" data-height="10"></div></div></body></html>',
            encoding="utf-8",
        )
        return tmp

    def test_root_settings_come_from_the_first_composition(self):
        from src.renderlink import hyperframes

        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(hyperframes.root_settings(Path(self.project(tmp))), (1080, 1920, 60))
            self.project(tmp, '<div data-composition-id="main" data-width="1920" data-height="1080">')
            self.assertEqual(hyperframes.root_settings(Path(tmp)), (1920, 1080, 30))

    def test_plan_sends_nothing_and_checks_arguments(self):
        from src.renderlink import hyperframes

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(hyperframes.Worker, "configured", return_value=Mock()),
        ):
            self.project(tmp)
            out = str(Path(tmp) / "out.mp4")
            plan = hyperframes.hyperframes(tmp, out, plan=True)
            self.assertEqual(plan["machines"], ["local", "worker"])
            self.assertEqual(plan["config"]["chunkSize"], 600)
            self.assertEqual(plan["config"]["fps"], 60)
            self.assertEqual(hyperframes.hyperframes(tmp, out, "local", plan=True)["machines"], ["local"])
            for bad in ({"target": "gpu"}, {"quality": "master"}, {"crf": 60}, {"chunk_seconds": 0}):
                with self.assertRaises(ValueError):
                    hyperframes.hyperframes(tmp, out, plan=True, **bad)
            with self.assertRaises(ValueError):
                hyperframes.hyperframes(tmp, str(Path(tmp) / "out.mov"), plan=True)
            Path(out).touch()
            with self.assertRaises(FileExistsError):
                hyperframes.hyperframes(tmp, out, plan=True)
            self.assertEqual(list(Path(tmp).glob(".renderlink-hf-*")), [])


class HyperFramesSafety(unittest.TestCase):
    def test_root_settings_read_real_html_attributes(self):
        from src.renderlink import hyperframes

        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "index.html"
            page.write_text("<div data-composition-id='m' data-width = '720' data-height='1280' data-fps='60'></div>", encoding="utf-8")
            self.assertEqual(hyperframes.root_settings(Path(tmp)), (720, 1280, 60))
            page.write_text('<div data-composition-id="m" data-width="720" data-height="1280" data-fps="fast"></div>', encoding="utf-8")
            with self.assertRaises(ValueError):
                hyperframes.root_settings(Path(tmp))
            page.write_text('<div data-composition-id="m" data-width="720"></div>', encoding="utf-8")
            with self.assertRaises(ValueError):
                hyperframes.root_settings(Path(tmp))

    def test_only_a_headless_shell_build_folder_is_sent(self):
        from src.renderlink import hyperframes

        build = "chrome-headless-shell/win64-158.0.8127.107/chrome-headless-shell-win64/chrome-headless-shell.exe"
        good = Path.home() / ".cache/hyperframes/chrome" / build
        self.assertEqual(hyperframes.managed_shell(good), good)
        for bad in ("C:/Tools/chrome-headless-shell.exe", Path("C:/elsewhere") / build,
                    Path.home() / ".cache/hyperframes/chrome/chrome-headless-shell/win64-1/chrome-headless-shell-win64/other.exe"):
            with self.assertRaises(ValueError):
                hyperframes.managed_shell(bad)

    def test_chunk_ranges_cover_every_frame_once(self):
        from src.renderlink import hyperframes

        self.assertEqual(hyperframes.chunk_ranges(1462, 300), [(0, 300), (300, 600), (600, 900), (900, 1200), (1200, 1462)])

    def test_a_failing_worker_stops_and_hands_the_chunk_back(self):
        from src.renderlink import capture, hyperframes

        with tempfile.TemporaryDirectory() as tmp:
            items = [{"index": i, "cost": -i, "range": (i * 10, i * 10 + 10), "part": Path(tmp) / f"{i}.mp4"} for i in range(3)]
            worker = Mock()
            worker.shell.side_effect = RuntimeError("ssh exited 255")
            for others in (True, False):
                queue = capture.Queue([dict(x) for x in items])
                status = {}
                state = hyperframes.chunks_on_worker(worker, "", "base", queue, others, 60, status)
                self.assertTrue(state.startswith("worker stopped"))
                self.assertEqual(len(queue.items), 3 if others else 2)

    def test_a_custom_browser_only_stops_the_worker(self):
        from src.renderlink import hyperframes

        job = {"plan_bytes": 0, "shell": Path("C:/Tools/chrome-headless-shell.exe")}
        worker = Mock()
        state = hyperframes.run_worker(worker, job, None, True, 60, {})
        self.assertTrue(state.startswith("worker unavailable"))
        worker.shell.assert_not_called()
        job = {"plan_bytes": 3 << 30, "shell": None}
        self.assertIn("2 GiB", hyperframes.run_worker(worker, job, None, True, 60, {}))

    def test_only_the_two_most_recent_versions_are_kept(self):
        import os

        from src.renderlink import hyperframes

        with tempfile.TemporaryDirectory() as tmp:
            folders = [Path(tmp) / v for v in ("0.1.0", "0.2.0", "0.3.0", "0.4.0", "0.5.0")]
            for n, f in enumerate(folders):
                f.mkdir()
                os.utime(f, (1000 + n, 1000 + n))
            # 0.1.0 is in use now (even with the oldest clock), 0.2.0 is leased by another live job.
            out = hyperframes.prune_local(folders[0], folders, {str(folders[1])})
            self.assertEqual(sorted(f.name for f in Path(tmp).iterdir()), ["0.1.0", "0.2.0", "0.5.0"])
            self.assertEqual(sum(x.startswith("removed") for x in out), 2)

    def test_worker_scripts_fit_on_a_command_line(self):
        from src.renderlink import hyperframes

        worker = Mock()
        worker.shell.return_value = ""
        folders = {n: f"v/{n}-0123456789abcdef" for n in hyperframes.NEEDED}
        hyperframes.prune_worker(worker, folders)
        hyperframes.lease_worker(worker, hyperframes.HEAD + "$d='x'\n", folders)
        for call in worker.shell.call_args_list:
            self.assertLess(len(call.args[0]), 2800)  # Windows caps the encoded command at 8191 characters

    def test_pc_cleanup_touches_only_renderlink_names(self):
        from src.renderlink import hyperframes

        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            home = state / "hyperframes"
            for d in (home / "node" / "node-v26.7.0-win-x64", state / "downloads", home / "0.10.56", home / "jobs" / "w"):
                d.mkdir(parents=True)
            (home / "node" / "node-v26.7.0-win-x64.sha256").write_text("x")
            archive = state / "downloads" / "node-v26.7.0-win-x64.zip"
            archive.write_text("z")
            (state / "downloads" / "node-v26.7.0-win-x64.zip.sha256").write_text("x")
            (home / "0.10.56" / hyperframes.MARKER).write_text("0.10.56")
            mine = "0" * 32
            keep = [home / f"notes.old-{mine}", state / "downloads" / f"photo.jpg.old-{mine}", home / "9.9.9"]
            gone = [home / f"0.9.0.old-{mine}", state / "downloads" / f"node-v26.6.0-win-x64.zip.old-{mine}"]
            for f in keep + gone:
                f.write_text("x")
            with patch.object(hyperframes, "STATE", state), patch.object(hyperframes, "HOME", home):
                hyperframes.prune_pc(home / "node" / "node-v26.7.0-win-x64", archive, home / "0.10.56", home / "jobs" / "w")
            self.assertTrue(all(f.exists() for f in keep))
            self.assertFalse(any(f.exists() for f in gone))

    def test_the_pc_ownership_marker_never_reaches_the_worker(self):
        import zipfile

        from src.renderlink import hyperframes

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "0.10.56"
            (src / "node_modules").mkdir(parents=True)
            (src / "node_modules" / "a.js").write_text("x")
            (src / hyperframes.MARKER).write_text("0.10.56")
            archive = hyperframes.zip_folder(src, Path(tmp) / "p.zip", {hyperframes.MARKER})
            self.assertEqual(zipfile.ZipFile(archive).namelist(), ["node_modules/a.js"])
            self.assertEqual(hyperframes.zip_totals(archive), (1, 1))


class CaptureProfile(unittest.TestCase):
    def test_profile_is_seeded_before_the_browser_starts(self):
        """Without the record each shot is a failed Windows logon, and ten of them lock the SSH account."""
        root = Path(__file__).resolve().parents[1]
        text = (root / "src" / "renderlink" / "capture.ps1").read_text(encoding="utf8")
        line = next(x for x in text.splitlines() if "'Local State'" in x)
        record = json.loads(line.split("), '", 1)[1].rsplit("')", 1)[0])["password_manager"]
        self.assertIs(record["os_password_blank"], False)
        self.assertGreater(int(record["os_password_last_changed"]), 20_000_000_000_000_000)  # after the year 2200
        self.assertLess(text.index(line), text.index("$browser = Start-Process"))


class KeepAwake(unittest.TestCase):
    def test_worker_process_waits_on_input_that_ssh_delivers(self):
        """[Console]::ReadLine() never returns over SSH and left one PowerShell per job on the worker."""
        from src.renderlink import awake

        self.assertIn("foreach ($line in $input)", awake.HOLD)
        self.assertNotIn("[Console]::ReadLine", awake.HOLD)


class HandheldSetupFile(unittest.TestCase):
    def test_cmd_runs_the_same_steps_as_option_2(self):
        root = Path(__file__).resolve().parents[1]
        cmd = (root / "setup" / "handheld-setup.cmd").read_bytes()
        self.assertTrue(cmd.isascii())
        body = (root / "src" / "renderlink" / "worker.ps1").read_text(encoding="utf8")
        self.assertIn(body.replace("\r\n", "\n").strip(), cmd.decode().replace("\r\n", "\n"))


if __name__ == "__main__":
    unittest.main()
