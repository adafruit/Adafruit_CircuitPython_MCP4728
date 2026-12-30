# SPDX-FileCopyrightText: 2026 Trina0224
# SPDX-License-Identifier: MIT

"""Check the channel API and the bytes sent to the DAC without hardware."""

import unittest
from unittest.mock import patch

from adafruit_mcp4728 import MCP4728, Vref


class ChannelTest(unittest.TestCase):
    def setUp(self):
        # A through D cover all combinations of VREF and GAIN.
        registers = bytes.fromhex("00 0123 000000 00 1456 000000 00 8789 000000 00 9abc 000000")

        def readinto(buf):
            buf[:] = registers

        with patch("adafruit_mcp4728.i2c_device.I2CDevice") as device:
            bus = device.return_value.__enter__.return_value
            bus.readinto.side_effect = readinto
            self.write = bus.write
            self.dac = MCP4728(None)

    def test_readback(self):
        dac = self.dac
        for channel, ref, gain in (
            (dac.channel_a, Vref.VDD, 1),
            (dac.channel_b, Vref.VDD, 2),
            (dac.channel_c, Vref.INTERNAL, 1),
            (dac.channel_d, Vref.INTERNAL, 2),
        ):
            with self.subTest(channel=channel.channel_index):
                self.assertIs(type(channel.vref), int)
                self.assertEqual(channel.vref, ref)
                self.assertIs(type(channel.gain), int)
                self.assertEqual(channel.gain, gain)

    def test_gain_round_trip(self):
        channel = self.dac.channel_c
        for gain, command in ((2, b"\xc7"), (1, b"\xc5")):
            with self.subTest(gain=gain):
                channel.gain = gain
                self.write.assert_called_with(command)
                self.assertEqual(channel.gain, gain)

    def test_write_flags(self):
        self.dac.channel_a.vref = Vref.INTERNAL
        self.write.assert_called_with(b"\x8b")
        self.dac.channel_a.gain = 2
        self.write.assert_called_with(b"\xcd")
        self.dac.channel_a.raw_value = 0xFED
        self.write.assert_called_with(bytes.fromhex("40 9fed"))
        self.dac.save_settings()
        self.write.assert_called_with(bytes.fromhex("50 9fed 1456 8789 9abc"))
