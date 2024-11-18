from setuptools import setup, find_packages

setup(
    name="release-impact-analyzer",
    version="1.0.0",
    description="Analyze blast radius of a release before deployment",
    packages=find_packages(exclude=["tests"]),
    python_requires=">=3.10",
    install_requires=[
        "click>=8.0",
        "pyyaml>=6.0",
        "requests>=2.28",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "mypy>=1.0",
            "ruff>=0.1",
        ],
    },
    entry_points={
        "console_scripts": [
            "release-impact=impact_analyzer.cli:main",
        ],
    },
)
