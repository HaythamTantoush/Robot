import time, threading, cv2
from picamera2 import Picamera2
from config import (CAM_SIZE, FRONTAL_CASCADE, PROFILE_CASCADE,
                    PAN_MIN, PAN_MAX, PAN_CENTER)
from servo_control import ServoRig

class FaceFollower(threading.Thread):
    def __init__(self, rig:ServoRig, enabled:bool=True):
        super().__init__(daemon=True)
        self.rig = rig
        self.enabled = enabled
        self.stop_evt = threading.Event()

        self.cam = Picamera2()
        self.cam.configure(self.cam.create_preview_configuration(
            main={"size": CAM_SIZE, "format":"RGB888"}, display=None))
        self.cam.start(); time.sleep(0.3)

        self.frontal = cv2.CascadeClassifier(FRONTAL_CASCADE)
        self.profile = cv2.CascadeClassifier(PROFILE_CASCADE)

        # control gains
        self.kp = 1.0
        self.max_step = 6.0
        self.dead = 0.4
        self.center_band = 3
        self.recenter_after = 2.5
        self.recenter_step = 2.0

        self.cur = float(PAN_CENTER)
        self.last_seen = 0.0

    def stop(self): self.stop_evt.set()

    def _clamp(self, v, lo, hi): return max(lo, min(hi, v))

    def run(self):
        print("[FaceFollow] running…")
        while not self.stop_evt.is_set():
            if not self.enabled:
                time.sleep(0.05); continue

            rgb = self.cam.capture_array()
            gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            faces = self.frontal.detectMultiScale(gray, 1.1, 5, minSize=(40,40))
            if len(faces) == 0:
                faces = self.profile.detectMultiScale(gray, 1.1, 5, minSize=(40,40))

            now = time.time()
            if len(faces):
                x,y,w,h = max(faces, key=lambda f: f[2]*f[3])
                cx = x + w/2
                width = rgb.shape[1]
                target = PAN_MIN + (self._clamp(cx,0,width)/width)*(PAN_MAX-PAN_MIN)
                err = target - self.cur
                if abs(err) > self.dead:
                    step = self._clamp(err*self.kp, -self.max_step, self.max_step)
                    self.cur = self._clamp(self.cur + step, PAN_MIN, PAN_MAX)
                    self.rig.set_pan(self.cur)
                self.last_seen = now
            else:
                if (now - self.last_seen) > self.recenter_after:
                    if abs(self.cur - PAN_CENTER) > self.center_band:
                        sgn = 1 if PAN_CENTER > self.cur else -1
                        self.cur = self._clamp(self.cur + sgn*self.recenter_step, PAN_MIN, PAN_MAX)
                        self.rig.set_pan(self.cur)

            time.sleep(0.02)

        try: self.cam.stop()
        except: pass
        print("[FaceFollow] stopped.")
