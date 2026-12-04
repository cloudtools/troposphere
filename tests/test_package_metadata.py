import email
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

from packaging.specifiers import SpecifierSet


class TestPythonCompatibilityMetadata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.build_dir.cleanup)
        result = subprocess.run(
            [sys.executable, "setup.py", "egg_info", "--egg-base", cls.build_dir.name],
            cwd=pathlib.Path(__file__).resolve().parents[1],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        metadata = next(pathlib.Path(cls.build_dir.name).glob("*.egg-info/PKG-INFO"))
        cls.metadata = email.message_from_bytes(metadata.read_bytes())
        cls.python_requirement = SpecifierSet(cls.metadata["Requires-Python"])
        cls.supported = [
            match.group(1)
            for classifier in cls.metadata.get_all("Classifier")
            if (
                match := re.fullmatch(
                    r"Programming Language :: Python :: ([0-9]+[.][0-9]+)", classifier
                )
            )
        ]

    def test_retired_python_versions_are_excluded(self):
        floor = min(tuple(map(int, version.split("."))) for version in self.supported)
        for minor in range(floor[1]):
            self.assertNotIn(f"{floor[0]}.{minor}", self.python_requirement)

    def test_advertised_python_versions_remain_installable(self):
        for version in self.supported:
            self.assertIn(version, self.python_requirement)
