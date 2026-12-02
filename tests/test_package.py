import lumen


def test_package_exposes_version() -> None:
    assert lumen.__version__ == "0.1.0"


def test_ci_must_fail_on_purpose() -> None:
    assert lumen.__version__ == "9.9.9"
