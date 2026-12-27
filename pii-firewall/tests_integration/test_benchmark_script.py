from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "benchmark_backends.py"


@pytest.fixture(scope="module")
def benchmark():
    spec = importlib.util.spec_from_file_location("benchmark_backends", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_json_output(benchmark, capsys):
    assert benchmark.main(["regex", "--runs", "2", "--json"]) == 0
    (row,) = json.loads(capsys.readouterr().out)
    assert row["backend"] == "regex"
    assert row["entities"]["EMAIL"] == 1
    assert row["median_ms"] <= row["max_ms"]


def test_unavailable_backend_does_not_stop_the_others(benchmark, capsys, monkeypatch):
    real = benchmark.create_firewall

    def fake(profile, *, detector_backend, **kwargs):
        if detector_backend == "gliner":
            raise ImportError("gliner is not installed")
        return real(profile, detector_backend=detector_backend, **kwargs)

    monkeypatch.setattr(benchmark, "create_firewall", fake)
    assert benchmark.main(["gliner", "regex", "--runs", "1"]) == 0
    output = capsys.readouterr().out
    assert "| gliner | - | - | - | ImportError: gliner is not installed |" in output
    assert "| regex |" in output
