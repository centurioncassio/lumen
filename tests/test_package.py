import lumen


def test_package_exposes_version() -> None:
    assert lumen.__version__ == "0.1.0"
