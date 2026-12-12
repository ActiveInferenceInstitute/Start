from __future__ import annotations

import socket

import pytest

from src.system.reporting import (
    format_system_report,
    generate_system_report,
    get_basic_system_info,
    get_cpu_info,
    get_disk_usage,
    get_network_info,
    get_python_environment_info,
    get_resource_usage,
)


def test_system_information_is_structured() -> None:
    basic = get_basic_system_info()
    python_info = get_python_environment_info()
    assert basic["os_name"]
    assert python_info["python_executable"]


def test_disk_usage_reports_existing_path(tmp_path) -> None:
    usage = get_disk_usage([str(tmp_path), str(tmp_path / "missing")])
    assert str(tmp_path) in usage
    assert str(tmp_path / "missing") not in usage


def test_network_probe_is_bounded_and_labeled() -> None:
    info = get_network_info()
    assert set(info) >= {"ip_addresses", "internet_connected", "dns_resolution", "errors"}


def test_network_probe_validates_inputs() -> None:
    with pytest.raises(ValueError, match="timeout"):
        get_network_info(timeout=0)
    with pytest.raises(ValueError, match="dns_host"):
        get_network_info(dns_host=" ")


def test_network_probe_reports_labeled_failures(monkeypatch) -> None:
    def fail_addrinfo(*_args, **_kwargs):
        raise OSError("local lookup failed")

    def fail_connection(*_args, **_kwargs):
        raise OSError("connect failed")

    def fail_dns(*_args, **_kwargs):
        raise OSError("dns failed")

    monkeypatch.setattr(socket, "getaddrinfo", fail_addrinfo)
    monkeypatch.setattr(socket, "create_connection", fail_connection)
    monkeypatch.setattr(socket, "gethostbyname", fail_dns)

    info = get_network_info(timeout=0.01, dns_host="example.invalid")

    assert info["internet_connected"] is False
    assert info["dns_resolution"] is False
    assert any(error.startswith("local_address:") for error in info["errors"])
    assert any(error.startswith("internet:") for error in info["errors"])
    assert any(error.startswith("dns:") for error in info["errors"])


def test_system_report_preserves_network_diagnostics() -> None:
    report = generate_system_report()
    assert isinstance(report.network_errors, list)


def test_formatted_report_and_resource_fallbacks(monkeypatch) -> None:
    report = generate_system_report()
    report.network_errors = ["dns: unavailable"]
    rendered = format_system_report(report, detailed=True)
    assert "Network diagnostics:" in rendered
    assert "dns: unavailable" in rendered

    import builtins

    real_import = builtins.__import__

    def import_without_psutil(name, *args, **kwargs):
        if name == "psutil":
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_psutil)
    usage = get_resource_usage()
    assert usage.cpu_percent == 0.0


@pytest.mark.parametrize("error_type", [OSError, RuntimeError, SystemError])
def test_cpu_frequency_failure_keeps_other_cpu_details(monkeypatch, error_type) -> None:
    import psutil

    calls = []

    def fail_frequency():
        calls.append(None)
        raise error_type("frequency unavailable")

    monkeypatch.setattr(psutil, "cpu_freq", fail_frequency)
    info = get_cpu_info()
    assert len(calls) == 1
    assert info["logical_cores"]
    assert info["cpu_freq"] is None
    assert info["cpu_freq_error"] == f"{error_type.__name__}: frequency unavailable"
    assert "cpu_percent" in info


def test_release_report_handles_an_unborn_branch_without_a_remote(tmp_path, monkeypatch):
    import subprocess

    from src.system import reporting

    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "absent"))
    subprocess.run(["git", "init", "-q", "-b", "release"], cwd=tmp_path, check=True, timeout=5)
    (tmp_path / "release-notes.md").write_text("Draft\n", encoding="utf-8")
    monkeypatch.setattr(reporting.paths, "repo_root", lambda: tmp_path)
    info = reporting.get_git_info()
    assert info["branch"] == "release"
    assert info["uncommitted_changes"] is True
    assert "remote_url" not in info
    assert "last_commit_hash" not in info and "last_commit_message" not in info


def test_offline_release_report_includes_memory_and_environment_without_psutil(monkeypatch):
    import subprocess
    import sys

    from src.system import reporting

    monkeypatch.setitem(sys.modules, "psutil", None)
    monkeypatch.setattr(reporting.platform, "system", lambda: "Darwin")
    monkeypatch.setenv("CONDA_DEFAULT_ENV", "release-tools")
    values = {"hw.memsize": 8 * 1024**3, "hw.pagesize": 16384, "vm.page_free_count": 131072}

    def read_sysctl(argv, *, capture_output, text, timeout):
        assert argv[:2] == ["sysctl", "-n"]
        assert capture_output and text and timeout > 0
        return subprocess.CompletedProcess(argv, 0, stdout=f"{values[argv[2]]}\n")

    monkeypatch.setattr(reporting.subprocess, "run", read_sysctl)
    assert reporting.get_memory_info() == {
        "total_gb": 8.0,
        "available_gb": 2.0,
        "used_gb": 6.0,
        "percent_used": 75.0,
    }
    assert get_python_environment_info()["virtual_env"] == "release-tools"
    values["hw.memsize"] = 0
    assert reporting.get_memory_info()["percent_used"] == 0.0


def test_unavailable_load_samples_do_not_break_release_report(monkeypatch):
    import sys

    from src.system import reporting

    def unavailable():
        raise OSError("load statistics unavailable")

    monkeypatch.setitem(sys.modules, "psutil", None)
    monkeypatch.setattr(reporting.os, "getloadavg", unavailable, raising=False)
    cpu = get_cpu_info()
    assert cpu["logical_cores"] == reporting.os.cpu_count()
    assert cpu["load_average"] == []
    assert get_resource_usage().load_average == []
