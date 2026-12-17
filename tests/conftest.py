"""Keep pytest temporary paths short in deeply nested Windows sandboxes."""
import os
from pathlib import Path
import tempfile

import pytest


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    if os.name != "nt" or config.option.basetemp or len(str(Path(tempfile.gettempdir()).resolve())) < 110:
        return
    root = config.rootpath / ".pytest_cache"
    root.mkdir(exist_ok=True)
    temp = tempfile.TemporaryDirectory(dir=root)
    config.add_cleanup(temp.cleanup)
    config.option.basetemp = str(Path(temp.name) / "run")
