#!/usr/bin/env python3

import os
import sys
import json
import argparse
import time

import usb1


def get_xdg_config_home():
    """Returns the path of the folder where to store the configs (generally
    ``$HOME/.config``).

    :rtype: str
    """
    if "XDG_CONFIG_HOME" in os.environ and os.environ["XDG_CONFIG_HOME"]:
        return os.environ["XDG_CONFIG_HOME"]
    return os.path.join(os.path.expanduser("~"), ".config")


class SuoraFX(object):
    VENDOR_ID = 0x1E7D
    PRODUCT_ID = 0x3246
    INTERFACE = 0x03
    ENDPOINT_OUT = 0x06

    EFFECTS = {
        "full-lit": [0x01, 0x00],
        "breathing": [0x02, 0x00],
        "color-shift": [0x08, 0x00],
        "wave-right": [0x03, 0x01],
        "wave-left": [0x03, 0x02],
        "wave-up": [0x03, 0x03],
        "wave-down": [0x03, 0x04],
        "fade-out": [0x04, 0x00],
        "fade-in": [0x07, 0x00],
        "ripple": [0x06, 0x00],
        "rain": [0x0A, 0x00],
        "snake": [0x05, 0x00],
        "spiral": [0x0B, 0x00],
        "game-over": [0x09, 0x00],
        "scanner": [0x0C, 0x00],
        "radar": [0x0D, 0x00],
        "direct": [0x10, 0x00],
    }

    COLORS = {
        "red": 0x01,
        "green": 0x02,
        "yellow": 0x03,
        "blue": 0x04,
        "aqua": 0x05,
        "purple": 0x06,
        "white": 0x07,
    }

    DEFAULT_CONFIG = {
        "effect": "wave-right",
        "speed": 3,
        "brightness": 50,
        "color": "aqua",
        "row_colors": [[0, 0, 0] for _ in range(6)],
        "key_colors": {},
    }

    CONFIG_FILE_NAME = "suorafxctl.json"

    def __init__(self):
        self._context = usb1.USBContext()
        self._handle = None
        self._config = dict(self.DEFAULT_CONFIG)

    def acquire(self):
        """Get the access to the device."""

        if not self._handle:
            self._handle = self._context.openByVendorIDAndProductID(
                self.VENDOR_ID,
                self.PRODUCT_ID,
                skip_on_error=True,
            )

        if not self._handle:
            raise Exception("Device not found")

        try:
            self._handle.detachKernelDriver(self.INTERFACE)
        except (usb1.USBErrorNotSupported, usb1.USBErrorNotFound):
            pass
        self._handle.claimInterface(self.INTERFACE)

    def release(self):
        """Release the access to the device."""
        self._handle.releaseInterface(self.INTERFACE)
        try:
            self._handle.attachKernelDriver(self.INTERFACE)
        except (usb1.USBErrorNotSupported, usb1.USBErrorNotFound):
            pass

    def read_config(self):
        """Read configuration from config file."""
        config_path = os.path.join(
            get_xdg_config_home(),
            self.CONFIG_FILE_NAME,
        )

        if not os.path.isfile(config_path):
            return

        with open(config_path, "r") as file_:
            self._config.update(json.load(file_))

    def write_config(self):
        """Save config to a file."""
        if not os.path.isdir(get_xdg_config_home()):
            os.makedirs(get_xdg_config_home())

        config_path = os.path.join(
            get_xdg_config_home(),
            self.CONFIG_FILE_NAME,
        )

        with open(config_path, "w") as file_:
            json.dump(self._config, file_)

    @property
    def effect(self):
        return self._config["effect"]

    @effect.setter
    def effect(self, value):
        if value not in self.EFFECTS:
            raise ValueError("Unsupported effect '%s'" % value)
        self._config["effect"] = value

    @property
    def speed(self):
        return self._config["speed"]

    @speed.setter
    def speed(self, value):
        if not 0 <= value <= 10:
            raise ValueError("Speed must be an integer between 0 and 10")
        self._config["speed"] = int(value)

    @property
    def brightness(self):
        return self._config["brightness"]

    @brightness.setter
    def brightness(self, value):
        if not 0 <= value <= 50:
            raise ValueError("Brightness must be an integer between 0 and 50")
        self._config["brightness"] = int(value)

    @property
    def color(self):
        return self._config["color"]

    @color.setter
    def color(self, value):
        if value not in self.COLORS:
            raise ValueError("Unsupported color '%s'" % value)
        self._config["color"] = value

    def commit(self):
        "Send the settings to the keyboard."
        self._device_write(
            [
                0x08,
                0x02,
                self.EFFECTS[self.effect][0],
                self.speed,
                self.brightness,
                self.COLORS[self.color],
                self.EFFECTS[self.effect][1],
            ]
        )

    def _calculate_checksum(self, data):
        """Calculate the checksum for a packet."""
        return (0xFF - sum(data)) & 0xFF

    def _device_write(self, data):
        self._handle.controlWrite(
            0x21,
            0x09,
            0x0300,
            0x03,
            bytes(data + [self._calculate_checksum(data)]),
        )

    def _send_interrupt_packet(self, data):
        """Send a 64-byte packet over the interrupt endpoint."""
        packet = list(data)
        if len(packet) < 64:
            packet += [0] * (64 - len(packet))
        else:
            packet = packet[:64]
        self._handle.interruptWrite(self.ENDPOINT_OUT, bytes(packet), timeout=1000)

    def update_row(self, row_idx, r, g, b):
        """Update the internal color state for a row."""
        if 0 <= row_idx < 6:
            self._config["row_colors"][row_idx] = [r, g, b]

    def update_key(self, key_idx, r, g, b):
        """Update the internal color state for a specific key index."""
        if 0 <= key_idx < 128:
            self._config["key_colors"][str(key_idx)] = [r, g, b]

    def clear_keys(self):
        """Clear all per-key overrides."""
        self._config["key_colors"] = {}

    def _send_lighting_data(self):
        """Send the full color and keymap data sequence."""

        # 1. Color Header (Report 0x12)
        self._device_write([0x12, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00])

        # 2. Build and send 8 color packets
        # The Suora FX uses a column-first (vertical) memory layout.
        # Each column is exactly 6 keys high.
        
        buffer = [[0, 0, 0, 0] for _ in range(128)]
        row_colors = self._config["row_colors"]
        key_colors = self._config["key_colors"]
        
        # 1. Apply row colors based on horizontal-to-vertical mapping
        for col in range(21):
            for row in range(6):
                idx = col * 6 + row
                if idx < 128:
                    # ISO Keyboard Offset: 
                    # Key at Index 11 is physically in Row 4 (between Shift and Z)
                    # but logically maps to vertical slot 5 (usually Row 0).
                    if idx == 11:
                        target_row = 4
                    else:
                        # Physical Row 0 (Top) is index 5 in the vertical column
                        # Physical Row 5 (Bottom) is index 0 in the vertical column
                        target_row = 5 - row
                    
                    r, g, b = row_colors[target_row]
                    buffer[idx] = [0x00, r, g, b]

        # 2. Apply per-key overrides
        for idx_str, rgb in key_colors.items():
            idx = int(idx_str)
            if idx < 128:
                buffer[idx] = [0x00, rgb[0], rgb[1], rgb[2]]
        
        # Flatten and send
        full_color_data = []
        for key in buffer:
            full_color_data.extend(key)
            
        for i in range(8):
            chunk = full_color_data[i*64 : (i+1)*64]
            self._send_interrupt_packet(chunk)

        # 3. Key Assignment Block 1 (Report 0x11, Sequence 1)
        self._device_write([0x11, 0x00, 0x01, 0x03, 0x00, 0x00, 0x00])
        
        # Data packet
        key_map = [
            0x00, 0x01, 0x01, 0xe5, 0x01, 0x26, 0x81, 0x26, 0x01, 0x27, 0x81, 0x27, 0x81, 0xe5, 0x01, 0x50, 
            0x81, 0x50, 0x01, 0xe5, 0x01, 0x16, 0x81, 0x16, 0x81, 0xe5, 0x01, 0x08, 0x81, 0x08, 0x01, 0x06, 
            0x81, 0x06, 0x01, 0x17, 0x81, 0x17, 0x01, 0x12, 0x81, 0x12, 0x01, 0x15, 0x81, 0x15, 0x01, 0x2c, 
            0x81, 0x2c, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
        ]
        self._send_interrupt_packet(key_map)
        # Empty packets (matching capture)
        for _ in range(2):
            self._send_interrupt_packet([0] * 64)

        # 4. Key Assignment Block 2 (Report 0x11, Sequence 2)
        self._device_write([0x11, 0x00, 0x02, 0x03, 0x00, 0x00, 0x00])
        # Data packet 2 (from frame 5669)
        key_map_2 = [
            0x00, 0x01, 0x01, 0xe2, 0x01, 0xe0, 0x01, 0x0b, 0x81, 0x0b, 0x81, 0xe2, 0x81, 0xe0, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
        ]
        self._send_interrupt_packet(key_map_2)
        for _ in range(2):
            self._send_interrupt_packet([0] * 64)

    def apply_custom_lighting(self):
        """Finalize and apply custom lighting settings."""
        # Send the color dump
        self._send_lighting_data()
        # Final Apply (Effect 0x33)
        self._device_write([0x08, 0x02, 0x33, 0x05, 0x32, 0x08, 0x01])

    def initialize_custom_mode(self):
        """Send the 'Unlock' command for custom mode."""
        self._device_write([0x08, 0x01, 0x01, 0x05, 0x00, 0x08, 0x01])
        time.sleep(0.05)


