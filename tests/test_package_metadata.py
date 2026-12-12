import configparser
import pathlib
import unittest

SETUP_CFG = pathlib.Path(__file__).resolve().parents[1] / "setup.cfg"
PREFIX = "Programming Language :: Python :: "


def classified_versions(classifiers):
    """Yield (major, minor) for each "Programming Language :: Python :: X.Y"
    classifier, i.e. the specific Python versions the package says it supports.
    """
    for line in classifiers.splitlines():
        line = line.strip()
        if not line.startswith(PREFIX):
            continue
        # Skip the generic "3" and "3 :: Only" classifiers; keep only "X.Y".
        major, dot, minor = line.removeprefix(PREFIX).partition(".")
        if dot and major.isdigit() and minor.isdigit():
            yield int(major), int(minor)


class TestPythonRequires(unittest.TestCase):
    def test_python_requires_matches_classifiers(self):
        """python_requires must match the oldest classified Python version, so
        pip refuses to install on versions the classifiers no longer list."""
        config = configparser.ConfigParser()
        config.read(SETUP_CFG)

        # Tuples compare numerically, so (3, 10) sorts after (3, 9).
        major, minor = min(classified_versions(config["metadata"]["classifiers"]))

        self.assertEqual(config["options"]["python_requires"], f">={major}.{minor}")
