import pathlib
from setuptools import setup, find_namespace_packages

try:
    import re2 as re # pyright: ignore[reportMissingImports]
except ImportError:
    import re

base_package = "gehomesdk"

# The directory containing this file
HERE = pathlib.Path(__file__).parent

# The text of the README file
README = (HERE / "README.md").read_text()

# Pull the version from __init__.py so we don't need to maintain it in multiple places
init_txt = (HERE / base_package / "__init__.py").read_text("utf-8")
try:
    version = re.findall(r"^__version__ = ['\"]([^'\"]+)['\"]\r?$", init_txt, re.M)[0]
except IndexError:
    raise RuntimeError('Unable to determine version.')

# This call to setup() does all the work
setup(
    name="gehomesdk",
    version=version,
    description="Python SDK for GE Home Appliances",
    long_description=README,
    long_description_content_type="text/markdown",
    url="https://github.com/simbaja/gehome",
    author="Jack Simbach",
    author_email="jack.simbach@gmail.com",
    license="MIT",
    classifiers=[
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.14",
    ],
    entry_points={
        'console_scripts': [
            'gehome-appliance-data = gehomesdk.entry_points:appliance_data',
        ],
    },    
    packages=find_namespace_packages(include=[base_package, f"{base_package}*"]),
    package_data={base_package: ["py.typed"]},
    include_package_data=True,
    install_requires=["aiohttp>=3.12.15", "bidict", "websockets>=15.0.0", "humanize", "beautifulsoup4>=4.13.1"]
)
