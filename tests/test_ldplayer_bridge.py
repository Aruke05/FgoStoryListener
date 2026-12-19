import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import fgo_story_listener as app


class LDPlayerBridgeTests(unittest.TestCase):
    server = "/data/local/tmp/.fgo-story-bridge"

    def setUp(self):
        with patch.object(app.EmulatorBridge, "_find_adb", return_value=Path("adb")):
            self.bridge = app.EmulatorBridge(app.RuntimeConfig(), Mock())
        self.bridge.bluestacks = False

    def test_only_server_is_backgrounded_and_stdin_is_closed(self):
        with (
            patch.object(self.bridge, "adb_device", side_effect=["", "3154"]) as adb,
            patch.object(app.time, "sleep"),
        ):
            self.bridge._ensure_ldplayer_server(self.server)
        command = adb.call_args_list[0].args[0][1]
        self.assertIn("if ! pidof .fgo-story-bridge", command)
        self.assertIn(f"then nohup {self.server}", command)
        self.assertIn("</dev/null", command)
        self.assertTrue(command.endswith("& fi"))
        adb.assert_called_with(["shell", "pidof", ".fgo-story-bridge"], timeout=5, check=False)

    def test_failed_start_is_not_reported_as_success(self):
        with (
            patch.object(self.bridge, "adb_device", side_effect=["", ""]),
            patch.object(app.time, "sleep"),
            self.assertRaisesRegex(app.BridgeError, "未能启动"),
        ):
            self.bridge._ensure_ldplayer_server(self.server)

    def test_timeout_shows_reconnect_hint_instead_of_command(self):
        with (
            patch.object(self.bridge, "adb_device", side_effect=subprocess.TimeoutExpired("adb", 8)),
            self.assertRaisesRegex(app.BridgeError, "启动超时.*重新连接"),
        ):
            self.bridge._ensure_ldplayer_server(self.server)

    def test_reconnect_reuses_live_listener_without_redeploying(self):
        with (
            patch.object(self.bridge, "connect_adb"),
            patch.object(self.bridge, "adb_device", side_effect=["package:/data/app/fgo/base.apk", "2816", ""]),
            patch.object(self.bridge, "_gadget_available", return_value=True),
            patch.object(self.bridge, "_push_if_needed") as push,
            patch.object(self.bridge, "_ensure_ldplayer_server") as start,
        ):
            self.assertEqual(self.bridge.prepare(), 2816)
        push.assert_not_called()
        start.assert_not_called()

    def test_waits_for_game_library_before_loading_listener(self):
        with (
            patch.object(self.bridge, "adb_device", side_effect=["1", "0"]) as adb,
            patch.object(self.bridge.detached_event, "wait") as wait,
        ):
            self.bridge._wait_ldplayer_unity(2816, "/data/app/fgo/lib/arm64")
        wait.assert_called_once_with(1)
        self.assertIn("/data/app/fgo/lib/arm64/libil2cpp.so /proc/2816/maps", adb.call_args.args[0][1])

    def test_missing_process_does_not_count_as_ready(self):
        with (
            patch.object(self.bridge, "adb_device", return_value="grep: No such file\n2"),
            self.assertRaisesRegex(app.BridgeError, "重新连接"),
        ):
            self.bridge._wait_ldplayer_unity(2816, "/data/app/fgo/lib/arm64")
