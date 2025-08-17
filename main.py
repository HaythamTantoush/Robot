# -*- coding: utf-8 -*-
"""
Unified demo runner for the_project:
- Silences ALSA/JACK spam
- Eyes animation thread (ST7735)
- Face tracking thread (Picamera2 + PCA9685 pan servo)
- Voice control thread (SpeechRecognition, optional LLM via Gemini)
- HA control via ha_client.py
No TTS: answers are printed so it works without a speaker.
"""

# -------- Silence ALSA/JACK BEFORE anything touches audio ----------
import os
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")      # no speaker -> avoid SDL noise
os.environ.setdefault("JACK_NO_START_SERVER", "1")
os.environ.setdefault("PULSE_PROP_syslog_level", "0")
os.environ.setdefault("ALSA_CARD", "null")

import ctypes, ctypes.util
try:
    ERROR_HANDLER_FUNC = ctypes.CFUNCTYPE(None,
                                          ctypes.c_char_p, ctypes.c_int,
                                          ctypes.c_char_p, ctypes.c_int,
                                          ctypes.c_char_p)
    def _alsa_err_ignore(filename, line, function, err, fmt):
        return
    c_blah = ERROR_HANDLER_FUNC(_alsa_err_ignore)
    _asound = ctypes.cdll.LoadLibrary(ctypes.util.find_library('asound'))
    _asound.snd_lib_error_set_handler(c_blah)
except Exception:
    pass
# -------------------------------------------------------------------

import time
import threading
import queue
import traceback
from pathlib import Path

# Local modules you already have in the_project
# (If any of these are missing, tell me which one and we’ll paste it again.)
from ha_client import call_service, ha_get, test_connection   # uses .env
from face_follow_headless import run_face_follow, stop_face_follow, is_running as track_is_running
from pi_eyes import Eyes                                      # your working eyes class

# Optional voice + LLM
import speech_recognition as sr

# ---------- Config toggles ----------
ENABLE_EYES       = True
ENABLE_TRACKING   = True
ENABLE_VOICE      = True
MIC_INDEX         = None   # set to an int if you know it, else None auto-pick
LANG_CODE         = "en-US"

# Face tracking control (shared)
TRACK_EVENT = threading.Event()     # set -> tracking active, clear -> paused

# ---------- Optional LLM (Gemini) ----------
import requests
import json
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

def llm_answer(prompt: str) -> str:
    """Tiny Gemini wrapper. Returns text or a fallback if no key."""
    if not GEMINI_API_KEY:
        return "(LLM disabled) I can’t access the internet now, but I’m listening."
    try:
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"
        headers = {"Content-Type": "application/json"}
        params = {"key": GEMINI_API_KEY}
        payload = {"contents": [{"parts":[{"text": prompt}]}]}
        r = requests.post(url, headers=headers, params=params, json=payload, timeout=15)
        r.raise_for_status()
        data = r.json()
        # extract text
        t = data["candidates"][0]["content"]["parts"][0]["text"]
        return t.strip()
    except Exception as e:
        return f"(LLM error) {e.__class__.__name__}: {e}"

# ---------- Eyes thread ----------
def eyes_thread():
    try:
        eyes = Eyes()  # uses your working ST7735 wiring
        eyes.run()     # blocking animation loop; it handles its own timing
    except Exception:
        print("[Eyes] crashed:")
        traceback.print_exc()

# ---------- Tracking thread ----------
def tracking_thread():
    # run_face_follow() blocks and reads TRACK_EVENT state
    try:
        run_face_follow(track_event=TRACK_EVENT)  # your face_follow_headless supports this flag
    except TypeError:
        # if your current file doesn't accept track_event, we shim it:
        try:
            while True:
                if TRACK_EVENT.is_set() and not track_is_running():
                    run_face_follow()  # starts and blocks until interrupted
                time.sleep(0.2)
        except Exception:
            print("[Track] crashed:")
            traceback.print_exc()
    except Exception:
        print("[Track] crashed:")
        traceback.print_exc()

# ---------- Voice thread ----------
HELP_TEXT = ("Say: 'track on', 'track off', 'light on/off/toggle/status', "
             "or ask a general question. Say 'quit' to exit.")

