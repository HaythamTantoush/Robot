import time
import busio, board
from adafruit_pca9685 import PCA9685
from adafruit_motor import servo
from config import (I2C_ADDR, PULSE_MIN_US, PULSE_MAX_US, ACTUATION_RANGE,
                    PAN_MIN, PAN_MAX, PAN_CENTER)

class ServoRig:
    def __init__(self, ch_pan:int|None=0, ch_tilt:int|None=None, freq=50):
        i2c = busio.I2C(board.SCL, board.SDA)
        self.pca = PCA9685(i2c, address=I2C_ADDR); self.pca.frequency = freq
        self.pan  = servo.Servo(self.pca.channels[ch_pan],  min_pulse=PULSE_MIN_US,
                                max_pulse=PULSE_MAX_US, actuation_range=ACTUATION_RANGE) if ch_pan is not None else None
        self.tilt = servo.Servo(self.pca.channels[ch_tilt], min_pulse=PULSE_MIN_US,
                                max_pulse=PULSE_MAX_US, actuation_range=ACTUATION_RANGE) if ch_tilt is not None else None
        self.pan_angle = float(PAN_CENTER)

    def _clamp(self, v, lo, hi): return max(lo, min(hi, v))

    def set_pan(self, ang:float):
        if not self.pan: return
        ang = self._clamp(ang, PAN_MIN, PAN_MAX)
        self.pan.angle = ang
        self.pan_angle = ang

    def set_tilt(self, ang:float):
        if not self.tilt: return
        self.tilt.angle = self._clamp(ang, 0, 180)

    def center(self):
        if self.pan:  self.pan.angle  = PAN_CENTER; self.pan_angle = PAN_CENTER
        if self.tilt: self.tilt.angle = 90

    def float_pan(self):
        # stop PWM to reduce jitter at center
        if self.pan:  self.pca.channels[self.pan.channel.index].duty_cycle = 0

    def close(self):
        try: self.center()
        except: pass
        self.pca.deinit()
