from penscript import Interpreter


def test_security_audit_finds_common_issues_and_does_not_execute_file(tmp_path):
    source = tmp_path / "sample.py"
    source.write_text(
        'API_KEY = "super-secret-value"\n'
        'eval(user_input)\n'
        'requests.get(url, verify=False)\n',
        encoding="utf-8",
    )
    output = []
    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=output.append)
    interpreter.run(f'inspect file "{source}" for security issues')
    report = interpreter.variables["security_report"]
    assert report["count"] == 3
    assert {item["id"] for item in report["findings"]} == {"PSSEC001", "PSSEC002", "PSSEC006"}
    assert any("3 finding" in line for line in output)


def test_security_audit_reports_missing_file(tmp_path):
    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=lambda _: None)
    interpreter.run(f'inspect file "{tmp_path / "missing.py"}" for security issues')
    assert "No file exists" in interpreter.variables["security_report"]["error"]
