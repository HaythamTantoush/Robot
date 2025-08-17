import time, random, threading
import st7735
from PIL import Image, ImageDraw
from config import TFT_WIDTH, TFT_HEIGHT, TFT_DC, TFT_RST, TFT_BL

class Eyes(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self._stop = threading.Event()
        self.disp = st7735.ST7735(
            port=0, cs=st7735.BG_SPI_CS_BACK,
            dc=TFT_DC, rst=TFT_RST, backlight=TFT_BL,
            rotation=0, invert=False, spi_speed_hz=6_000_000
        )
        self.disp.begin(); self.disp.set_backlight(1)
        self.img  = Image.new("RGB", (TFT_WIDTH, TFT_HEIGHT), (0,0,0))
        self.draw = ImageDraw.Draw(self.img)
        # geometry
        self.R, self.PR = 22, 8
        self.CY = TFT_HEIGHT//2
        self.LX, self.RX = 40, 88
        # state
        self.px = self.py = 0.0
        self.tx = self.ty = 0
        self.blinking = False
        self.lid = 0
        self.dirr = 1
        self.next_gaze  = time.time() + 0.3
        self.next_blink = time.time() + random.uniform(2.5, 6.0)

    def stop(self): self._stop.set()

    def _draw_eye(self, cx, cy, eyelid, offx, offy):
        d = self.draw; R, PR = self.R, self.PR
        d.ellipse((cx-R, cy-R, cx+R, cy+R), fill=(255,255,255))
        if eyelid > 0:
            d.rectangle((cx-R, cy-R, cx+R, cy-R+eyelid), fill=(0,0,0))
            d.rectangle((cx-R, cy+R-eyelid, cx+R, cy+R), fill=(0,0,0))
        lim = R - PR - 2
        ox = int(max(-lim, min(lim, offx)))
        oy = int(max(-lim, min(lim, offy)))
        d.ellipse((cx+ox-PR, cy+oy-PR, cx+ox+PR, cy+oy+PR), fill=(0,0,0))

    def run(self):
        FRAME = 1/30
        while not self._stop.is_set():
            now = time.time()
            if not self.blinking and now >= self.next_gaze:
                self.tx = random.randint(-4, 4)
                self.ty = random.randint(-3, 3)
                self.next_gaze = now + random.uniform(0.18, 0.32)

            self.px += (self.tx - self.px)*0.25
            self.py += (self.ty - self.py)*0.25

            if not self.blinking and now >= self.next_blink:
                self.blinking = True; self.dirr = 1; self.lid = 0
            if self.blinking:
                self.lid += self.dirr * 4
                if self.lid >= 2*self.R: self.lid, self.dirr = 2*self.R, -1
                if self.lid <= 0 and self.dirr == -1:
                    self.blinking = False
                    self.next_blink = now + random.uniform(2.5, 6.0)

            self.draw.rectangle((0,0,TFT_WIDTH,TFT_HEIGHT), fill=(0,0,0))
            self._draw_eye(self.LX, self.CY, self.lid, self.px, self.py)
            self._draw_eye(self.RX, self.CY, self.lid, self.px, self.py)
            self.disp.display(self.img)
            time.sleep(FRAME)
