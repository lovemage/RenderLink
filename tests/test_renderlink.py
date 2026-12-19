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

if __name__ == "__main__":
    unittest.main()
