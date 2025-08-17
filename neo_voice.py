import os, time, threading
import speech_recognition as sr
from config import MIC_INDEX, LANG, GEMINI_API_KEY
from ha_client import call_service, get_state

class VoiceLoop(threading.Thread):
    def __init__(self, track_toggle_cb):
        super().__init__(daemon=True)
        self.stop_evt = threading.Event()
        self.track_toggle_cb = track_toggle_cb

    def stop(self): self.stop_evt.set()

    def _recognize_once(self, r, mic):
        with mic as source:
            r.adjust_for_ambient_noise(source, duration=0.4)
            audio = r.listen(source, phrase_time_limit=6)
        try:
            txt = r.recognize_google(audio, language=LANG)
            return txt.strip()
        except Exception as e:
            return None

    def run(self):
        # tame ALSA/pyaudio noise a bit
        os.environ["PYTHONWARNINGS"] = "ignore"
        r = sr.Recognizer()
        mic = sr.Microphone(device_index=MIC_INDEX) if MIC_INDEX is not None else sr.Microphone()
        print("[Voice] Ready. Say: 'track on/off', 'light on/off/toggle/status', or 'quit'.")

        while not self.stop_evt.is_set():
            text = self._recognize_once(r, mic)
            if not text: 
                continue
            low = text.lower()
            print(f"[You] {text}")

            # quit
            if low == "quit":
                print("[Voice] Quit command received.")
                self.stop_evt.set(); break

            # tracking
            if low in ("track on", "tracking on", "follow on"):
                self.track_toggle_cb(True);  print("[Neo] Face tracking enabled.")
                continue
            if low in ("track off", "tracking off", "follow off"):
                self.track_toggle_cb(False); print("[Neo] Face tracking disabled.")
                continue

            # home assistant demo (expects light.living_room in your HA later)
            if low in ("light on","turn on the light"):
                call_service("light","turn_on","light.living_room")
                print("[Neo] Light on (request sent)."); continue
            if low in ("light off","turn off the light"):
                call_service("light","turn_off","light.living_room")
                print("[Neo] Light off (request sent)."); continue
            if low in ("light toggle","toggle the light"):
                call_service("light","toggle","light.living_room")
                print("[Neo] Light toggled (request sent)."); continue
            if low in ("light status","what is the light status"):
                code, body = get_state("light.living_room")
                print("[Neo] Light state:", body["state"] if code==200 else body); continue

            # simple fallback (optional Gemini hook)
            if GEMINI_API_KEY:
                print("[Neo] (LLM answer would go here)")
            else:
                print("[Neo] I heard you, but LLM is disabled. (Fill GEMINI_API_KEY to enable.)")

            time.sleep(0.1)
