"""Check the USB command protocol without a physical board."""
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import device_log as device


class SerialTests(unittest.TestCase):
    def run_command(self, action, replies):
        port = MagicMock()
        port.readline.side_effect = replies
        with patch.object(device, "open_port", return_value=(port, "test")), \
                patch.object(sys, "argv", ["device_log.py", action]):
            device.main()
        return port

    def test_info(self):
        port = self.run_command("info", [b"ready", b"INFO,firmware"])
        port.write.assert_called_once_with(b"INFO\n")

    def test_selftest(self):
        for passed, expected in [(12, 0), (11, 1)]:
            with self.assertRaises(SystemExit) as exc:
                self.run_command("selftest", [f"SELFTEST_END,{passed},12".encode()])
            self.assertEqual(exc.exception.code, expected)


if __name__ == "__main__":
    unittest.main()
