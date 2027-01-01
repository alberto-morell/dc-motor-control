"""Path lookup and .sce generation. Needs no hardware or Scilab."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from CONTROL_MOTOR.src.scilab_bridge import bridge
from shared.src import paths


def _touch(path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")
    return str(path)


class PathsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)

    def test_scilab_lookup_order(self) -> None:
        old = _touch(self.tmp / "scilab-6.1.1" / "bin" / "WScilex.exe")
        new = _touch(self.tmp / "scilab-2025.1.0" / "bin" / "WScilex.exe")
        mine = _touch(self.tmp / "custom" / "scilab.exe")
        with mock.patch.dict(os.environ, {"ProgramFiles": str(self.tmp)}, clear=True):
            with mock.patch.object(paths.shutil, "which", return_value=None):
                self.assertEqual(paths.find_scilab_exe(), new)
                self.assertNotEqual(paths.find_scilab_exe(), old)
            with mock.patch.object(paths.shutil, "which", return_value="on-path"):
                self.assertEqual(paths.find_scilab_exe(), "on-path")
                self.assertEqual(paths.find_scilab_exe(mine), mine)

    def test_packaged_root_is_the_executable_folder(self) -> None:
        exe = self.tmp / "MOTOR.exe"
        with mock.patch.object(sys, "frozen", True, create=True):
            with mock.patch.object(sys, "executable", str(exe)):
                self.assertEqual(paths.project_root(), exe.resolve().parent)

    def test_existing_sce_gets_the_new_paths(self) -> None:
        sce = self.tmp / "importa_csv.sce"
        sce.write_text('file_csv = "old-folder/salida_scilab.csv";')
        csv = str(self.tmp / "salida_scilab.csv")
        bridge.write_scilab_script(str(sce), csv, str(self.tmp / "model.xcos"))
        script = sce.read_text(encoding="utf-8")
        self.assertNotIn("old-folder", script)
        self.assertIn(csv.replace("\\", "\\\\"), script)
        self.assertIn("data_experimento_scilab.csv", script)
        self.assertIn("data_experimento = DE;", script)


if __name__ == "__main__":
    unittest.main()
