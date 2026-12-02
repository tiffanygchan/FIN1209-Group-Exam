from importlib.util import find_spec


def test_installed_project_is_importable():
    assert find_spec("quantsight") is not None
