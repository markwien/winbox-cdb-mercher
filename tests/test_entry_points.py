import runpy

import pytest


def test_main_launches_qt_application(monkeypatch):
    from winbox_cdb_merger import main as entrypoint

    class FakeApplication:
        instances = []

        def __init__(self, argv):
            self.argv = argv
            self.exec_called = False
            self.instances.append(self)

        def exec(self):
            self.exec_called = True
            return 42

    class FakeMainWindow:
        instances = []

        def __init__(self):
            self.shown = False
            self.instances.append(self)

        def show(self):
            self.shown = True

    monkeypatch.setattr(entrypoint, "QApplication", FakeApplication)
    monkeypatch.setattr(entrypoint, "MainWindow", FakeMainWindow)

    assert entrypoint.main() == 42
    assert len(FakeApplication.instances) == 1
    assert FakeApplication.instances[0].exec_called is True
    assert len(FakeMainWindow.instances) == 1
    assert FakeMainWindow.instances[0].shown is True


def test_package_module_calls_main(monkeypatch):
    from winbox_cdb_merger import main as entrypoint

    def fake_main():
        return 7

    monkeypatch.setattr(entrypoint, "main", fake_main)

    with pytest.raises(SystemExit) as exc_info:
        runpy.run_module("winbox_cdb_merger", run_name="__main__")

    assert exc_info.value.code == 7
