"""Quitting the application must leave the motor at CMD:0. Needs no hardware."""

import unittest
from unittest import mock

from CONTROL_MOTOR.src.app.controller.runtime import Controller
from IDENTIFICAR_MOTOR.src.app.controller import IdentifyController


class ShutdownTest(unittest.TestCase):
    def test_both_controllers_send_zero_and_close(self) -> None:
        for ctrl in (Controller({}), IdentifyController(mock.Mock(spec=[]))):
            ser = ctrl.ser = mock.Mock()
            ctrl.shutdown()
            ctrl.shutdown()  # a second call does nothing
            ser.write_line.assert_called_once_with("CMD:0")
            ser.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
