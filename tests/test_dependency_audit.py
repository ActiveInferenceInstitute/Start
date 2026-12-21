"""Verify the audit input against the real lock without contacting an advisory service."""

import re
import subprocess
import tomllib

from scripts.gate import ARMS, _expand


def test_audit_covers_the_external_lock_and_requires_hashes(
    tmp_path, project_root, python_environment
):
    commands = [_expand(command, str(tmp_path)) for command in ARMS["audit"].commands]
    check, export, audit = commands
    assert check[:3] == ["uv", "sync", "--check"]
    assert {"--locked", "--all-extras", "--dev"} <= set(check) & set(export)
    subprocess.run([*export, "--offline"], cwd=project_root, env=python_environment, check=True)
    (requirements,) = tmp_path.iterdir()
    text = requirements.read_text(encoding="utf-8")
    packages = tomllib.loads((project_root / "uv.lock").read_text(encoding="utf-8"))["package"]
    expected = {(p["name"], p["version"]) for p in packages if "registry" in p["source"]}
    assert expected and set(re.findall(r"^([\w.-]+)==(\S+)", text, re.MULTILINE)) == expected
    assert not re.search(r"^(-e |start[ =@])", text, re.MULTILINE)
    assert {"--strict", "--require-hashes", "--disable-pip", str(requirements)} <= set(audit)
    assert not {"--ignore-vuln", "--dry-run"} & set(audit)
    # Test collection failure without running a live audit.
    requirements.write_text("numpy==2.4.6\n")
    result = subprocess.run([*audit, "--dry-run"], text=True, capture_output=True, timeout=30)
    assert result.returncode != 0
    assert "does not contain a hash" in result.stderr
