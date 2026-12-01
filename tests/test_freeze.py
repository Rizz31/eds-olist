"""Regresi freeze - Fase 1-7 tidak boleh berubah.

Menjalankan `scripts/check_freeze.py` dan menuntut keluaran LULUS.
Ini adalah bagian wajib dari rangkaian uji Fase 10.
"""

import os
import subprocess
import sys


def test_check_freeze_lulus(root):
    env = dict(os.environ)
    env.update({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
    result = subprocess.run(
        [sys.executable, "scripts/check_freeze.py"],
        cwd=root,
        capture_output=True,
        text=True,
        env=env,
        timeout=300,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("LULUS")
    assert "file beku identik" in result.stdout
