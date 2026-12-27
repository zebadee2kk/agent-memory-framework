import importlib.util
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "evaluate_retrieval.py"


class EvaluationTests(unittest.TestCase):
    def test_quality_figures_match_the_documentation(self):
        spec = importlib.util.spec_from_file_location("evaluate_retrieval", SCRIPT)
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        for _ in range(3):  # the figures must not depend on random record IDs
            with TemporaryDirectory() as folder:
                figures = script.quality(Path(folder))
            self.assertEqual({kind: (row["right_first"], row["questions"]) for kind, row in figures.items()}, {
                "same words": (8, 8), "other word form": (0, 4),
                "other wording": (0, 4), "no answer stored": (2, 3)})


if __name__ == "__main__":
    unittest.main()
