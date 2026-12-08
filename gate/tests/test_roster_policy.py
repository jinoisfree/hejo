from gate.roster import project_direct_profiles


def test_policy_scalar_types_and_revocation(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    policy = tmp_path / "owner" / "policy.yaml"
    policy.parent.mkdir()
    employees = ["worker", "y", "Y", "n", "N", "123", "1e3", "1E-3", "008", "true"]
    for item, allowed in [
        ("y", "y"), ("Y", "Y"), ("n", "n"), ("N", "N"),
        ('"y"', "y"), ("'n'", "n"), ("1e3", "1e3"), ("1E-3", "1E-3"),
        ("008", "008"), ('"123"', "123"), ('"true"', "true"),
        ("123", None), ("true", None), ("false", None), ("yes", None),
        ("!!bool y", None), ("!!float 1e3", None), ("null", None),
        ("[y]", None), ("{id: y}", None), ("[", None),
    ]:
        policy.write_text(f"routing:\n  project_direct_profiles: [worker, {item}]\n")
        expected = [] if allowed is None else ["worker", allowed]
        assert project_direct_profiles(employees) == expected, item

    policy.write_text("routing:\n  project_direct_profiles: [worker]\n")
    assert project_direct_profiles(employees) == ["worker"]