def voice_thread():
    print("[Voice] " + HELP_TEXT)
    r = sr.Recognizer()
    r.dynamic_energy_threshold = True
    r.energy_threshold = 300

    # Choose mic
    mic = None
    try:
        if MIC_INDEX is None:
            mic = sr.Microphone()  # default device
            print("[Voice] Using default microphone.")
        else:
            mic = sr.Microphone(device_index=MIC_INDEX)
            print(f"[Voice] Using microphone index {MIC_INDEX}.")
    except Exception as e:
        print(f"[Voice] Mic error: {e}. Voice disabled.")
        return

    with mic as source:
        r.adjust_for_ambient_noise(source, duration=0.8)
        print("[Voice] Listening… (Ctrl+C to stop)")

    while True:
        try:
            with mic as source:
                audio = r.listen(source, timeout=None, phrase_time_limit=8)
            try:
                text = r.recognize_google(audio, language=LANG_CODE).lower().strip()
                if not text:
                    continue
                print(f"[Voice] You: {text}")

                # Commands:
                if text in ("quit", "exit", "stop app"):
                    print("[Voice] Bye.")
                    os._exit(0)

                elif text in ("help", "what can you do"):
                    print("[Voice]", HELP_TEXT)

                elif text.startswith("track "):
                    if "on" in text:
                        TRACK_EVENT.set()
                        print("[Track] Enabled.")
                    elif "off" in text:
                        TRACK_EVENT.clear()
                        stop_face_follow()
                        print("[Track] Disabled.")
                    else:
                        print("[Track] Say 'track on' or 'track off'.")

                elif text.startswith(("light ", "switch ")):
                    # Home Assistant test switch
                    ent = "input_boolean.neo_test_switch"
                    if "on" in text:
                        s = call_service("input_boolean", "turn_on", ent)
                        print("[HA] light on ->", s)
                    elif "off" in text:
                        s = call_service("input_boolean", "turn_off", ent)
                        print("[HA] light off ->", s)
                    elif "toggle" in text:
                        s = call_service("input_boolean", "toggle", ent)
                        print("[HA] light toggle ->", s)
                    elif "status" in text or "state" in text:
                        st = ha_get(f"/api/states/{ent}")
                        if isinstance(st, dict):
                            print("[HA] state:", st.get("state"))
                        else:
                            print("[HA] status error:", st)
                    else:
                        print("[HA] Try: light on/off/toggle/status")

                else:
                    # General Q -> LLM
                    reply = llm_answer(text)
                    print(f"[Neo] {reply}")

            except sr.UnknownValueError:
                # no speech recognized; ignore quietly
                pass
            except Exception as e:
                print(f"[Voice] Recognize error: {e}")

        except KeyboardInterrupt:
            print("\n[Voice] Stopping.")
            return
        except Exception as e:
            print(f"[Voice] Listen error: {e}")
            time.sleep(0.3)

# ---------- Main ----------
def main():
    print("[Boot] Starting unified demo…")

    # Quick HA check (won’t crash if auth missing)
    try:
        test_connection()
    except Exception as e:
        print("[HA] test_connection:", e)

    # Start eyes
    if ENABLE_EYES:
        threading.Thread(target=eyes_thread, daemon=True).start()
        print("[Boot] Eyes thread started.")

    # Start tracking (initially ON if ENABLE_TRACKING)
    if ENABLE_TRACKING:
        TRACK_EVENT.set()
        threading.Thread(target=tracking_thread, daemon=True).start()
        print("[Boot] Tracking thread started (enabled).")
    else:
        TRACK_EVENT.clear()
        threading.Thread(target=tracking_thread, daemon=True).start()
        print("[Boot] Tracking thread started (disabled).")

    # Start voice
    if ENABLE_VOICE:
        threading.Thread(target=voice_thread, daemon=True).start()
        print("[Boot] Voice thread started.")

    print("[Boot] Ready. " + HELP_TEXT)

    # Keep main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            TRACK_EVENT.clear()
            stop_face_follow()
        except Exception:
            pass
        print("\n[Boot] Exiting.")

if __name__ == "__main__":
    main()