def build_cli():
    cli = argparse.ArgumentParser(
        epilog="The first call to this command will reset all unspecified "
        "settings to their default value"
    )

    cli.add_argument(
        "-e",
        "--effect",
        help="Illumination effect (%s)" % ", ".join(SuoraFX.EFFECTS.keys()),
        choices=SuoraFX.EFFECTS.keys(),
        metavar="EFFECT",
    )

    cli.add_argument(
        "-s",
        "--speed",
        help="Illumination effect speed, from 0 (fast) to 10 (slow)",
        metavar="0-10",
        type=int,
        choices=range(0, 11),
    )

    cli.add_argument(
        "-b",
        "--brightness",
        help="keyboard brightness, from 0 (light off) to 50",
        metavar="0-50",
        type=int,
        choices=range(0, 51),
    )

    cli.add_argument(
        "-c",
        "--color",
        help="Illumination color (%s)" % ", ".join(SuoraFX.COLORS.keys()),
        choices=SuoraFX.COLORS.keys(),
        metavar="COLOR",
    )

    cli.add_argument(
        "-r",
        "--reset",
        help="reset all settings to their default",
        dest="reset",
        action="store_true",
    )

    cli.add_argument(
        "--row",
        help="Experimental: Set a specific row (0-5) to a color. Format: ROW R G B (e.g. 0 255 0 0 for row 0 red)",
        nargs=4,
        metavar=("ROW", "R", "G", "B"),
        type=int,
    )

    cli.add_argument(
        "--key",
        help="Experimental: Set a specific key index (0-127) to a color. Format: INDEX R G B",
        nargs=4,
        metavar=("INDEX", "R", "G", "B"),
        type=int,
    )

    cli.add_argument(
        "--clear-keys",
        help="Experimental: Clear all per-key color overrides",
        action="store_true",
    )

    cli.add_argument(
        "--all-black",
        help="Experimental: Turn off all lights by setting rows to black",
        action="store_true",
    )

    return cli


