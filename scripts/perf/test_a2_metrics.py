import json
import tempfile
import unittest
from pathlib import Path

from collect_opencl_stats import collect


STATS = """
[System]
sim_cycles = 1000

[System.cp]
kernel_elapsed_cycles = 150
kernel_launch_latency_cycles = 20
kernel_launches = 2

[System.PipelinedSM0.PipelinedCore]
active_cycles = 100
total_instret = 50
ipc = 0.5
"""


class TestA2Metrics(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.case = self.root / "example"

        self.case.mkdir()

        (self.case / "stats.toml").write_text(STATS)

    def write_case(self, data):

        (self.case / "case.json").write_text(
            json.dumps(data)
        )

    def test_kernel_timing_aliases(self):

        self.write_case({"sim_wall_seconds": 1.25})

        stats = collect(self.root)["example"]

        self.assertEqual(
            stats["kernel_elapsed_cycles"], 150
        )

        self.assertEqual(
            stats["kernel_launch_latency_cycles"], 20
        )

        self.assertEqual(
            stats["kernel_launches"], 2
        )

        self.assertEqual(
            stats["sim_cycles"], 1000
        )

    def test_wall_seconds(self):

        self.write_case({"sim_wall_seconds": 1.25})

        stats = collect(self.root)["example"]

        self.assertEqual(stats["sim_wall_seconds"], 1.25)

    def test_backward_compatibility(self):

        self.write_case({})

        stats = collect(self.root)["example"]

        self.assertNotIn("sim_wall_seconds", stats)

        self.assertEqual(stats["active_cycles"], 100)

    def test_invalid_wall_seconds(self):

        invalid_values = [
            0,
            -1,
            True,
            None,
            "1.25",
            float("nan"),
            float("inf"),
        ]

        for value in invalid_values:

            with self.subTest(value=value):

                self.write_case(
                    {"sim_wall_seconds": value}
                )

                with self.assertRaises(SystemExit):
                    collect(self.root)


if __name__ == "__main__":
    unittest.main()