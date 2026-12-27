"""Only the two matching RTD branches may render development documentation."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from docs._ext.dev_docs import is_dev_build, remove_dev_downloads


class DevBuildTest(unittest.TestCase):
    def test_only_generated_copies_are_removed_after_a_successful_html_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "html"
            env = SimpleNamespace(dlfiles={"source": ({"page"}, "hash/demo.ipynb")},
                                  nbsphinx_notebooks={"page": "tutorials/demo.ipynb"})
            app = SimpleNamespace(env=env, outdir=root, builder=SimpleNamespace(name="singlehtml"))
            files = [root / "_downloads/hash/demo.ipynb", root / "tutorials/demo.ipynb"]
            other = root / "_downloads/hash/other.txt"
            for path in [*files, other]:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            remove_dev_downloads(app, None)
            app.builder.name = "html"
            remove_dev_downloads(app, RuntimeError())
            self.assertTrue(all(path.exists() for path in files))
            remove_dev_downloads(app, None)
            self.assertFalse(any(path.exists() for path in files))
            self.assertTrue(other.exists())
            env.nbsphinx_notebooks["page"] = "../outside.ipynb"
            with self.assertRaisesRegex(ValueError, "outside"):
                remove_dev_downloads(app, None)

    def test_release_local_and_external_builds(self):
        self.assertFalse(is_dev_build({}))
        for slug, identifier in (("latest", "docs-release"), ("stable", "v0.8.0"),
                                 ("v0.8.0", "v0.8.0"), ("123", "123")):
            self.assertFalse(is_dev_build({"READTHEDOCS_VERSION": slug,
                                           "READTHEDOCS_GIT_IDENTIFIER": identifier}))

    def test_require_matching_version_branch_language_and_origin(self):
        env = {
            "READTHEDOCS_VERSION": "dev", "READTHEDOCS_VERSION_TYPE": "branch",
            "READTHEDOCS_GIT_IDENTIFIER": "dev", "READTHEDOCS_GIT_COMMIT_HASH": "a" * 40,
            "READTHEDOCS_LANGUAGE": "zh-cn", "READTHEDOCS_PROJECT": "scikit-uplift-zh-cn",
            "READTHEDOCS_CANONICAL_URL": "https://www.uplift-modeling.com/zh-cn/dev/",
        }
        self.assertTrue(is_dev_build(env))
        for key in env:
            with self.subTest(key=key), self.assertRaises(ValueError):
                is_dev_build({**env, key: ""})
        for key, value in (("VERSION", "latest"), ("LANGUAGE", "en"), ("PROJECT", "scikit-uplift"),
                           ("CANONICAL_URL", "https://www.uplift-modeling.com/zh-cn/latest/")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                is_dev_build({**env, "READTHEDOCS_" + key: value})