def main(args=sys.argv[1:]):
    cli = build_cli()
    settings = cli.parse_args(args)

    suorafx = SuoraFX()

    suorafx.read_config()
    suorafx.acquire()

    if settings.reset:
        suorafx.effect = SuoraFX.DEFAULT_CONFIG["effect"]
        suorafx.speed = SuoraFX.DEFAULT_CONFIG["speed"]
        suorafx.brightness = SuoraFX.DEFAULT_CONFIG["brightness"]
        suorafx.color = SuoraFX.DEFAULT_CONFIG["color"]
    else:
        if settings.effect is not None:
            suorafx.effect = settings.effect
        if settings.speed is not None:
            suorafx.speed = settings.speed
        if settings.brightness is not None:
            suorafx.brightness = settings.brightness
        if settings.color is not None:
            suorafx.color = settings.color

    if settings.all_black:
        for i in range(6):
            suorafx.update_row(i, 0, 0, 0)
    
    if settings.row:
        row_id, r, g, b = settings.row
        suorafx.update_row(row_id, r, g, b)

    if settings.clear_keys:
        suorafx.clear_keys()

    if settings.key:
        key_idx, r, g, b = settings.key
        suorafx.update_key(key_idx, r, g, b)

    if settings.all_black or settings.row or settings.key or settings.clear_keys:
        # Commit effect first
        suorafx.commit()
        # Initialize
        suorafx.initialize_custom_mode()
        # Apply full color state
        suorafx.apply_custom_lighting()

    suorafx.write_config()
    suorafx.release()


if __name__ == "__main__":
    main()
