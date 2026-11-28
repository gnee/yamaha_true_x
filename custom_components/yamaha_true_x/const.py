"""Constants for the Yamaha True X sound bar integration."""

from datetime import timedelta

DOMAIN = "yamaha_true_x"
MANUFACTURER = "Yamaha"
SCAN_INTERVAL = timedelta(seconds=10)
COMMAND_SETTLE_SECONDS = 2

# Values accepted by setSoundProgram, mapped to what getSoundSetting reports.
SOUND_PROGRAMS = {
    "STEREO": "Stereo",
    "STANDARD": "Standard",
    "MOVIE": "Movie",
    "GAME": "Game",
    "ALLMODE": "AllMode",
}
SOUND_PATHS = ["TV", "HDMI", "Bluetooth", "WiFi"]

SPEAKER_VOLUME_MIN = -10
SPEAKER_VOLUME_MAX = 10
