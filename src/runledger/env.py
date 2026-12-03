"""Record the runtime and set the experiment's explicit seeds."""

import os
import platform
import random
import subprocess
import sys

import numpy as np
from threadpoolctl import threadpool_info

from .ledger import sha256


def snapshot():
    freeze = subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze", "--exclude-editable", "--all"], text=True
    ).splitlines()
    packages = sorted(freeze, key=str.casefold)
    pools = [{key: pool.get(key) for key in
              ("internal_api", "version", "num_threads", "architecture")}
             for pool in threadpool_info()]
    return {"python": platform.python_version(), "os": platform.platform(),
            "machine": platform.machine(), "cpu_count": os.cpu_count(),
            "pip_freeze": packages, "pip_freeze_sha256": sha256("\n".join(packages).encode()),
            "threadpools": pools}


def seed_all(ledger, seed):
    random.seed(seed)
    np.random.seed(seed)
    ledger.append("seed_set", {"python": seed, "numpy": seed, "sklearn_random_state": seed,
                               "note_rng": None})
