# Copyright (c) Meta Platforms, Inc. and affiliates.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Elecrow CrowPanel Advance 4.3 V1.3: build/tool wiring, internal-RAM
settings for unpaired BLE startup, Elecrow V1.3 RGB/touch timing, and clean
boot/display defaults."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "components/muse/boards/board_crowpanel_advance_43.c"
OVERLAY = "devices/sdkconfig.muse-crowpanel-advance-43"


def function(source, signature):
    start = source.index(signature)
    pos, depth = source.index("{", start) + 1, 1
    while depth:
        depth += (source[pos] == "{") - (source[pos] == "}")
        pos += 1
    return source[start:pos]


class CrowPanelAdvance43Wiring(unittest.TestCase):
    def test_ci_builds_it(self):
        ci = (ROOT.parent / ".github/workflows/esp32.yml").read_text()
        self.assertIn("board: muse-crowpanel-advance-43\n", ci)
        self.assertIn('"' + ";devices/sdkconfig.muse;" + OVERLAY + '"', ci)

    def test_overlay_memory_and_display_settings(self):
        overlay = (ROOT / OVERLAY).read_text()
        self.assertIn('CONFIG_IDF_TARGET="esp32s3"', overlay)
        self.assertIn("CONFIG_MUSE_BOARD_CROWPANEL_ADVANCE_43=y", overlay)
        self.assertIn("CONFIG_BT_NIMBLE_MEM_ALLOC_MODE_EXTERNAL=y", overlay)
        self.assertIn("CONFIG_ESP_WIFI_STATIC_TX_BUFFER_NUM=8", overlay)
        self.assertIn("CONFIG_LCD_RGB_RESTART_IN_VSYNC=y", overlay)
        self.assertIn("CONFIG_ESP32S3_DATA_CACHE_LINE_64B=y", overlay)

    def test_tools_know_it(self):
        board_sh = (ROOT / "tools/muse/board.sh").read_text()
        self.assertRegex(
            board_sh,
            r"\n\s+crowpanel-43\)\s+profile=crowpanel-advance-43;\s+target=esp32s3 ;;",
        )
        ports = (ROOT / "tools/muse/ports.py").read_text()
        self.assertIn('"crowpanel-43": CH340,', ports)
        self.assertRegex(ports, r'COMMANDS = \([^)]*"crowpanel-43"')
        avatar = (ROOT / "tools/muse/avatar.py").read_text()
        self.assertIn('"Elecrow CrowPanel Advance 4.3 V1.3": "crowpanel-43",', avatar)
        self.assertIn('.name = "Elecrow CrowPanel Advance 4.3 V1.3",', BOARD.read_text())


class CrowPanelAdvance43Driver(unittest.TestCase):
    def test_rgb_pclk_sampling_edge(self):
        source = BOARD.read_text()
        self.assertIn(".pclk_active_neg = 1,", source)
        self.assertNotIn(".pclk_idle_high = 1,", source)

    def test_touch_recovery_matches_elecrow_v13_timing(self):
        recover = function(BOARD.read_text(), "static esp_err_t recover_touch(void)")
        self.assertIn("pdMS_TO_TICKS(120)", recover)
        self.assertNotIn("pdMS_TO_TICKS(20)", recover)
        self.assertNotIn('ESP_RETURN_ON_ERROR(stc8_command(250)', recover)

    def test_backlight_off_until_first_frame(self):
        init_fn = function(BOARD.read_text(), "static esp_err_t init(void)")
        self.assertIn("pdMS_TO_TICKS(50)", init_fn)
        self.assertIn("s_backlight = 245;", init_fn)
        self.assertIn("stc8_command(s_backlight)", init_fn)
        self.assertNotIn("stc8_command(0)", init_fn)

    def test_board_flags_and_safe_display_off(self):
        source = BOARD.read_text()
        self.assertIn(".no_ring = true,", source)
        self.assertIn(".safe_display_off = safe_display_off,", source)
        self.assertIn("static volatile uint8_t s_backlight = 245;", source)


if __name__ == "__main__":
    unittest.main()
