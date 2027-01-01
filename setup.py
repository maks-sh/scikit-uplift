import os
import sys
from shutil import rmtree

from setuptools import Command, find_packages, setup

# Package meta-data.
NAME = "scikit-uplift"
DESCRIPTION = "Uplift modeling and treatment effect estimation with scikit-learn"
MAINTAINER = 'Maksim Shevchenko'
URL = "https://github.com/maks-sh/scikit-uplift"

here = os.path.abspath(os.path.dirname(__file__))

with open(os.path.join(here, 'README.md'), encoding="utf-8") as f:
    LONG_DESCRIPTION = f.read()

# What packages are required for this module to be executed?
try:
    with open(os.path.join(here, "requirements.txt"), encoding="utf-8") as f:
        REQUIRED = f.read().split("\n")
except FileNotFoundError:
    REQUIRED = []

# What packages are optional?
EXTRAS = {"test": ["pytest", "pytest-cov"]}


def get_test_requirements():
    pass


class UploadCommand(Command):
    """Support setup.py upload."""

    description = "Build and publish the package."
    user_options = []

    @staticmethod
    def status(s):
        """Print things in bold."""
        print(s)

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        try:
            self.status("Removing previous builds...")
            rmtree(os.path.join(here, "dist"))
        except OSError:
            pass

        self.status("Building Source and Wheel (universal) distribution...")
        os.system("{0} setup.py sdist bdist_wheel --universal".format(sys.executable))

        sys.exit()


setup(
    name=NAME,
    use_scm_version=True,
    description=DESCRIPTION,
    long_description=LONG_DESCRIPTION,
    long_description_content_type="text/markdown",
    maintainer=MAINTAINER,
    url=URL,
    project_urls={
        "Documentation": "https://www.uplift-modeling.com/en/latest/",
        "中文文档": "https://www.uplift-modeling.com/zh-cn/latest/",
        "Tutorials": "https://www.uplift-modeling.com/en/latest/tutorials.html",
        "Changelog": "https://www.uplift-modeling.com/en/latest/changelog.html",
        "Issues": f"{URL}/issues",
    },
    packages=find_packages(exclude=["tests", "docs", "images"]),
    include_package_data=True,
    python_requires=">=3.11",
    install_requires=REQUIRED,
    extras_require=EXTRAS,
    classifiers=[
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
    ],
    cmdclass={"upload": UploadCommand},
)
