# setup.py
from setuptools import setup, find_packages

setup(
    name="vika-chat",
    version="1.0.0",
    author="Ilmars Viksne",
    author_email="ilmars.viksne@rtu.lv",
    description="A three-panel chat UI with pluggable conversation engines.",
    long_description=open('README.md').read(),
    long_description_content_type="text/markdown",
    url="https://github.com/your-repo/vika-chat", # Replace with your project's URL
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "PyQt6",
        "appdirs",
    ],
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License", # Choose an appropriate license
        "Operating System :: OS Independent",
    ],
    python_requires='>=3.8',
    entry_points={
        "console_scripts": [
            "vika-chat=scripts.run_vika:main",
        ],
    },
)