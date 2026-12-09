import csv
import sys
import tempfile
import threading
import unittest
from pathlib import Path


SRC_PATH = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_PATH))

from gui.beryllium import Beryllium


class FakeOptionSelection:
    def __init__(self):
        self.paths = {
            "firm": "firmware-v1.bin",
            "pers": "personality-v1.cfg",
        }

    def get_path(self, file_type):
        return self.paths[file_type]


class FakeListener:
    def __init__(self, buffers):
        self.buffers = iter(buffers)
        self.last_buffer = ""

    def get_buffer(self):
        self.last_buffer = next(self.buffers, self.last_buffer)
        return self.last_buffer


class FakeDevice:
    serial_port_name = "COM1"

    def __init__(self, buffers):
        self.listener = FakeListener(buffers)


class TrackerLogTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.app = Beryllium.__new__(Beryllium)
        self.app.tracker_csv_path = str(
            Path(self.temp_dir.name) / "tracker.csv"
        )
        self.app.tracker_csv_lock = threading.Lock()
        self.app.tracker_pushed_files = {"firm", "pers"}
        self.app.tracker_capture_enabled = False
        self.app.option_selection = FakeOptionSelection()
        self.app.devices = []

    def _read_rows(self):
        with open(self.app.tracker_csv_path, newline="", encoding="utf-8") as file:
            return list(csv.reader(file))

    def _screen(self, iccid, server_connection, gprs, gps, server_ip="192.0.2.1"):
        return (
            "Production Test Screen\n"
            "IMEI: 123456789012345\n"
            f"ICCID: {iccid}\n"
            f"SRVR: {server_ip} {server_connection}\n"
            f"GPRS: {gprs}\n"
            f"GPS Fix: {gps}\n"
        )

    def test_same_imei_is_not_added_again_for_nonqualifying_changes(self):
        self.app._record_tracker_state(
            self._screen("123456789012345678", "Not Connected", "Trying", "FALSE")
        )
        original_rows = self._read_rows()

        self.app._record_tracker_state(
            self._screen(
                "123456789012345678",
                "Not Connected",
                "Disabled",
                "FALSE",
                server_ip="192.0.2.2",
            )
        )

        self.assertEqual(self._read_rows(), original_rows)
        self.assertEqual(len(original_rows), 2)

    def test_success_transition_updates_the_existing_imei_row(self):
        self.app._record_tracker_state(
            self._screen("123456789012345678", "Not Connected", "Trying", "FALSE")
        )
        self.app._record_tracker_state(
            self._screen("123456789012345678", "Connected", "Connected", "TRUE")
        )

        rows = self._read_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][6:9], ["Connected", "Connected", "TRUE"])

    def test_sim_change_updates_the_existing_imei_row(self):
        self.app._record_tracker_state(
            self._screen("123456789012345678", "Not Connected", "Trying", "FALSE")
        )
        self.app._record_tracker_state(
            self._screen("123456789012345679", "Not Connected", "Trying", "FALSE")
        )

        rows = self._read_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][2], "123456789012345679")

    def test_file_change_updates_the_existing_imei_row(self):
        self.app._record_tracker_state(
            self._screen("123456789012345678", "Not Connected", "Trying", "FALSE")
        )
        self.app.option_selection.paths["firm"] = "firmware-v2.bin"
        self.app._record_tracker_state(
            self._screen("123456789012345678", "Not Connected", "Trying", "FALSE")
        )

        rows = self._read_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][3], "firmware-v2.bin")

    def test_post_run_capture_waits_for_listener_screen_before_writing(self):
        screen = self._screen(
            "123456789012345678",
            "Connected",
            "Connected",
            "TRUE",
        )
        self.app.devices = [FakeDevice(["", screen])]

        self.app._record_tracker_states_after_run(timeout=1)

        rows = self._read_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][1], "123456789012345")

    def test_tracker_loop_updates_existing_row_after_connection_succeeds(self):
        disconnected_screen = self._screen(
            "123456789012345678",
            "Not Connected",
            "Trying",
            "FALSE",
        )
        connected_screen = self._screen(
            "123456789012345678",
            "Connected",
            "Connected",
            "TRUE",
        )
        self.app._record_tracker_state(disconnected_screen)
        self.app.devices = [FakeDevice([connected_screen])]
        self.app.tracker_capture_enabled = True
        displayed_buffers = {"COM1": disconnected_screen}

        self.app._record_tracker_updates(displayed_buffers)

        rows = self._read_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][6:9], ["Connected", "Connected", "TRUE"])


if __name__ == "__main__":
    unittest.main()
