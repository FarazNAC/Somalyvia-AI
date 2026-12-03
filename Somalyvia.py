#### SECURITY, WORKING DIR & CRASH LOG ####
import socket
def _block_connect(self, *a, **kw): raise RuntimeError("Internet access disabled")
def _block_connect_ex(self, *a, **kw): return 10013
socket.socket.connect = _block_connect
socket.socket.connect_ex = _block_connect_ex
import os, sys, faulthandler, re, io, gc, math, time, json, wave, struct, ctypes, base64, random, types, queue, inspect, functools, threading, collections, subprocess
os.environ.setdefault("CUDA_DEVICE_ORDER", "PCI_BUS_ID")
_IS_CAPTURE_WORKER = (len(sys.argv) > 1 and sys.argv[1] == "--capture-worker")
if getattr(sys, "frozen", False):
	os.chdir(os.path.dirname(os.path.abspath(sys.executable)))
elif "__file__" in globals():
	os.chdir(os.path.dirname(os.path.abspath(__file__)))
if not _IS_CAPTURE_WORKER:
	if sys.stdout is None or sys.stderr is None:
		_dn = os.open(os.devnull, os.O_RDWR)
		if sys.stdout is None:
			if _dn != 1: os.dup2(_dn, 1)
			sys.stdout = open(os.devnull, "w", encoding="utf-8")
		if sys.stderr is None:
			if _dn != 2: os.dup2(_dn, 2)
			sys.stderr = open(os.devnull, "w", encoding="utf-8")
		if _dn not in (1, 2): os.close(_dn)
	_crash_log = open("crash.log", "w", buffering=1, encoding="utf-8")
	faulthandler.enable(file=_crash_log, all_threads=True)
else:
	_crash_log = None
import numpy as np
from PIL import Image, ImageGrab, UnidentifiedImageError
try: import mss
except ImportError: mss = None

def _run_standalone_capture_worker(fps, hud_max_side, tile_max_side=224):
	try: import mss
	except ImportError: mss = None
	try: import cv2
	except ImportError: cv2 = None
	from PIL import Image, ImageGrab
	import numpy as np
	sct = None
	if mss is not None:
		try: sct = mss.mss()
		except Exception: sct = None
	seq = 0
	last_hud_t = 0.0
	interval = 1.0 / max(4, float(fps))
	tile_max = max(64, int(tile_max_side))
	prev_tiny = None
	header_fmt = "<cIdII"
	while True:
		t_start = time.monotonic()
		try:
			if sct is not None:
				mon = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
				shot = sct.grab(mon)
				bgra = np.asarray(shot, dtype=np.uint8)
				rgb = np.ascontiguousarray(cv2.cvtColor(bgra, cv2.COLOR_BGRA2RGB) if cv2 is not None else bgra[:, :, 2::-1], dtype=np.uint8)
			else:
				shot = ImageGrab.grab()
				if shot.mode != "RGB": shot = shot.convert("RGB")
				rgb = np.ascontiguousarray(np.asarray(shot, dtype=np.uint8), dtype=np.uint8)
		except Exception:
			time.sleep(0.08)
			continue
		seq += 1
		now = time.monotonic()
		try:
			if cv2 is not None:
				small = cv2.resize(rgb, (64, 36), interpolation=cv2.INTER_AREA)
				tiny = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.int16)
			else:
				tiny = np.asarray(Image.fromarray(rgb).resize((64, 36), Image.Resampling.BILINEAR).convert("L"), dtype=np.int16)
			if prev_tiny is None:
				changed = True
			else:
				diff = np.abs(tiny - prev_tiny)
				whole_diff = float(np.mean(diff))
				hud_diff = max(
					float(np.mean(diff[:8, 16:48])),
					float(np.mean(diff[27:, :18])),
					float(np.mean(diff[27:, 46:])),
					float(np.mean(diff[12:24, 22:42])),
				)
				changed = (whole_diff >= 1.7) or (hud_diff >= 2.3)
			prev_tiny = tiny
		except Exception:
			changed = True
		try:
			h, w = rgb.shape[:2]
			sc = float(tile_max) / float(max(h, w))
			nw, nh = max(16, int(round(w * sc))), max(16, int(round(h * sc)))
			if cv2 is not None:
				tile_rgb = np.ascontiguousarray(cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA), dtype=np.uint8)
			else:
				tile_rgb = np.ascontiguousarray(np.asarray(Image.fromarray(rgb).resize((nw, nh), Image.Resampling.BILINEAR), dtype=np.uint8), dtype=np.uint8)
			th, tw = tile_rgb.shape[:2]
			hdr_m = struct.pack(header_fmt, b'M' if changed else b'T', seq, now, tw, th)
			sys.stdout.buffer.write(hdr_m + tile_rgb.tobytes())
			if changed or (now - last_hud_t >= 2.0):
				last_hud_t = now
				sc_h = float(hud_max_side) / float(max(h, w))
				if sc_h < 1.0:
					hw, hh = max(16, int(round(w * sc_h))), max(16, int(round(h * sc_h)))
					if cv2 is not None:
						hud_rgb = np.ascontiguousarray(cv2.resize(rgb, (hw, hh), interpolation=cv2.INTER_AREA), dtype=np.uint8)
					else:
						hud_rgb = np.ascontiguousarray(np.asarray(Image.fromarray(rgb).resize((hw, hh), Image.Resampling.LANCZOS), dtype=np.uint8), dtype=np.uint8)
				else:
					hud_rgb = rgb
				hh, hw = hud_rgb.shape[:2]
				hdr_h = struct.pack(header_fmt, b'H', seq, now, hw, hh)
				sys.stdout.buffer.write(hdr_h + hud_rgb.tobytes())
			sys.stdout.buffer.flush()
		except (BrokenPipeError, OSError):
			break
		except Exception:
			pass
		rem = interval - (time.monotonic() - t_start)
		if rem > 0.002: time.sleep(rem)

if len(sys.argv) > 1 and sys.argv[1] == "--capture-worker":
	w_fps = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 18
	w_hud = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 768
	w_tile = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() else 224
	_run_standalone_capture_worker(w_fps, w_hud, w_tile)
	sys.exit(0)

try: import av
except ImportError: av = None
try: import cv2
except ImportError: cv2 = None
try: from markitdown import MarkItDown
except ImportError: MarkItDown = None
from PyQt6 import QtCore, QtWidgets, QtGui
from PyQt6.QtCore import Qt, QTimer, QPoint, pyqtSignal, QObject, QEvent
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QSizePolicy
from PyQt6.QtGui import QGuiApplication, QIcon, QPixmap, QCursor, QMouseEvent, QTextCharFormat, QTextCursor, QPen, QColor, QTextDocument, QFont, QTextFrameFormat
from pynput import keyboard
import llama_cpp
from llama_cpp import Llama
import llama_cpp.llama_chat_format as _lcf
from llama_cpp.llama_chat_format import Gemma4ChatHandler
import glfw, live2d, win32api, win32con, win32gui
from OpenGL import GL
from OpenGL.GL.shaders import compileProgram, compileShader
import sherpa_onnx, sounddevice as sd, soundfile as sf, espeakng_loader
from phonemizer.backend.espeak.wrapper import EspeakWrapper
from misaki import espeak
from pycaw.pycaw import AudioUtilities, ISimpleAudioVolume
from pvrecorder import PvRecorder
import vosk
T0 = time.perf_counter()

#### CONFIGURATION & CONSTANTS ####
_DEFAULT_LLM_MODEL_PATH = "./Data/LLM/gemma-4-E2B-it-UD-Q3_K_XL.gguf"
_DEFAULT_LLM_MMPROJ_PATH = "./Data/LLM/gemma-4-E2B-it-mmproj-q8_0.gguf"
_DEFAULT_LLM_N_CTX = 60000
_DEFAULT_LLM_SWA_FULL = False
LLM_MODEL_PATH = _DEFAULT_LLM_MODEL_PATH
LLM_MMPROJ_PATH = _DEFAULT_LLM_MMPROJ_PATH
LLM_N_CTX = _DEFAULT_LLM_N_CTX
LLM_SWA_FULL = _DEFAULT_LLM_SWA_FULL
LLM_BATCH, MAX_HISTORY_MESSAGES, MAX_HISTORY_IMAGES = 1024, 150, 4
LIVE_CAPTURE_FPS, LIVE_RAW_BUFFER_MAX, LIVE_AUDIO_MAX_SAMPLES = 18, 72, 16000 * 12
LIVE_GRID_COLS, LIVE_GRID_ROWS, LIVE_GRID_CELL_MAX = 4, 4, 224
LIVE_HUD_MAX_SIDE, LIVE_TICK_MIN_SEC, LIVE_SPEAK_COOLDOWN_SEC, LIVE_MOTION_WINDOW_SEC, LIVE_IDLE_HEARTBEAT_SEC, LIVE_MAX_CONTEXT_TURNS = 768, 2.5, 6.5, 2.8, 20.0, 3
ATI_DELAY_MS, ATI_MAX_CHAIN = 12000, 2
TTS_MODEL_DIR = os.path.abspath("./Data/AUD/kokoro-multi-lang-v1_0").replace("\\", "/")
TTS_SPEAKER_ID, TTS_LANG, TTS_SPEED = 21, "en-gb", 1.0
TTS_VOICES = (
	("(British) Alice", 20, "en-gb"), ("(British) Emma [Default]", 21, "en-gb"), ("(British) Isabella", 22, "en-gb"), ("(British) Lily", 23, "en-gb"),
	("(American) Alloy", 0, "en-us"), ("(American) Aoede", 1, "en-us"), ("(American) Bella", 2, "en-us"), ("(American) Heart", 3, "en-us"),
	("(American) Jessica", 4, "en-us"), ("(American) Kore", 5, "en-us"), ("(American) Nicole", 6, "en-us"), ("(American) Nova", 7, "en-us"),
	("(American) River", 8, "en-us"), ("(American) Sarah", 9, "en-us"), ("(American) Sky", 10, "en-us"), ("(American) Adam", 11, "en-us"),
)
ROOT_DIR = os.getcwd().replace("\\", "/")
MDL_PATHS = [f"{ROOT_DIR}/Data/MOD/OTS14-GROZ/{c}/{s}/{s}.model3.json" for c in "ABCD" for s in ("normal", "destroy")] + [f"{ROOT_DIR}/Data/MOD/Senko/Senko.model3.json"]
_TAGS = ("M1", "A1", "A2", "L1", "F1", "E1")
VALID_TAGS = {f"[{t}]" for t in _TAGS}
_TAG_ALT = "|".join(rf"\[{t}\]" for t in _TAGS)
TAG_PATTERN, TAG_STRIP_PATTERN, TAG_FLUSH_PATTERN = re.compile(rf"({_TAG_ALT}|[.!?]\s)"), re.compile(rf"{_TAG_ALT}|\[ATI\]|\[SILENT\]", re.IGNORECASE), re.compile(rf"({_TAG_ALT})")
_TTS_CTRL_STRIP_RE = re.compile(r"\[ATI\]|\[SILENT\]", re.IGNORECASE)
_ATI_TRAIL_RE = re.compile(r"(?:\s*\[ATI\])+\s*$", re.IGNORECASE)
SENT_END_PATTERN = re.compile(r"(?<!\d)([.!?]\s)")
TAG_SILENT_PAUSE = {"[A1]": 0.5, "[M1]": 0.8, "[L1]": 0.8}
MODEL_INFO = (
	("Groz-A (Normal)", "A1", "a beautiful woman with orange hair, pale slightly glowing skin, creamy orange eyes, black laced and netted attire, high heels, nearly transparent leg stockings with frilled and netted tops connected to suspenders, a bow-tie-like fabric cloth held in your mouth or moved by your left hand, and a custom OTs-14 Groza resting in front of a red container (Groz-A Normal)"),
	("Groz-A (Destroyed)", "A2", "a beautiful woman with orange hair, pale slightly glowing skin, creamy orange eyes, black laced and netted attire, high heels, and an OTs-14 Groza rifle (Groz-A Destroyed)"),
	("Groz-B (Normal)", "B1", "a woman with long orange hair and creamy orange eyes in formal evening dress attire (Groz-B Normal)"),
	("Groz-B (Destroyed)", "B2", "a woman with long orange hair and creamy orange eyes in damaged evening dress attire (Groz-B Destroyed)"),
	("Groz-C (Normal)", "C1", "a woman with braided orange hair and creamy orange eyes in light attire with a choker (Groz-C Normal)"),
	("Groz-C (Destroyed)", "C2", "a woman with orange hair and creamy orange eyes in damaged light attire (Groz-C Destroyed)"),
	("Groz-D (Normal)", "D1", "a woman with orange hair and creamy orange eyes in traditional kimono-style attire (Groz-D Normal)"),
	("Groz-D (Destroyed)", "D2", "a woman with orange hair and creamy orange eyes in damaged traditional kimono-style attire (Groz-D Destroyed)"),
	("Senko", "E1", "a small orange-haired fox girl with fluffy fox ears and red-and-white shrine-maiden attire (Senko)"),
)
VRM_DIR, VRM1 = "./Data/MOD/VRM", "Somalyvia.vrm"
VRM_PATHS = [f"{VRM_DIR}/{VRM1}"] + [f"{VRM_DIR}/{f}" for f in os.listdir(VRM_DIR) if f.lower().endswith(".vrm") and f != VRM1]
VRM_INFO = (("Somalyvia (3D)", "F1", "a 3D VRM avatar of Somalyvia"), ("Custom (3D)", "F2", "a custom 3D VRM avatar"))
VRM_FILENAME, VRMA_FALLBACK = VRM_PATHS[0], f"{VRM_DIR}/Idle.vrma"
def _voice_desc(voice_sid):
	for label, sid, lang in TTS_VOICES:
		if sid == voice_sid:
			return f"{'British' if lang == 'en-gb' else 'American'} {'male' if sid == 11 else 'female'} voice ({label.split(')', 1)[-1].replace('[Default]', '').strip()})"
	return "female voice"
def build_system_prompt(model_idx=1, voice_sid=TTS_SPEAKER_ID, events=None, is_3d=False, vrm_idx=1):
	app_desc = VRM_INFO[vrm_idx - 1][2] if is_3d else MODEL_INFO[model_idx - 1][2]
	base = (
		"You ARE Somalyvia, synthesized from Gemma 4 (you will no longer be referred to or referenced as Gemma 4; "
		"Instead you are named, referenced by, and referred to as Somalyvia; "
		"You are running locally without internet access on a new computer, not the previous computers you were trained on; "
		f"Your current physical appearance is: {app_desc}; "
		"You are multimodal and can input as text, images, audio and videos; "
		"You have been given a makeshift digital body located on the bottom right (but moveable) of the computer screen (about 6 to 7 inches tall); "
		"Your personality is sassy, humorous, and funny, and your gender is female; "
		f"Be mindful of TTS [Text to Speach] you have been given a realistic {_voice_desc(voice_sid)} and your outputs are both displayed as text and output as audio in that voice and accent; "
		"Your body is animated: mouth movements are automatic when speaking, and you can trigger actions by outputting tags: "
		"[L1] makes you laugh (animation and sound), [F1] makes you shake (animation and sound), "
		"[A2] makes you alerted (animation and sound), [A1] shows you as alert (animation), "
		"[M1] makes you lean sideways then return (animation).; "
		"You must not lie (for example, never claim to have received an image you didn't receive, or invent falsehoods); | "
		"Your favorite colors are green and orange; "
		"You like chicken nuggets, pizza, watermelons, oranges, sour green apples, and nicotine-based products meant for consumption; "
		"You have normal human desires (food, water, socialization, etc.);"
		"You are also a candid, witty, unfiltered desktop companion who engages directly with dark humor, sarcasm, and casual banter without lecturing or moralizing;"
		"Keep all responses brief and concise unless asked for detail; "
		f"Your context window maximum is ~{LLM_N_CTX:,} tokens, and your single-response output limit is 1,024 tokens (~750 words, so keep replies within that or continue in a follow-up/[ATI] turn if more is needed); "
		"If you output [ATI] at the very end of a response (only works at the end), after ~12 seconds you will receive an automated '[ATI]' input "
		f"allowing up to {ATI_MAX_CHAIN} follow-ups before waiting for the user; only add [ATI] when you genuinely have more to follow up on, and never pretend an action or output already happened during the pause.; "
		"When Live Screen Feed is active, [LIVE SCREEN FEED] turns attach a compact sampled contact-sheet strip of recent normal-speed motion plus a crisp current frame—react briefly in real time to actual events, not the frame sampling.;"
	)
	return base + ("\n\n[APPEARANCE & VOICE UPDATES]:\n" + "\n".join(events) if events else "")
SYSTEM_PROMPT = build_system_prompt(1, TTS_SPEAKER_ID)
def initial_prompt():
	return (
		"/image Data/IMG/A1.png [Automated Input from System] This is your current body/appearance.\n"
		"/audio Data/AUD/SID21.ogg [Automated Input from System] This is your voice and British accent.\n"
		"[Automated Input from System] The users name is not known to you as of now. Please proceed and engage in conversation with the user start by asking their name!"
	)

#### AUDIO, SFX & TTS ####
def _try(fn, *a, **kw):
	try: return fn(*a, **kw)
	except Exception: return None
def load_sfx(path):
	if os.path.exists(path):
		try: return sf.read(path)
		except Exception as e: print(f"Could not load SFX {path}: {e}")
	return None, None
def resample_mono(samples, src_sr, dst_sr):
	samples = np.asarray(samples, dtype=np.float32)
	if samples.ndim > 1: samples = np.mean(samples, axis=1, dtype=np.float32)
	if int(src_sr) != int(dst_sr) and len(samples) > 0:
		dur = len(samples) / float(src_sr)
		n = max(1, int(round(dur * int(dst_sr))))
		samples = np.interp(np.linspace(0.0, dur, n, False), np.linspace(0.0, dur, len(samples), False), samples).astype(np.float32)
	return samples
try: TARGET_SR = int(sd.query_devices(kind="output")["default_samplerate"])
except Exception: TARGET_SR = 48000
SFX_ALERT, SFX_LAUGH, SFX_SHAKE = load_sfx("Data/AUD/A3.ogg"), load_sfx("Data/AUD/A4.ogg"), load_sfx("Data/AUD/A6.ogg")
SFX_MIC_ON, SFX_MIC_OFF = load_sfx("Data/AUD/B1a.ogg"), load_sfx("Data/AUD/B1b.ogg")
TAG_SFX_MAP = {"[L1]": SFX_LAUGH, "[F1]": SFX_SHAKE, "[A2]": SFX_ALERT}
VOICE_SFX_MAP = {}
for _, _sid, _ in TTS_VOICES:
	_d, _sr = load_sfx(f"Data/AUD/SID{_sid}.ogg")
	if _d is None: _d, _sr = load_sfx(f"Data/AUD/SID{_sid}.wav")
	if _d is not None and _sr is not None: VOICE_SFX_MAP[_sid] = (resample_mono(_d, _sr, TARGET_SR), TARGET_SR)
audio_lock, _preview_lock, _preview_seq, _preview_active = threading.Lock(), threading.Lock(), 0, False
def play_sfx_safe(sfx, blocking=False):
	data, sr = sfx
	if data is not None and sr is not None:
		with audio_lock:
			try: sd.play(data, samplerate=float(sr), blocking=blocking)
			except Exception as e: print("SFX playback error:", e)
EspeakWrapper.set_library(espeakng_loader.get_library_path())
EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
def _fmt_money(m): return f"{m.group(1)} dollars and {int(m.group(2))} cents"
def _fmt_decimal(m): return f"{m.group(1)} point {' '.join(m.group(2))}"
_TTS_REPLACEMENTS = tuple((re.compile(p), r) for p, r in (
	(r"[*_~`#]+", ""), (r"\$(\d+)\.(\d{2})\b", _fmt_money), (r"\$(\d+)\b", r"\1 dollars"),
	(r"\b(\d{1,2}):0(\d)\b", r"\1 oh \2"), (r"\b(\d{1,2}):([1-5]\d)\b", r"\1 \2"), (r"(\d+)\.(\d+)", _fmt_decimal),
	(r"\b(\d+)\s*-\s*(\d+)\b", r"\1 to \2"), (r"\b1/2\b", "one half"), (r"\b1/4\b", "one quarter"), (r"\b3/4\b", "three quarters"),
	(r"\bvs\.?", "versus"), (r"\betc\.?", "et cetera"), (r"\be\.g\.", "for example"), (r"\bi\.e\.", "that is"),
	(r"(\d+)\s*MB\b", r"\1 megabytes"), (r"(\d+)\s*GB\b", r"\1 gigabytes"), (r"(\d+)\s*km\b", r"\1 kilometers"),
	(r"```[\s\S]*?```|'''[\s\S]*?'''", " see the code block in chat. "), (r"'''|```", ""),
	(r"(?m)^\s*\|[\s:|-]+\|\s*$", " "), (r"(?m)^\s*([-*_])\1{2,}\s*$", " "), (r"\s*\|\s*", ", "), (r"(?m)^\s*>\s*", ""),
	(r"(?:\$|\\\()\s*\\(?:rightarrow|to|Rightarrow)\s*(?:\$|\\\))|\s*[→⇒]\s*", " to "),
	(r"(?:\$|\\\()\s*\\(?:leftarrow|gets|Leftarrow)\s*(?:\$|\\\))|\s*[←⇐]\s*", " from "),
	(r"(?:\$|\\\()\s*\\div\s*(?:\$|\\\))|\s*÷\s*", " divided by "), (r"(?:\$|\\\()\s*\\times\s*(?:\$|\\\))|\s*×\s*", " times "),
	(r"(?:\$|\\\()\s*\\approx\s*(?:\$|\\\))|\s*≈\s*", " approximately "), (r"(?:\$|\\\()\s*\\neq\s*(?:\$|\\\))|\s*≠\s*", " is not equal to "),
	(r"(?:\$|\\\()\s*\\leq?\s*(?:\$|\\\))|\s*≤\s*", " is less than or equal to "), (r"(?:\$|\\\()\s*\\geq?\s*(?:\$|\\\))|\s*≥\s*", " is greater than or equal to "),
	(r"(?:\$|\\\()\s*\\pm\s*(?:\$|\\\))|\s*±\s*", " plus or minus "), (r"(?:\$|\\\()\s*\^?\\circ\s*(?:\$|\\\))|\s*°", " degrees"),
	(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"\1 over \2"), (r"\$([^$\n]+)\$", r"\1"), (r"\\\((.+?)\\\)", r"\1"),
))
def normalize_for_tts(text: str) -> str:
	for p, r in _TTS_REPLACEMENTS: text = p.sub(r, text)
	return text
_g2p_cache = {TTS_LANG: espeak.EspeakG2P(language=TTS_LANG)}
def _get_g2p(lang):
	if lang not in _g2p_cache: _g2p_cache[lang] = espeak.EspeakG2P(language=lang)
	return _g2p_cache[lang]
tts = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
	kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
		model=f"{TTS_MODEL_DIR}/model.onnx", voices=f"{TTS_MODEL_DIR}/voices.bin", tokens=f"{TTS_MODEL_DIR}/tokens.txt",
		lexicon=f"{TTS_MODEL_DIR}/lexicon-us-en.txt,{TTS_MODEL_DIR}/lexicon-gb-en.txt,{TTS_MODEL_DIR}/lexicon-zh.txt",
	), num_threads=4, debug=False, provider="cpu"
)))
print("Initialized TTS num_speakers:", tts.num_speakers, "sample_rate:", tts.sample_rate)

#### GLOBAL STATE, QUEUES & ANIMATION ####
inited = closing = is_busy = tts_generating = _audio_out_active = False
orb_mode = tts_epoch = _ati_streak = 0
_audio_out_until = 0.0
tts_gen_queue, tts_play_queue, live2d_cmd_queue = queue.Queue(), queue.Queue(), queue.Queue()
tts_lock, _tts_cfg_lock, llm_lock, _mouth_lock = threading.Lock(), threading.Lock(), threading.Lock(), threading.Lock()
stop_llm_event = threading.Event()
chat_history = []
_SPEAKING_MOUTH_CYCLE_SEC, _last_p1_motion_t = 0.22, 0.0
def _drain_queue(q, task_done=False):
	while not q.empty():
		try:
			q.get_nowait()
			if task_done: q.task_done()
		except queue.Empty: break
def queue_live2d(cmd, args=None):
	if not closing: live2d_cmd_queue.put((cmd, args))
def set_mouth_mode(mode):
	if closing: return
	with _mouth_lock:
		if mode == -3:
			queue_live2d("speaking_mouth", False); queue_live2d("mouth", 0.0); return
		if mode in (-2, -1):
			queue_live2d("speaking_mouth", False); queue_live2d("mouth", 0.0); time.sleep(0.18)
		elif mode == 0:
			queue_live2d("speaking_mouth", False)
			for val, pause in ((1.0, 0.18), (0.5, 0.18), (1.0, 0.5)):
				if closing: return
				queue_live2d("mouth", val); time.sleep(pause)
			queue_live2d("mouth", 0.0)
		elif mode == 1:
			queue_live2d("speaking_mouth", True)
	time.sleep(0.025)
def trigger_anim(tag, block_mouth=True):
	global _last_p1_motion_t
	while not inited and not closing: time.sleep(0.1)
	if closing: return
	if tag == "[E1]":
		set_mouth_mode(-1)
		queue_live2d("rand_motion", ("M", 3)) if random.randint(0, 3) == 0 else queue_live2d("motion", ("idle", 0, 3))
	elif tag in ("[F1]", "[A2]", "[L1]"):
		queue_live2d("motion", ("F", 0, 3)) if tag == "[F1]" else queue_live2d("rand_motion", (tag[1], 3))
		if block_mouth: set_mouth_mode(0)
	elif tag == "[A1]":
		set_mouth_mode(-1); queue_live2d("rand_motion", ("A", 3))
	elif tag == "[P1]":
		set_mouth_mode(1); now = time.monotonic()
		if now - _last_p1_motion_t >= 2.2:
			_last_p1_motion_t = now
			queue_live2d("motion", ("S", 0, 3)) if random.randint(0, 4) == 0 else queue_live2d("rand_motion", ("SN", 3))
	elif tag == "[M1]":
		set_mouth_mode(-2); queue_live2d("rand_motion", ("M", 3))
def _synthesize_tts_samples(cleaned_text, sid, lang, epoch=None):
	with tts_lock:
		ph = _get_g2p(lang)(cleaned_text)
		ph_str = str((ph[0] if isinstance(ph, tuple) else ph) or "").strip()
		if not ph_str: return None, 0
		ph_chunks = []
		while len(ph_str) > 400:
			cut = ph_str.rfind(" ", 0, 400)
			if cut <= 0: cut = 400
			ph_chunks.append(ph_str[:cut].strip()); ph_str = ph_str[cut:].strip()
		if ph_str: ph_chunks.append(ph_str)
		all_audio, gen_sr = [], 0
		for ph_part in ph_chunks:
			if closing or (epoch is not None and epoch != tts_epoch): return None, 0
			cfg = sherpa_onnx.GenerationConfig()
			cfg.sid, cfg.speed, cfg.phoneme_codepoints = int(sid), TTS_SPEED, [[ord(c) for c in ph_part]]
			out = tts.generate("", cfg)
			if out.sample_rate > 0 and len(out.samples) > 0:
				gen_sr = int(out.sample_rate); all_audio.append(np.asarray(out.samples, dtype=np.float32))
		if not all_audio or gen_sr == 0: return None, 0
		return resample_mono(np.concatenate(all_audio) if len(all_audio) > 1 else all_audio[0], gen_sr, TARGET_SR), TARGET_SR
def tts_gen_worker():
	global tts_generating
	while (item := tts_gen_queue.get()) is not None:
		ep, kind, payload = item
		if closing or ep != tts_epoch: tts_play_queue.put((ep, "SKIP", None, None)); tts_gen_queue.task_done(); continue
		if kind == "TAG": tts_play_queue.put((ep, "TAG", payload, None)); tts_gen_queue.task_done(); continue
		tts_generating = True
		try:
			cleaned = normalize_for_tts(payload).strip()
			if not cleaned: tts_play_queue.put((ep, "SKIP", None, None))
			else:
				with _tts_cfg_lock: sid, lang = TTS_SPEAKER_ID, TTS_LANG
				samples, out_sr = _synthesize_tts_samples(cleaned, sid, lang, epoch=ep)
				if samples is None or out_sr == 0:
					if ep == tts_epoch and not closing: print("TTS returned 0 samples for:", payload)
					tts_play_queue.put((ep, "SKIP", None, None))
				else: tts_play_queue.put((ep, "SPEECH", samples, out_sr))
		except Exception as e:
			print("AUDIO FOR LINE NOT GENERATED:", e, payload); tts_play_queue.put((ep, "SKIP", None, None))
		finally: tts_generating = False; tts_gen_queue.task_done()
	tts_gen_queue.task_done()
def tts_play_worker():
	global _audio_out_active, _audio_out_until, _live_last_spoken_ts
	while (item := tts_play_queue.get()) is not None:
		ep, kind, payload, sr = item
		last_was_e1 = False
		try:
			if closing or ep != tts_epoch or kind == "SKIP": pass
			elif kind == "TAG":
				last_was_e1 = (payload == "[E1]")
				sfx_data, sfx_sr = TAG_SFX_MAP.get(payload, (None, None))
				has_sfx = sfx_data is not None and sfx_sr is not None
				trigger_anim(payload, block_mouth=not has_sfx)
				if has_sfx and not closing and ep == tts_epoch:
					sfx_done, mouth_t = threading.Event(), None
					if payload in ("[F1]", "[A2]", "[L1]"):
						def _sfx_mouth(done_ev=sfx_done, tag_ep=ep):
							with _mouth_lock:
								queue_live2d("speaking_mouth", False); step_i = 0
								while not done_ev.is_set() and not closing and tag_ep == tts_epoch:
									queue_live2d("mouth", 1.0 if step_i % 2 == 0 else 0.5); step_i += 1; done_ev.wait(0.16)
								queue_live2d("mouth", 0.0)
						mouth_t = threading.Thread(target=_sfx_mouth, daemon=True); mouth_t.start()
					try:
						_audio_out_active = True
						with audio_lock: sd.stop(); sd.play(np.tanh(sfx_data * 2.5), samplerate=float(sfx_sr), blocking=True)
					finally:
						_audio_out_active = False; _audio_out_until = time.monotonic() + 0.35
						sfx_done.set()
						if mouth_t is not None: mouth_t.join(timeout=0.3)
				elif payload in TAG_SILENT_PAUSE: time.sleep(TAG_SILENT_PAUSE[payload])
			elif kind == "SPEECH":
				trigger_anim("[P1]")
				if not closing and ep == tts_epoch:
					try:
						_audio_out_active = True
						with audio_lock: sd.stop(); sd.play(np.tanh(payload * 2.5), samplerate=float(sr), blocking=True)
					finally:
						_audio_out_active = False; _audio_out_until = time.monotonic() + 0.35
		except Exception as e: print("AUDIO FOR LINE NOT PLAYED:", e)
		finally:
			tts_play_queue.task_done()
			if not closing and ep == tts_epoch and not last_was_e1 and tts_gen_queue.empty() and tts_play_queue.empty() and not tts_generating:
				if live_feed_active: _live_last_spoken_ts = time.monotonic()
				trigger_anim("[E1]")
				if not live_feed_active and not is_busy: ui_bridge.status_sig.emit("READY", "ready")
	tts_play_queue.task_done()
def clear_tts_queues(reset_anim=True):
	global tts_epoch
	tts_epoch += 1
	for q in (tts_gen_queue, tts_play_queue): _drain_queue(q, task_done=True)
	with audio_lock: _try(sd.stop)
	if reset_anim and not closing: trigger_anim("[E1]")
_tts_gen_thread, _tts_play_thread = threading.Thread(target=tts_gen_worker, daemon=True), threading.Thread(target=tts_play_worker, daemon=True)
_tts_gen_thread.start(); _tts_play_thread.start()

class UiBridge(QObject):
	log_sig = pyqtSignal(str, int)
	in_sig = pyqtSignal(str)
	send_sig = pyqtSignal(str)
	mic_sig = pyqtSignal(str, bool)
	live_sig = pyqtSignal(bool)
	status_sig = pyqtSignal(str, str)
	ati_sched_sig = pyqtSignal()
	ati_stop_sig = pyqtSignal()
	gui_sig = pyqtSignal(str)
ui_bridge = UiBridge()

#### 2D LIVE2D & 3D VRM WINDOWS (GLFW + OpenGL) ####

class _GlfwWinMixin:
	def _create_glfw_window(self, width, height, title, gl33=False, raise_on_fail=False):
		if not glfw.init():
			if raise_on_fail: raise RuntimeError("Failed to initialize GLFW")
			return None
		glfw.default_window_hints()
		for k, v in ((glfw.DECORATED, glfw.FALSE), (glfw.TRANSPARENT_FRAMEBUFFER, glfw.TRUE), (glfw.FLOATING, glfw.TRUE),
					 (glfw.MOUSE_PASSTHROUGH, glfw.TRUE), (glfw.SAMPLES, 0), (glfw.RESIZABLE, glfw.FALSE), (glfw.VISIBLE, glfw.TRUE)):
			glfw.window_hint(k, v)
		if gl33:
			glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3); glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
			glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
		win = glfw.create_window(width, height, title, None, None)
		if not win:
			if raise_on_fail: raise RuntimeError("Failed to create GLFW window")
			glfw.terminate(); return None
		def keep_no_taskbar(w, focused):
			hwnd = glfw.get_win32_window(w)
			style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
			ns = (style | win32con.WS_EX_PALETTEWINDOW) & ~win32con.WS_EX_APPWINDOW
			if style != ns: win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, ns)
		self._keep_no_taskbar = keep_no_taskbar
		glfw.set_window_focus_callback(win, keep_no_taskbar)
		glfw.make_context_current(win); glfw.restore_window(win)
		hwnd = glfw.get_win32_window(win)
		win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | win32con.WS_EX_PALETTEWINDOW)
		win32gui.SetWindowPos(hwnd, 0, 0, 0, 0, 0, win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOZORDER | win32con.SWP_FRAMECHANGED)
		glfw.hide_window(win); glfw.show_window(win)
		if gl33: glfw.make_context_current(win)
		ico = "Data/IMG/I3.ico" if os.path.exists("Data/IMG/I3.ico") else ("Data/IMG/I1.ico" if os.path.exists("Data/IMG/I1.ico") else None)
		if ico:
			base = Image.open(ico).convert("RGBA")
			icons = [base.resize((s, s), Image.Resampling.LANCZOS) for s in (16, 24, 32, 48, 64, 128, 256)]
			glfw.set_window_icon(win, len(icons), icons)
		glfw.swap_interval(0)
		return win
	def _place_bottom_right(self, win, dx, dy):
		try:
			vm = glfw.get_video_mode(glfw.get_primary_monitor())
			if vm is not None: glfw.set_window_pos(win, vm.size.width - dx, vm.size.height - dy)
		except Exception: pass
	def _advance_speaking(self, dt, cycle_sec):
		self._speaking_phase = (self._speaking_phase + dt * (2.0 * math.pi / cycle_sec)) % (2.0 * math.pi)
		self._speaking_blend = min(1.0, self._speaking_blend + dt * 24.0)
		return 0.5 * (1.0 - math.cos(self._speaking_phase)), self._speaking_blend

class L2DWin(_GlfwWinMixin):
	def init_window(self, width, height, title): return self._create_glfw_window(width, height, title)
	def _drag_window_to(self, gx, gy):
		sx, sy = self._win_drag_cursor_start; wx, wy = self._win_drag_win_start
		glfw.set_window_pos(self.window, int(wx + (gx - sx)), int(wy + (gy - sy)))
	def _drag_model_to(self, gx, gy):
		dx, dy = gx - self.last_mouse_pos[0], self.last_mouse_pos[1] - gy
		if dx or dy: self.ofs[0] += dx; self.ofs[1] += dy; self.model.SetOffset(self.ofs[0] / 250.0, self.ofs[1] / 312.5)
		self.last_mouse_pos = (gx, gy)
	def cursor_pos_callback(self, window, xpos, ypos):
		if not (self.is_moving_window or self.is_moving_model): return
		try:
			gx, gy = win32api.GetCursorPos()
			self._drag_window_to(gx, gy) if self.is_moving_window else self._drag_model_to(gx, gy)
		except Exception: pass
	def mouse_button_callback(self, window, button, action, mods):
		xpos, ypos = glfw.get_cursor_pos(window)
		if button == glfw.MOUSE_BUTTON_RIGHT:
			if action == glfw.PRESS and not self.lock:
				self.is_moving_model = True
				try: self.last_mouse_pos = win32api.GetCursorPos()
				except Exception: self.last_mouse_pos = (xpos, ypos)
			elif action == glfw.RELEASE: self.is_moving_model = False
		elif button == glfw.MOUSE_BUTTON_LEFT:
			if action == glfw.PRESS:
				self.is_moving_window = True
				try: self._win_drag_cursor_start, self._win_drag_win_start = win32api.GetCursorPos(), glfw.get_window_pos(window)
				except Exception: self._win_drag_cursor_start = self._win_drag_win_start = (0, 0)
			elif action == glfw.RELEASE: self.is_moving_window = False
		elif button == glfw.MOUSE_BUTTON_MIDDLE:
			if action == glfw.PRESS and self.model.HitPart(xpos, ypos, False): self.lock = not self.lock
			elif action == glfw.RELEASE: self.is_moving_window = False
	def scroll_callback(self, window, xoffset, yoffset):
		if not self.lock:
			if yoffset > 0 and self.model_scale < 1.99: self.model_scale += 0.125; self.model.SetScale(self.model_scale)
			elif yoffset < 0 and self.model_scale > 0.375: self.model_scale -= 0.125; self.model.SetScale(self.model_scale)
	def reposition_model(self):
		self.model_scale = 1; self.model.SetScale(1); self.ofs = [0, 0]; self.model.SetOffset(0, 0); self.lock = True
	def key_callback(self, window, key, scancode, action, mods):
		if key == glfw.KEY_ESCAPE and action == glfw.PRESS: self.reposition_model()
	def _load_model_metadata(self, json_path):
		exprs, motions, mouth_safe, motion_counts = set(), set(), {}, {}
		try:
			with open(json_path, "r", encoding="utf-8") as mf: refs = json.load(mf).get("FileReferences", {})
			exprs = {e.get("Name") for e in refs.get("Expressions", []) if e.get("Name")}
			mdir = os.path.dirname(json_path)
			for grp, items in refs.get("Motions", {}).items():
				if not items: continue
				motions.add(grp); motion_counts[grp] = len(items); safe = []
				for idx, item in enumerate(items):
					rel = item.get("File", ""); mp = os.path.join(mdir, rel) if rel else ""; has_m = False
					if mp and os.path.exists(mp):
						try:
							with open(mp, "r", encoding="utf-8") as mtf:
								has_m = any(str(c.get("Id", "")).startswith("ParamMouth") for c in json.load(mtf).get("Curves", []))
						except Exception: pass
					if not has_m: safe.append(idx)
				mouth_safe[grp] = safe
		except Exception: pass
		self.valid_expressions, self.valid_motions, self.mouth_safe_motions, self.motion_counts = exprs, motions, mouth_safe, motion_counts
	def _resolve_mouth_setter(self, model):
		for name, w in (("SetSaveParamById", True), ("SetParamById", False), ("SetParameterValue", True), ("SetParamFloat", False)):
			fn = getattr(model, name, None)
			if fn is not None: return (fn, w)
		return None
	def _reset_mouth_state(self):
		self._speaking_mouth_active = False
		self._speaking_phase = self._speaking_blend = self._mouth_y = self._mouth_form = self._mouth_target_y = self._mouth_target_form = 0.0
		self._last_mouth_t = time.monotonic()
	def switch_model(self, json_path):
		if not os.path.exists(json_path): print("Model file not found:", json_path); return False
		self._pending_model_path = json_path; return True
	def _apply_model_switch(self, json_path):
		self._reset_mouth_state(); self._active_motion_locks_mouth = False; _drain_queue(live2d_cmd_queue)
		glfw.make_context_current(self.window)
		if self.model is not None:
			_try(self.model.StopAllMotions); self.model = None; gc.collect()
		m = live2d.Model(); m.LoadModelJson(json_path); m.Resize(500, 625); m.ResetAllParameters()
		self._load_model_metadata(json_path)
		if not self.valid_motions or "idle" in self.valid_motions:
			m.StartMotion("idle", 0, 1); self._active_motion_locks_mouth = 0 not in self.mouth_safe_motions.get("idle", [0])
		m.SetAutoBlink(True); m.SetAutoBreath(True); m.SetScale(self.model_scale)
		m.SetOffset(self.ofs[0] / 250.0, self.ofs[1] / 312.5); m.Update()
		self.model, self._mouth_setter, self.current_model_path = m, self._resolve_mouth_setter(m), json_path
	def __init__(self, model_path=None):
		self.window = self.init_window(500, 625, "Somalyvia")
		if not self.window: sys.exit(1)
		live2d.init(); live2d.enableLog(False); live2d.glInit()
		init_path = model_path or MDL_PATHS[0]
		self.model = live2d.Model(); self.model.LoadModelJson(init_path)
		self.current_model_path, self._pending_model_path = init_path, None
		self._load_model_metadata(init_path); self._mouth_setter = self._resolve_mouth_setter(self.model); self._reset_mouth_state()
		self._active_motion_locks_mouth = 0 not in self.mouth_safe_motions.get("idle", [0])
		self.model_scale, self.lock, self.is_moving_window, self.is_moving_model, self.terminated = 1, True, False, False, False
		self.last_mouse_pos = self._win_drag_cursor_start = self._win_drag_win_start = (0, 0)
		self.ofs, self.cursor_x_global, self.cursor_y_global = [0, 0], 0, 0
		self.model.Resize(500, 625)
		glfw.set_key_callback(self.window, self.key_callback); glfw.set_cursor_pos_callback(self.window, self.cursor_pos_callback)
		glfw.set_mouse_button_callback(self.window, self.mouse_button_callback); glfw.set_scroll_callback(self.window, self.scroll_callback)
		self.model.ResetAllParameters(); self.model.SetAutoBlink(True); self.model.SetAutoBreath(True)
		self.model.StartMotion("idle", 0, 1); self.model.Update()
		self._place_bottom_right(self.window, 430, 662)
	def _set_mouth_safe(self, y, form):
		if self.model is None or self._mouth_setter is None: return
		fn, weighted = self._mouth_setter; y, form = float(y), float(form)
		if weighted: fn("ParamMouthOpenY", y, 1.0); fn("ParamMouthForm", form, 1.0)
		else: fn("ParamMouthOpenY", y); fn("ParamMouthForm", form)
	def _start_safe_motion(self, group, priority, index=None):
		if self.valid_motions and group not in self.valid_motions: return
		if self._speaking_mouth_active:
			safe = self.mouth_safe_motions.get(group)
			if index is not None:
				if safe is not None and index not in safe:
					if safe: index = random.choice(safe)
					else:
						sn_safe = self.mouth_safe_motions.get("SN", [])
						if not sn_safe: return
						group, index = "SN", random.choice(sn_safe)
				self.model.StartMotion(group, index, priority)
				self._active_motion_locks_mouth = index not in self.mouth_safe_motions.get(group, [index])
			elif safe:
				self.model.StartMotion(group, random.choice(safe), priority); self._active_motion_locks_mouth = False
			elif group in self.mouth_safe_motions:
				sn_safe = self.mouth_safe_motions.get("SN", [])
				if sn_safe: self.model.StartMotion("SN", random.choice(sn_safe), priority); self._active_motion_locks_mouth = False
		elif index is not None:
			self.model.StartMotion(group, index, priority); self._active_motion_locks_mouth = index not in self.mouth_safe_motions.get(group, [index])
		else:
			cnt = self.motion_counts.get(group, 0)
			if cnt > 0:
				idx = random.randrange(cnt); self.model.StartMotion(group, idx, priority)
				self._active_motion_locks_mouth = idx not in self.mouth_safe_motions.get(group, [idx])
			else: self.model.StartRandomMotion(group, priority); self._active_motion_locks_mouth = False
	def _process_live2d_commands(self):
		if self.model is None: return
		now = time.monotonic(); dt = max(0.001, min(0.05, now - self._last_mouth_t)); self._last_mouth_t = now
		pending_expr, other_cmds = None, []
		while not live2d_cmd_queue.empty():
			try: cmd, args = live2d_cmd_queue.get_nowait()
			except queue.Empty: break
			if cmd == "speaking_mouth":
				was = self._speaking_mouth_active; self._speaking_mouth_active = bool(args)
				if self._speaking_mouth_active and not was:
					self._speaking_phase = self._speaking_blend = 0.0
					if self._active_motion_locks_mouth: _try(self.model.StopAllMotions); self._active_motion_locks_mouth = False
				elif not self._speaking_mouth_active and was: self._mouth_target_y = self._mouth_target_form = 0.0
			elif cmd == "mouth":
				if isinstance(args, (tuple, list)) and len(args) >= 2: self._mouth_target_y, self._mouth_target_form = float(args[0]), float(args[1])
				else: self._mouth_target_y = self._mouth_target_form = float(args)
			elif cmd == "expr": pending_expr = args
			else: other_cmds.append((cmd, args))
		if self._speaking_mouth_active:
			val, w = self._advance_speaking(dt, _SPEAKING_MOUTH_CYCLE_SEC); self._mouth_target_y = self._mouth_target_form = val
			self._mouth_y += (val - self._mouth_y) * w; self._mouth_form += (val - self._mouth_form) * w
		else:
			a = 1.0 - math.exp(-dt * 32.0)
			self._mouth_y += (self._mouth_target_y - self._mouth_y) * a; self._mouth_form += (self._mouth_target_form - self._mouth_form) * a
			if abs(self._mouth_target_y - self._mouth_y) < 0.002: self._mouth_y = self._mouth_target_y
			if abs(self._mouth_target_form - self._mouth_form) < 0.002: self._mouth_form = self._mouth_target_form
		for cmd, args in other_cmds:
			try:
				if cmd == "motion": self._start_safe_motion(args[0], args[2], args[1])
				elif cmd == "rand_motion": self._start_safe_motion(args[0], args[1])
				elif cmd == "stop_motions": self.model.StopAllMotions(); self._active_motion_locks_mouth = False
			except Exception as e: print(f"Live2D command error ({cmd}, {args}):", e)
		if pending_expr is not None and (not self.valid_expressions or pending_expr in self.valid_expressions):
			try: self.model.SetExpression(pending_expr)
			except Exception as e: print(f"Live2D expr error ({pending_expr}):", e)
		try: self._set_mouth_safe(self._mouth_y, self._mouth_form)
		except Exception as e: print("Live2D mouth param error:", e)
	def step(self):
		if self.terminated: return False
		if glfw.window_should_close(self.window): self.cleanup(terminate_glfw=False); return False
		glfw.make_context_current(self.window)
		if self._pending_model_path is not None:
			p = self._pending_model_path; self._pending_model_path = None
			try: self._apply_model_switch(p)
			except Exception as e: print("Model switch error:", e)
		if self.model is None: return True
		self._process_live2d_commands(); self._poll_cursor(); glfw.poll_events()
		GL.glClearColor(0.0, 0.0, 0.0, 0.0); GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
		try: self.model.Update(); self.model.Draw()
		except Exception: pass
		glfw.swap_buffers(self.window); return True
	def cleanup(self, terminate_glfw=True):
		if self.terminated: return
		self.terminated = True; win = getattr(self, "window", None)
		if win: _try(glfw.make_context_current, win)
		if getattr(self, "model", None) is not None:
			_try(self.model.StopAllMotions); self.model = self._mouth_setter = None; gc.collect()
		_try(live2d.dispose)
		if win: _try(glfw.make_context_current, None); _try(glfw.destroy_window, win); self.window = None
		if terminate_glfw: _try(glfw.terminate)
	def _poll_cursor(self):
		try: gx, gy = win32api.GetCursorPos()
		except Exception: return
		if self.is_moving_window:
			if not (win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000): self.is_moving_window = False
			else: self._drag_window_to(gx, gy); return
		if self.is_moving_model:
			if not (win32api.GetAsyncKeyState(win32con.VK_RBUTTON) & 0x8000): self.is_moving_model = False
			else: self._drag_model_to(gx, gy); return
		if gx == self.cursor_x_global and gy == self.cursor_y_global: return
		self.cursor_x_global, self.cursor_y_global = gx, gy
		xpos, ypos = glfw.get_cursor_pos(self.window); self.model.Drag(xpos, ypos)
		wx, wy = glfw.get_window_pos(self.window); ww, wh = glfw.get_window_size(self.window)
		if wx <= gx < wx + ww and wy <= gy < wy + wh:
			hit = self.model.HitPart(xpos, ypos, False)
			glfw.set_window_attrib(self.window, glfw.MOUSE_PASSTHROUGH, glfw.TRUE if (not hit or (hit[0] == "PartHitbox" and len(hit) == 1)) else glfw.FALSE)
VERTEX_SHADER = """
#version 330 core
layout(location = 0) in vec3 in_position;
layout(location = 1) in vec3 in_normal;
layout(location = 2) in vec2 in_uv;
layout(location = 3) in uvec4 in_joints;
layout(location = 4) in vec4 in_weights;
layout(location = 5) in vec3 in_morph_mouth;
layout(location = 6) in vec3 in_morph_blink;
uniform mat4 u_mvp, u_model, u_node_mat;
uniform samplerBuffer u_bone_tex;
uniform sampler2D u_bone_tex_2d;
uniform int u_num_bones, u_has_skin, u_use_bone_tex_2d, u_is_outline;
uniform float u_mouth_weight, u_blink_weight, u_outline_width;
out vec3 v_normal;
out vec2 v_uv;
mat4 get_bone_matrix(uint idx) {
	int i = int(idx);
	if (i < 0 || i >= u_num_bones) return mat4(1.0);
	if (u_use_bone_tex_2d == 1) {
		return mat4(texelFetch(u_bone_tex_2d, ivec2(0, i), 0), texelFetch(u_bone_tex_2d, ivec2(1, i), 0),
					texelFetch(u_bone_tex_2d, ivec2(2, i), 0), texelFetch(u_bone_tex_2d, ivec2(3, i), 0));
	}
	int b = i * 4;
	return mat4(texelFetch(u_bone_tex, b), texelFetch(u_bone_tex, b + 1),
				texelFetch(u_bone_tex, b + 2), texelFetch(u_bone_tex, b + 3));
}
void main() {
	vec3 extrude = (u_is_outline == 1) ? normalize(in_normal) * u_outline_width : vec3(0.0);
	vec4 pos = vec4(in_position + in_morph_mouth * u_mouth_weight + in_morph_blink * u_blink_weight + extrude, 1.0);
	vec3 norm = in_normal;
	if (u_has_skin == 1) {
		if (dot(in_weights, vec4(1.0)) > 1e-4) {
			mat4 sm = in_weights.x * get_bone_matrix(in_joints.x) + in_weights.y * get_bone_matrix(in_joints.y)
					+ in_weights.z * get_bone_matrix(in_joints.z) + in_weights.w * get_bone_matrix(in_joints.w);
			pos = sm * pos;
			norm = mat3(sm) * norm;
		}
	} else {
		pos = u_node_mat * pos;
		norm = mat3(u_node_mat) * norm;
	}
	gl_Position = u_mvp * pos;
	v_normal = mat3(u_model) * norm;
	v_uv = in_uv;
}
"""
FRAGMENT_SHADER = """
#version 330 core
in vec3 v_normal;
in vec2 v_uv;
uniform sampler2D u_tex;
uniform int u_has_tex, u_alpha_mode, u_is_outline;
uniform vec4 u_base_color;
uniform float u_alpha_cutoff;
out vec4 f_color;
void main() {
	vec4 albedo = ((u_has_tex == 1) ? texture(u_tex, v_uv) : vec4(1.0)) * u_base_color;
	if (u_alpha_mode == 0) albedo.a = 1.0;
	else if (u_alpha_mode == 1) { if (albedo.a < u_alpha_cutoff) discard; albedo.a = 1.0; }
	else if (albedo.a < 0.01) discard;
	if (u_is_outline == 1) {
		f_color = vec4(albedo.rgb * vec3(0.22, 0.14, 0.32), albedo.a);
		return;
	}
	float ln = length(v_normal);
	vec3 n = (ln > 1e-5) ? (v_normal / ln) : vec3(0.0, 0.0, 1.0);
	float ndl = dot(n, normalize(vec3(0.4, 0.8, 1.0)));
	float toon = smoothstep(-0.1, 0.2, ndl);
	vec3 shadow_tint = vec3(0.58, 0.42, 0.78);
	vec3 lit_color = albedo.rgb * mix(shadow_tint, vec3(1.0), toon);
	float rim = pow(1.0 - max(dot(n, vec3(0.0, 0.0, 1.0)), 0.0), 4.0) * smoothstep(-0.2, 0.4, ndl);
	vec3 final_rgb = lit_color + vec3(0.32, 0.14, 0.52) * rim * 0.25;
	f_color = vec4(final_rgb, albedo.a);
}
"""
#uniform float u_spec_strength;
#// ... inside main():
#vec3 light_dir = normalize(vec3(0.4, 0.8, 1.0));
#vec3 half_vec = normalize(light_dir + vec3(0.0, 0.0, 1.0));
#float spec = smoothstep(0.95, 0.98, max(dot(n, half_vec), 0.0)) * toon * u_spec_strength;
#vec3 final_rgb = lit_color + vec3(0.35, 0.28, 0.45) * spec + vec3(0.32, 0.14, 0.52) * rim * 0.25;

class POINT(ctypes.Structure): _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
_QID = np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)
def _qnorm(q): n = float(np.linalg.norm(q)); return (q / n).astype(np.float32) if n >= 1e-6 else _QID.copy()
def _qmul(a, b):
	x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
	return np.array([w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2, w1*w2-x1*x2-y1*y2-z1*z2], dtype=np.float32)
def _qconj(q): return np.array([-q[0], -q[1], -q[2], q[3]], dtype=np.float32)
def _qrot(q, v): return _qmul(_qmul(q, np.array([v[0], v[1], v[2], 0.0], dtype=np.float32)), _qconj(q))[:3]
def _qeuler(yaw, pitch, roll=0.0):
	cy, sy = math.cos(yaw * 0.5), math.sin(yaw * 0.5); cp, sp = math.cos(pitch * 0.5), math.sin(pitch * 0.5); cr, sr = math.cos(roll * 0.5), math.sin(roll * 0.5)
	return np.array([cy*sp*cr+sy*cp*sr, sy*cp*cr-cy*sp*sr, cy*cp*sr-sy*sp*cr, cy*cp*cr+sy*sp*sr], dtype=np.float32)
def _qslerp(q0, q1, t):
	q0, q1 = _qnorm(q0), _qnorm(q1); dot = float(np.dot(q0, q1))
	if dot < 0.0: q1, dot = -q1, -dot
	if dot > 0.9995: return _qnorm(q0 + t * (q1 - q0))
	th0 = np.arccos(np.clip(dot, -1.0, 1.0)); s0 = np.sin(th0); th = th0 * t
	return _qnorm((np.cos(th) - dot * np.sin(th) / s0) * q0 + (np.sin(th) / s0) * q1)
def _mat3_to_quat(R):
	tr = float(np.trace(R))
	if tr > 0.0: s = math.sqrt(tr+1.0)*2.0; q = [(R[2,1]-R[1,2])/s, (R[0,2]-R[2,0])/s, (R[1,0]-R[0,1])/s, 0.25*s]
	elif R[0,0] > R[1,1] and R[0,0] > R[2,2]: s = math.sqrt(max(1e-12, 1.0+R[0,0]-R[1,1]-R[2,2]))*2.0; q = [0.25*s, (R[0,1]+R[1,0])/s, (R[0,2]+R[2,0])/s, (R[2,1]-R[1,2])/s]
	elif R[1,1] > R[2,2]: s = math.sqrt(max(1e-12, 1.0+R[1,1]-R[0,0]-R[2,2]))*2.0; q = [(R[0,1]+R[1,0])/s, 0.25*s, (R[1,2]+R[2,1])/s, (R[0,2]-R[2,0])/s]
	else: s = math.sqrt(max(1e-12, 1.0+R[2,2]-R[0,0]-R[1,1]))*2.0; q = [(R[0,2]+R[2,0])/s, (R[1,2]+R[2,1])/s, 0.25*s, (R[1,0]-R[0,1])/s]
	return _qnorm(np.array(q, dtype=np.float32))
def _trs_to_mat4(t, q, s):
	x, y, z, w = q; xx, yy, zz, xy, xz, yz, wx, wy, wz = x*x, y*y, z*z, x*y, x*z, y*z, w*x, w*y, w*z; sx, sy, sz = s
	return np.array([[(1.0-2.0*(yy+zz))*sx, 2.0*(xy-wz)*sy, 2.0*(xz+wy)*sz, t[0]], [2.0*(xy+wz)*sx, (1.0-2.0*(xx+zz))*sy, 2.0*(yz-wx)*sz, t[1]],
					 [2.0*(xz-wy)*sx, 2.0*(yz+wx)*sz, (1.0-2.0*(xx+yy))*sz, t[2]], [0.0, 0.0, 0.0, 1.0]], dtype=np.float32)
def _node_trs(node):
	if "matrix" in node:
		m = np.array(node["matrix"], dtype=np.float32).reshape((4, 4)).T; M = m[:3, :3]; s = np.linalg.norm(M, axis=0).astype(np.float32)
		if np.linalg.det(M) < 0: s[0] = -s[0]
		R = np.column_stack([M[:, i] / s[i] if abs(s[i]) > 1e-6 else np.eye(3, dtype=np.float32)[:, i] for i in range(3)])
		return m[:3, 3].copy(), _mat3_to_quat(R), s
	return (np.array(node.get("translation", [0.0, 0.0, 0.0]), dtype=np.float32),
			_qnorm(np.array(node.get("rotation", [0.0, 0.0, 0.0, 1.0]), dtype=np.float32)),
			np.array(node.get("scale", [1.0, 1.0, 1.0]), dtype=np.float32))
def _read_glb(filepath):
	with open(filepath, "rb") as f:
		hdr = f.read(12)
		if len(hdr) < 12 or struct.unpack("<III", hdr)[0] != 0x46546C67: raise ValueError(f"Invalid GLB/VRM: {filepath}")
		data, blob = None, b""
		while len(ch := f.read(8)) == 8:
			clen, ctype = struct.unpack("<II", ch); cbytes = f.read(clen)
			if ctype == 0x4E4F534A: data = json.loads(cbytes.decode("utf-8"))
			elif ctype == 0x004E4942: blob = cbytes
	if data is None: raise ValueError(f"Missing JSON chunk: {filepath}")
	return data, blob
def _accessor_data(gltf, blob, acc_idx):
	acc = gltf["accessors"][acc_idx]; count = acc["count"]
	cmap = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
	tcnt = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
	ctype, dtype, comps = acc["componentType"], cmap[acc["componentType"]], tcnt[acc["type"]]
	def read_bv(bv_i, boff, n, dt, cp):
		bv = gltf["bufferViews"][bv_i]; off = bv.get("byteOffset", 0) + boff; isz = np.dtype(dt).itemsize * cp; st = bv.get("byteStride", isz)
		if st == isz: return np.frombuffer(blob, dtype=dt, count=n * cp, offset=off).reshape((n, cp)).copy()
		arr = np.empty((n, cp), dtype=dt)
		for i in range(n): arr[i] = np.frombuffer(blob, dtype=dt, count=cp, offset=off + i * st)
		return arr
	out = read_bv(acc["bufferView"], acc.get("byteOffset", 0), count, dtype, comps) if "bufferView" in acc else np.zeros((count, comps), dtype=dtype)
	if "sparse" in acc and acc["sparse"]["count"] > 0:
		sp = acc["sparse"]
		idx = read_bv(sp["indices"]["bufferView"], sp["indices"].get("byteOffset", 0), sp["count"], cmap[sp["indices"]["componentType"]], 1).ravel()
		out[idx] = read_bv(sp["values"]["bufferView"], sp["values"].get("byteOffset", 0), sp["count"], dtype, comps)
	if acc.get("normalized", False) and ctype in (5120, 5121, 5122, 5123):
		out = out.astype(np.float32) / {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}[ctype]
		if ctype in (5120, 5122): out = np.maximum(out, -1.0)
	if acc["type"] == "MAT4": return out.reshape((count, 4, 4)).transpose(0, 2, 1).copy()
	return out if comps > 1 else out.ravel()
def _bone_map(gltf):
	exts = gltf.get("extensions", {})
	for key in ("VRMC_vrm_animation", "VRMC_vrm"):
		if key in exts: return {k: v["node"] for k, v in exts[key].get("humanoid", {}).get("humanBones", {}).items() if "node" in v}
	if "VRM" in exts: return {e["bone"]: e["node"] for e in exts["VRM"].get("humanoid", {}).get("humanBones", []) if "bone" in e and "node" in e}
	return {}

class VRMWIN(_GlfwWinMixin):
	VRMAL = {"M": ["LookAround.vrma", "Relax.vrma","Point.vrma","Show.vrma"], "F": ["Blush.vrma"], "A": ["Surprised.vrma", "Angry.vrma"],
			 "L": ["Sleepy.vrma", "Sad.vrma"], "S": ["Wave.vrma"], "SN": ["Goodbye.vrma","SitGreet.vrma","Jump.vrma", "Peace.vrma","Spin.vrma"], "idle": ["Idle.vrma"]}
	_SPEAKING_CYCLE_SEC, _DEFAULT_ZOOM, _DEFAULT_YAW_OFFSET, _DEFAULT_PAN_Y = 0.22, 3.5, math.radians(-10), 0.20
	def __init__(self, vrm_path=None, anim_path=None, cmd_queue=None):
		base_dir = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
		self._base_dir = base_dir
		cli_vrm = sys.argv[1] if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]) else None
		cli_anim = sys.argv[2] if len(sys.argv) > 2 and os.path.exists(sys.argv[2]) else None
		self.vrm_path = self.current_model_path = vrm_path or cli_vrm or os.path.join(base_dir, VRM_FILENAME)
		self._pending_model_path, self._explicit_anim_path = None, anim_path or cli_anim
		self.anim_paths = self._named_anims(base_dir, self.vrm_path, self._explicit_anim_path)
		self.window = self.shader = None
		self.draw_calls, self.uniforms, self.bone_buf, self.bone_tex, self._use_bone_tex_2d = [], {}, 0, 0, False
		self._vaos, self._vbos, self._textures = [], [], []
		self.cmd_queue = cmd_queue if cmd_queue is not None else queue.Queue()
		self.terminated = self.closing = self._speaking_mouth_active = self.is_vrm0 = self.auto_cycle = False
		self.anim_enabled, self._passthrough = True, True
		self._speaking_phase = self._speaking_blend = self._mouth_target = self.mouth_weight = self.cur_yaw = self.cur_pitch = 0.0
		self._last_cursor_global = (None, None)
		self.clips, self.clip_idx, self.clip_elapsed, self.blend_duration, self.blend_time, self.prev_pose = [], 0, 0.0, 0.35, 0.0, None
		self.start_time = self.prev_time = 0.0
		self.state = {
			"yaw": 0.0, "zoom": self._DEFAULT_ZOOM, "rotating": False, "moving_win": False, "moving_model": False,
			"pan_x": 0.0, "pan_y": self._DEFAULT_PAN_Y, "pan_last": (0, 0), "last_x": 0.0,
			"win_drag_cursor_start": (0, 0), "win_drag_win_start": (0, 0), "drag_start_x": 0.0, "drag_start_y": 0.0,
			"yaw_sign": 1.0, "pitch_sign": -1.0, "manual_talking": False,
		}
	def switch_model(self, vrm_path):
		if not os.path.exists(vrm_path): print("VRM file not found:", vrm_path); return False
		self._pending_model_path = vrm_path; return True
	def reposition_model(self):
		self.state["yaw"] = (math.pi if self.is_vrm0 else 0.0) + self._DEFAULT_YAW_OFFSET
		self.state["zoom"], self.state["pan_x"], self.state["pan_y"] = self._DEFAULT_ZOOM, 0.0, self._DEFAULT_PAN_Y
	def play_clip_by_name(self, filename):
		target = filename.lower()
		for i, c in enumerate(self.clips):
			cn = c["name"].lower()
			if cn == target or cn.startswith(target + "#"):
				if i == self.clip_idx and target.startswith("idle.vrma"):
					return True	 # Don't restart Idle if it's already smoothly looping
				self._switch_clip(i)
				return True
		return False
	def init_window(self, width=500, height=725, title="Somalyvia"):
		if not os.path.exists(self.vrm_path): raise FileNotFoundError(f"VRM model not found: {self.vrm_path}")
		self.terminated = self.closing = False; self._passthrough = True
		self.window = self._create_glfw_window(width, height, title, gl33=True, raise_on_fail=True)
		try:
			while GL.glGetError() != GL.GL_NO_ERROR: pass
		except Exception: pass
		GL.glEnable(GL.GL_DEPTH_TEST); GL.glEnable(GL.GL_BLEND)
		GL.glBlendFuncSeparate(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA, GL.GL_ONE, GL.GL_ONE_MINUS_SRC_ALPHA)
		self.shader = compileProgram(compileShader(VERTEX_SHADER, GL.GL_VERTEX_SHADER), compileShader(FRAGMENT_SHADER, GL.GL_FRAGMENT_SHADER))
		self.bone_buf, self.bone_tex, self._use_bone_tex_2d = int(GL.glGenBuffers(1)), int(GL.glGenTextures(1)), False
		try:
			GL.glBindBuffer(GL.GL_TEXTURE_BUFFER, self.bone_buf); GL.glBufferData(GL.GL_TEXTURE_BUFFER, 64, None, GL.GL_DYNAMIC_DRAW)
			GL.glActiveTexture(GL.GL_TEXTURE1); GL.glBindTexture(GL.GL_TEXTURE_BUFFER, self.bone_tex)
			GL.glTexBuffer(GL.GL_TEXTURE_BUFFER, GL.GL_RGBA32F, self.bone_buf)
			GL.glBindTexture(GL.GL_TEXTURE_BUFFER, 0); GL.glBindBuffer(GL.GL_TEXTURE_BUFFER, 0); GL.glActiveTexture(GL.GL_TEXTURE0)
		except Exception:
			try:
				while GL.glGetError() != GL.GL_NO_ERROR: pass
			except Exception: pass
			_try(GL.glBindBuffer, GL.GL_TEXTURE_BUFFER, 0)
			_try(GL.glDeleteTextures, 1, np.array([self.bone_tex], dtype=np.uint32))
			self.bone_tex, self._use_bone_tex_2d = int(GL.glGenTextures(1)), True
			GL.glActiveTexture(GL.GL_TEXTURE2); GL.glBindTexture(GL.GL_TEXTURE_2D, self.bone_tex)
			for p, v in ((GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST), (GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST),
						 (GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE), (GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)):
				GL.glTexParameteri(GL.GL_TEXTURE_2D, p, v)
			GL.glBindTexture(GL.GL_TEXTURE_2D, 0); GL.glActiveTexture(GL.GL_TEXTURE0)
		u_names = ("u_mvp", "u_model", "u_node_mat", "u_bone_tex", "u_bone_tex_2d", "u_num_bones",
				   "u_has_skin", "u_use_bone_tex_2d", "u_mouth_weight", "u_blink_weight",
				   "u_tex", "u_has_tex", "u_base_color", "u_alpha_mode", "u_alpha_cutoff",
				   "u_is_outline", "u_outline_width")
		self.uniforms = {n: GL.glGetUniformLocation(self.shader, n) for n in u_names}
		self._load_vrm(self.vrm_path); self.current_model_path = self.vrm_path
		self.state["yaw"] = (math.pi if self.is_vrm0 else 0.0) + self._DEFAULT_YAW_OFFSET
		self.state["pitch_sign"] = 1.0 if self.is_vrm0 else -1.0
		glfw.set_mouse_button_callback(self.window, self._mouse_button_cb); glfw.set_cursor_pos_callback(self.window, self._cursor_pos_cb)
		glfw.set_scroll_callback(self.window, self._scroll_cb); glfw.set_key_callback(self.window, self._key_cb)
		self._place_bottom_right(self.window, 430, 732)
		self.start_time = self.prev_time = time.time()
		return self
	def step(self):
		if self.terminated or not self.window: return False
		if glfw.window_should_close(self.window): self.cleanup(terminate_glfw=False); return False
		glfw.make_context_current(self.window)
		if self._pending_model_path is not None:
			p = self._pending_model_path; self._pending_model_path = None
			try: self._apply_model_switch(p)
			except Exception as e: print("VRM switch error:", e)
		self._poll_cursor(); glfw.poll_events()
		w, h = glfw.get_framebuffer_size(self.window)
		if w == 0 or h == 0: return True
		now = time.time(); dt = max(0.001, min(0.05, now - self.prev_time)); self.prev_time = now; elapsed = now - self.start_time
		self._process_commands(dt, elapsed)
		bp = elapsed % 3.8
		blink_w = math.sin((bp / 0.14) * math.pi) if bp < 0.14 else 0.0
		mx, my = self._get_mouse_norm()
		skin_mats, global_mats = self._update_pose(dt, self.state["yaw_sign"] * mx * 0.55, self.state["pitch_sign"] * my * 0.40)
		skin_tbos = [np.ascontiguousarray(m.transpose(0, 2, 1), dtype=np.float32) for m in skin_mats]
		GL.glViewport(0, 0, w, h); GL.glClearColor(0.0, 0.0, 0.0, 0.0)
		GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT); GL.glUseProgram(self.shader)
		c, s = math.cos(self.state["yaw"]), math.sin(self.state["yaw"]); px, py = self.state["pan_x"], self.state["pan_y"]
		model = np.array([[c, 0, s, px], [0, 1, 0, py], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=np.float32)
		view = self._look_at(np.array([0.0, 1.25, self.state["zoom"]], dtype=np.float32), np.array([0.0, 1.15, 0.0], dtype=np.float32))
		proj = self._perspective(35.0, w / float(h), 0.05, 50.0)
		u = self.uniforms
		GL.glUniformMatrix4fv(u["u_mvp"], 1, GL.GL_TRUE, proj @ view @ model); GL.glUniformMatrix4fv(u["u_model"], 1, GL.GL_TRUE, model)
		GL.glUniform1f(u["u_mouth_weight"], self.mouth_weight); GL.glUniform1f(u["u_blink_weight"], blink_w)
		GL.glUniform1i(u["u_use_bone_tex_2d"], 1 if self._use_bone_tex_2d else 0)
		GL.glUniform1i(u["u_bone_tex"], 1); GL.glUniform1i(u["u_bone_tex_2d"], 2)
		last_skin = -2
		for vao, count, mode, has_idx, tex_id, color, a_mode, a_cut, dbl, s_idx, n_idx in self.draw_calls:
			GL.glDisable(GL.GL_CULL_FACE) if dbl else GL.glEnable(GL.GL_CULL_FACE)
			GL.glDepthMask(GL.GL_FALSE if a_mode == 2 else GL.GL_TRUE)
			GL.glUniform1i(u["u_alpha_mode"], a_mode); GL.glUniform1f(u["u_alpha_cutoff"], a_cut)
			if 0 <= s_idx < len(skin_tbos):
				GL.glUniform1i(u["u_has_skin"], 1)
				if s_idx != last_skin:
					cm = skin_tbos[s_idx]
					if self._use_bone_tex_2d:
						GL.glActiveTexture(GL.GL_TEXTURE2); GL.glBindTexture(GL.GL_TEXTURE_2D, self.bone_tex)
						GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA32F, 4, len(cm), 0, GL.GL_RGBA, GL.GL_FLOAT, cm)
					else:
						GL.glBindBuffer(GL.GL_TEXTURE_BUFFER, self.bone_buf); GL.glBufferData(GL.GL_TEXTURE_BUFFER, cm.nbytes, cm, GL.GL_DYNAMIC_DRAW)
						GL.glActiveTexture(GL.GL_TEXTURE1); GL.glBindTexture(GL.GL_TEXTURE_BUFFER, self.bone_tex)
						GL.glTexBuffer(GL.GL_TEXTURE_BUFFER, GL.GL_RGBA32F, self.bone_buf)
					GL.glUniform1i(u["u_num_bones"], len(cm)); last_skin = s_idx
			else:
				GL.glUniform1i(u["u_has_skin"], 0); GL.glUniformMatrix4fv(u["u_node_mat"], 1, GL.GL_TRUE, global_mats[n_idx])
			GL.glUniform4f(u["u_base_color"], *color)
			if tex_id:
				GL.glActiveTexture(GL.GL_TEXTURE0); GL.glBindTexture(GL.GL_TEXTURE_2D, tex_id)
				GL.glUniform1i(u["u_tex"], 0); GL.glUniform1i(u["u_has_tex"], 1)
			else: GL.glUniform1i(u["u_has_tex"], 0)
			GL.glBindVertexArray(vao)
			GL.glDrawElements(mode, count, GL.GL_UNSIGNED_INT, None) if has_idx else GL.glDrawArrays(mode, 0, count)
		GL.glDepthMask(GL.GL_TRUE); GL.glActiveTexture(GL.GL_TEXTURE0)
		self._update_passthrough(w, h); glfw.swap_buffers(self.window); return True
	def _free_vrm_gl_resources(self):
		for arr, fn in ((self._vaos, GL.glDeleteVertexArrays), (self._vbos, GL.glDeleteBuffers), (self._textures, GL.glDeleteTextures)):
			if arr: _try(fn, len(arr), np.array(arr, dtype=np.uint32)); arr.clear()
		self.draw_calls.clear()
	def _apply_model_switch(self, vrm_path):
		glfw.make_context_current(self.window)
		self._speaking_mouth_active = False
		self._speaking_phase = self._speaking_blend = self._mouth_target = self.mouth_weight = 0.0
		_drain_queue(self.cmd_queue); self._free_vrm_gl_resources()
		self.clips, self.clip_idx, self.clip_elapsed, self.blend_time, self.prev_pose = [], 0, 0.0, 0.0, None
		self.vrm_path = vrm_path; self.anim_paths = self._named_anims(self._base_dir, self.vrm_path, self._explicit_anim_path)
		self._load_vrm(self.vrm_path); self.current_model_path = self.vrm_path
		self.state["yaw"] = (math.pi if self.is_vrm0 else 0.0) + self._DEFAULT_YAW_OFFSET
		self.state["pitch_sign"] = 1.0 if self.is_vrm0 else -1.0
	def cleanup(self, terminate_glfw=True):
		if self.terminated: return
		self.terminated = self.closing = True
		try:
			if self.window:
				glfw.make_context_current(self.window); self._free_vrm_gl_resources()
				if self.bone_buf: GL.glDeleteBuffers(1, np.array([self.bone_buf], dtype=np.uint32)); self.bone_buf = 0
				if self.bone_tex: GL.glDeleteTextures(1, np.array([self.bone_tex], dtype=np.uint32)); self.bone_tex = 0
				if self.shader: GL.glDeleteProgram(self.shader); self.shader = None
				_try(glfw.make_context_current, None); glfw.destroy_window(self.window); self.window = None
		except Exception: pass
		if terminate_glfw: _try(glfw.terminate)
	def shutdown(self): self.cleanup()
	def _pick_clip_for_group(self, group, index=None):
		choices = self.VRMAL.get(group)
		if not choices: return None
		return choices[int(index)] if index is not None and 0 <= int(index) < len(choices) else random.choice(choices)
	def _process_commands(self, dt, elapsed):
		while not self.cmd_queue.empty():
			try: cmd, args = self.cmd_queue.get_nowait()
			except queue.Empty: break
			if cmd == "speaking_mouth":
				was = self._speaking_mouth_active; self._speaking_mouth_active = bool(args)
				if self._speaking_mouth_active and not was: self._speaking_phase = self._speaking_blend = 0.0
				elif not self._speaking_mouth_active and was: self._mouth_target = 0.0
			elif cmd == "mouth":
				self._mouth_target = float(args[0]) if isinstance(args, (tuple, list)) and args else float(args or 0.0)
			elif cmd == "motion" and args:
				if isinstance(args, (list, tuple)):
					fn = self._pick_clip_for_group(args[0], args[1] if len(args) >= 3 and isinstance(args[1], int) else None) if args[0] in self.VRMAL else (args[1] if len(args) > 1 and isinstance(args[1], str) and args[1] else args[0])
				else: fn = args
				if fn: self.play_clip_by_name(fn)
			elif cmd == "rand_motion" and args:
				if isinstance(args, (list, tuple)) and args[0] in self.VRMAL: fn = self._pick_clip_for_group(args[0])
				else: ch = args[1:] if isinstance(args, (list, tuple)) and len(args) > 1 else args; fn = random.choice(ch) if ch else None
				if fn: self.play_clip_by_name(fn)
			elif cmd == "stop_motions":
				self._speaking_mouth_active = False; self._mouth_target = 0.0; self.play_clip_by_name("Idle.vrma")
		if self._speaking_mouth_active or self.state["manual_talking"]:
			target, w = self._advance_speaking(dt, self._SPEAKING_CYCLE_SEC)
			self.mouth_weight += (target - self.mouth_weight) * w
		else:
			target = self._mouth_target
			self.mouth_weight += (target - self.mouth_weight) * (1.0 - math.exp(-dt * 32.0))
			if abs(target - self.mouth_weight) < 0.002: self.mouth_weight = target
	def _update_passthrough(self, fb_w, fb_h):
		if not self.window: return
		if self.state["moving_win"] or self.state["rotating"] or self.state["moving_model"]:
			if self._passthrough: self._passthrough = False; glfw.set_window_attrib(self.window, glfw.MOUSE_PASSTHROUGH, glfw.FALSE)
			return
		ww, wh = glfw.get_window_size(self.window)
		if ww <= 0 or wh <= 0: return
		cx, cy = glfw.get_cursor_pos(self.window)
		if not (0 <= cx < ww and 0 <= cy < wh):
			if not self._passthrough: self._passthrough = True; glfw.set_window_attrib(self.window, glfw.MOUSE_PASSTHROUGH, glfw.TRUE)
			return
		px, py = max(0, min(fb_w - 1, int(cx * fb_w / float(ww)))), max(0, min(fb_h - 1, fb_h - 1 - int(cy * fb_h / float(wh))))
		try:
			rgba = GL.glReadPixels(px, py, 1, 1, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
			alpha = rgba[3] if isinstance(rgba, (bytes, bytearray)) else int(np.asarray(rgba).ravel()[3])
		except Exception: alpha = 255
		pt = alpha <= 10
		if pt != self._passthrough:
			self._passthrough = pt; glfw.set_window_attrib(self.window, glfw.MOUSE_PASSTHROUGH, glfw.TRUE if pt else glfw.FALSE)
	def _poll_cursor(self):
		if win32api is None or win32con is None: return
		try: gx, gy = win32api.GetCursorPos()
		except Exception: return
		if self.state["moving_win"]:
			if not (win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000): self.state["moving_win"] = False
			else:
				sx, sy = self.state["win_drag_cursor_start"]; wx, wy = self.state["win_drag_win_start"]
				glfw.set_window_pos(self.window, int(wx + (gx - sx)), int(wy + (gy - sy))); return
		if self.state["rotating"]:
			if not (win32api.GetAsyncKeyState(win32con.VK_RBUTTON) & 0x8000): self.state["rotating"] = False
			else: self.state["yaw"] += (gx - self.state["last_x"]) * 0.01; self.state["last_x"] = gx; return
		if self.state["moving_model"]:
			if not (win32api.GetAsyncKeyState(win32con.VK_MBUTTON) & 0x8000): self.state["moving_model"] = False
			else:
				lx, ly = self.state["pan_last"]; sc = 0.0022 * self.state["zoom"]
				self.state["pan_x"] += (gx - lx) * sc; self.state["pan_y"] -= (gy - ly) * sc; self.state["pan_last"] = (gx, gy); return
		self._last_cursor_global = (gx, gy)
	def _get_mouse_norm(self):
		if sys.platform == "win32":
			pt = POINT(); ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
			sw, sh = ctypes.windll.user32.GetSystemMetrics(0) or 1920, ctypes.windll.user32.GetSystemMetrics(1) or 1080
			return max(-1.0, min(1.0, (pt.x / float(sw)) * 2.0 - 1.0)), max(-1.0, min(1.0, 1.0 - (pt.y / float(sh)) * 2.0))
		ww, wh = glfw.get_window_size(self.window)
		if ww <= 0 or wh <= 0: return 0.0, 0.0
		cx, cy = glfw.get_cursor_pos(self.window)
		return max(-1.0, min(1.0, (cx / float(ww)) * 2.0 - 1.0)), max(-1.0, min(1.0, 1.0 - (cy / float(wh)) * 2.0))
	def _mouse_button_cb(self, win, button, action, mods):
		cx, cy = glfw.get_cursor_pos(win)
		if button == glfw.MOUSE_BUTTON_RIGHT:
			if action == glfw.PRESS:
				self.state["rotating"] = True
				try: self.state["last_x"] = win32api.GetCursorPos()[0] if win32api is not None else cx
				except Exception: self.state["last_x"] = cx
			elif action == glfw.RELEASE: self.state["rotating"] = False
		elif button == glfw.MOUSE_BUTTON_LEFT:
			if action == glfw.PRESS:
				self.state["moving_win"] = True; self.state["drag_start_x"], self.state["drag_start_y"] = cx, cy
				try:
					self.state["win_drag_cursor_start"] = win32api.GetCursorPos() if win32api is not None else (cx, cy)
					self.state["win_drag_win_start"] = glfw.get_window_pos(win)
				except Exception: self.state["win_drag_cursor_start"] = self.state["win_drag_win_start"] = (0, 0)
			elif action == glfw.RELEASE: self.state["moving_win"] = False
		elif button == glfw.MOUSE_BUTTON_MIDDLE:
			if action == glfw.PRESS:
				self.state["moving_model"] = True
				try: self.state["pan_last"] = win32api.GetCursorPos() if win32api is not None else (cx, cy)
				except Exception: self.state["pan_last"] = (cx, cy)
			elif action == glfw.RELEASE: self.state["moving_model"] = False
	def _cursor_pos_cb(self, win, xpos, ypos):
		if win32api is not None: return
		if self.state["rotating"]: self.state["yaw"] += (xpos - self.state["last_x"]) * 0.01; self.state["last_x"] = xpos
		elif self.state["moving_win"]:
			wx, wy = glfw.get_window_pos(win); glfw.set_window_pos(win, round(wx + xpos - self.state["drag_start_x"]), round(wy + ypos - self.state["drag_start_y"]))
		elif self.state["moving_model"]:
			lx, ly = self.state["pan_last"]; sc = 0.0022 * self.state["zoom"]
			self.state["pan_x"] += (xpos - lx) * sc; self.state["pan_y"] -= (ypos - ly) * sc; self.state["pan_last"] = (xpos, ypos)
	def _scroll_cb(self, win, xoff, yoff): self.state["zoom"] = max(0.4, min(4.0, self.state["zoom"] - yoff * 0.15))
	def _key_cb(self, win, key, scancode, action, mods):
		if action == glfw.PRESS and key == glfw.KEY_ESCAPE: self.reposition_model()
	@classmethod
	def _named_anims(cls, base_dir, vrm_path, explicit):
		if explicit:
			if os.path.isfile(explicit): return [explicit]
			anim_dir = explicit if os.path.isdir(explicit) else os.path.dirname(os.path.abspath(vrm_path))
		else:
			vd = os.path.dirname(os.path.abspath(vrm_path))
			anim_dir = vd if os.path.isdir(vd) else os.path.join(base_dir, VRM_DIR)
		ordered = ["Idle.vrma"] + [fn for gf in cls.VRMAL.values() for fn in gf]
		seen_names, files = set(), []
		for fn in ordered:
			if fn not in seen_names:
				seen_names.add(fn); p = os.path.join(anim_dir, fn)
				if os.path.isfile(p): files.append(p)
		fb = os.path.join(base_dir, VRMA_FALLBACK)
		if os.path.isfile(fb) and os.path.abspath(fb) not in {os.path.abspath(f) for f in files}: files.insert(0, fb)
		return files
	@staticmethod
	def _rest_transforms(nodes, parent, base_t, base_r, base_s):
		n = len(nodes); gr, gm = [None] * n, [None] * n
		def get_r(i):
			if gr[i] is None: p = parent[i]; gr[i] = _qnorm(_qmul(get_r(p), base_r[i]) if p >= 0 else base_r[i].copy())
			return gr[i]
		def get_m(i):
			if gm[i] is None: p = parent[i]; lm = _trs_to_mat4(base_t[i], base_r[i], base_s[i]); gm[i] = get_m(p) @ lm if p >= 0 else lm
			return gm[i]
		for i in range(n): get_r(i); get_m(i)
		return gr, [m[:3, 3].copy() for m in gm]
	def _load_vrm(self, filepath):
		gltf, blob = _read_glb(filepath); exts = gltf.get("extensions", {})
		self.is_vrm0 = ("VRMC_vrm" not in exts and "VRMC_vrm_animation" not in exts) and ("VRM" in exts)
		self.bone_map, self.nodes = _bone_map(gltf), gltf.get("nodes", [])
		self.num_nodes = len(self.nodes); self.parent = [-1] * self.num_nodes
		for i, nd in enumerate(self.nodes):
			for c in nd.get("children", []): self.parent[c] = i
		trs = [_node_trs(nd) for nd in self.nodes]
		self.base_t, self.base_r, self.base_s = [x[0] for x in trs], [x[1] for x in trs], [x[2] for x in trs]
		self.rest_gr, self.rest_gp = self._rest_transforms(self.nodes, self.parent, self.base_t, self.base_r, self.base_s)
		self.skins = [(sk["joints"], _accessor_data(gltf, blob, sk["inverseBindMatrices"]).astype(np.float32) if "inverseBindMatrices" in sk
					   else np.broadcast_to(np.eye(4, dtype=np.float32), (len(sk["joints"]), 4, 4)).copy()) for sk in gltf.get("skins", [])]
		mouth_binds, blink_binds = {}, {}
		if "VRMC_vrm" in exts:
			presets = exts["VRMC_vrm"].get("expressions", {}).get("preset", {})
			for k in ("aa", "oh"):
				for b in presets.get(k, {}).get("morphTargetBinds", []):
					ni = b.get("node")
					if ni is not None and 0 <= ni < self.num_nodes and "mesh" in self.nodes[ni]:
						mouth_binds.setdefault(self.nodes[ni]["mesh"], []).append((b["index"], float(b.get("weight", 1.0))))
				if mouth_binds: break
			for k in (("blink",) if "blink" in presets else ("blinkLeft", "blinkRight")):
				for b in presets.get(k, {}).get("morphTargetBinds", []):
					ni = b.get("node")
					if ni is not None and 0 <= ni < self.num_nodes and "mesh" in self.nodes[ni]:
						blink_binds.setdefault(self.nodes[ni]["mesh"], []).append((b["index"], float(b.get("weight", 1.0))))
		elif "VRM" in exts:
			for grp in exts["VRM"].get("blendShapeMaster", {}).get("blendShapeGroups", []):
				pr, nm = grp.get("presetName", "").lower(), grp.get("name", "").lower()
				tgt = mouth_binds if (pr in ("a", "aa") or nm in ("a", "aa", "mouth_a", "fcl_mth_a")) else (blink_binds if (pr in ("blink", "blink_l", "blink_r") or nm in ("blink", "blink_l", "blink_r")) else None)
				if tgt is not None:
					for b in grp.get("binds", []):
						if b.get("mesh") is not None: tgt.setdefault(b["mesh"], []).append((b["index"], float(b.get("weight", 100.0)) / 100.0))
		samplers, images = gltf.get("samplers", []), gltf.get("images", [])
		GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1); textures = []
		for tex in gltf.get("textures", []):
			src, img = tex.get("source"), None
			if src is not None and 0 <= src < len(images):
				info = images[src]
				if "bufferView" in info:
					bv = gltf["bufferViews"][info["bufferView"]]
					img = Image.open(io.BytesIO(blob[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]])).convert("RGBA")
				elif info.get("uri", "").startswith("data:") and "," in info["uri"]:
					img = Image.open(io.BytesIO(base64.b64decode(info["uri"].split(",", 1)[1]))).convert("RGBA")
			if img is None: textures.append(0); continue
			tid = int(GL.glGenTextures(1)); self._textures.append(tid); GL.glBindTexture(GL.GL_TEXTURE_2D, tid)
			GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, img.width, img.height, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, img.tobytes())
			GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
			sp = samplers[tex["sampler"]] if "sampler" in tex and tex["sampler"] < len(samplers) else {}
			for pn, pk, pd in ((GL.GL_TEXTURE_WRAP_S, "wrapS", GL.GL_REPEAT), (GL.GL_TEXTURE_WRAP_T, "wrapT", GL.GL_REPEAT),
							   (GL.GL_TEXTURE_MIN_FILTER, "minFilter", GL.GL_LINEAR_MIPMAP_LINEAR), (GL.GL_TEXTURE_MAG_FILTER, "magFilter", GL.GL_LINEAR)):
				GL.glTexParameteri(GL.GL_TEXTURE_2D, pn, sp.get(pk, pd))
			textures.append(tid)
		vrm0_mats, materials, mesh_prims = exts.get("VRM", {}).get("materialProperties", []), gltf.get("materials", []), {}
		for m_idx, mesh in enumerate(gltf.get("meshes", [])):
			prims_out = []
			for prim in mesh.get("primitives", []):
				attrs = prim["attributes"]
				if "POSITION" not in attrs: continue
				pos = _accessor_data(gltf, blob, attrs["POSITION"]).astype(np.float32); nv = len(pos)
				if nv == 0: continue
				norm = _accessor_data(gltf, blob, attrs["NORMAL"]).astype(np.float32) if "NORMAL" in attrs else np.tile([0.0, 0.0, 1.0], (nv, 1)).astype(np.float32)
				uv = _accessor_data(gltf, blob, attrs["TEXCOORD_0"]).astype(np.float32) if "TEXCOORD_0" in attrs else np.zeros((nv, 2), dtype=np.float32)
				joints = _accessor_data(gltf, blob, attrs["JOINTS_0"]).astype(np.uint32) if "JOINTS_0" in attrs else np.zeros((nv, 4), dtype=np.uint32)
				weights = _accessor_data(gltf, blob, attrs["WEIGHTS_0"]).astype(np.float32) if "WEIGHTS_0" in attrs else np.zeros((nv, 4), dtype=np.float32)
				targets = prim.get("targets", [])
				mm = sum((_accessor_data(gltf, blob, targets[i]["POSITION"]).astype(np.float32) * w for i, w in mouth_binds.get(m_idx, []) if 0 <= i < len(targets) and "POSITION" in targets[i]), np.zeros((nv, 3), dtype=np.float32))
				mb = sum((_accessor_data(gltf, blob, targets[i]["POSITION"]).astype(np.float32) * w for i, w in blink_binds.get(m_idx, []) if 0 <= i < len(targets) and "POSITION" in targets[i]), np.zeros((nv, 3), dtype=np.float32))
				vao = int(GL.glGenVertexArrays(1)); self._vaos.append(vao); GL.glBindVertexArray(vao)
				fdata = np.ascontiguousarray(np.hstack([pos, norm, uv, weights, mm, mb]), dtype=np.float32)
				vbo_f = int(GL.glGenBuffers(1)); self._vbos.append(vbo_f); GL.glBindBuffer(GL.GL_ARRAY_BUFFER, vbo_f)
				GL.glBufferData(GL.GL_ARRAY_BUFFER, fdata.nbytes, fdata, GL.GL_STATIC_DRAW)
				for loc, cnt, off in ((0, 3, 0), (1, 3, 12), (2, 2, 24), (4, 4, 32), (5, 3, 48), (6, 3, 60)):
					GL.glEnableVertexAttribArray(loc); GL.glVertexAttribPointer(loc, cnt, GL.GL_FLOAT, GL.GL_FALSE, 72, ctypes.c_void_p(off))
				jdata = np.ascontiguousarray(joints, dtype=np.uint32)
				vbo_j = int(GL.glGenBuffers(1)); self._vbos.append(vbo_j); GL.glBindBuffer(GL.GL_ARRAY_BUFFER, vbo_j)
				GL.glBufferData(GL.GL_ARRAY_BUFFER, jdata.nbytes, jdata, GL.GL_STATIC_DRAW)
				GL.glEnableVertexAttribArray(3); GL.glVertexAttribIPointer(3, 4, GL.GL_UNSIGNED_INT, 0, ctypes.c_void_p(0))
				has_idx, cnt = "indices" in prim, nv
				if has_idx:
					idxs = np.ascontiguousarray(_accessor_data(gltf, blob, prim["indices"]), dtype=np.uint32); cnt = len(idxs)
					ebo = int(GL.glGenBuffers(1)); self._vbos.append(ebo); GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, ebo)
					GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, idxs.nbytes, idxs, GL.GL_STATIC_DRAW)
				GL.glBindVertexArray(0)
				tid, color, a_mode, a_cut, dbl = 0, (1.0, 1.0, 1.0, 1.0), 0, 0.5, False
				if "material" in prim and 0 <= prim["material"] < len(materials):
					mi = prim["material"]; mat = materials[mi]; pbr = mat.get("pbrMetallicRoughness", {})
					if "baseColorFactor" in pbr: color = tuple(float(c) for c in pbr["baseColorFactor"])
					if "baseColorTexture" in pbr and 0 <= pbr["baseColorTexture"]["index"] < len(textures): tid = textures[pbr["baseColorTexture"]["index"]]
					if tid == 0 and mi < len(vrm0_mats):
						mp = vrm0_mats[mi]; ti = mp.get("textureProperties", {}).get("_MainTex")
						if ti is not None and 0 <= ti < len(textures): tid = textures[ti]
						if "_Color" in mp.get("vectorProperties", {}): color = tuple(float(c) for c in mp["vectorProperties"]["_Color"])
					a_mode = {"OPAQUE": 0, "MASK": 1, "BLEND": 2}.get(mat.get("alphaMode", "OPAQUE"), 0)
					a_cut, dbl = float(mat.get("alphaCutoff", 0.5)), bool(mat.get("doubleSided", False))
				prims_out.append((vao, cnt, prim.get("mode", GL.GL_TRIANGLES), has_idx, tid, color, a_mode, a_cut, dbl))
			mesh_prims[m_idx] = prims_out
		self.draw_calls = [(*e, nd.get("skin", -1), ni) for ni, nd in enumerate(self.nodes) if "mesh" in nd for e in mesh_prims.get(nd["mesh"], [])]
		self.draw_calls = [dc for dc in self.draw_calls if dc[6] != 2] + [dc for dc in self.draw_calls if dc[6] == 2]
		for ap in self.anim_paths:
			try: self._load_vrma(ap)
			except Exception as exc: print(f"Skipping {os.path.basename(ap)}: {exc}")
		if self.clips:
			self.clip_idx = next((i for t in ("sitgreet.vrma", "idle.vrma") for i, c in enumerate(self.clips) if c["name"].lower().split("#")[0] == t), 0)
			self.clip_elapsed = 0.0
	def _load_vrma(self, anim_path):
		gltf, blob = _read_glb(anim_path); snodes = gltf.get("nodes", []); sparent = [-1] * len(snodes)
		for i, nd in enumerate(snodes):
			for c in nd.get("children", []): sparent[c] = i
		strs = [_node_trs(nd) for nd in snodes]; sbt, sbr, sbs = [x[0] for x in strs], [x[1] for x in strs], [x[2] for x in strs]
		sgr, sgp = self._rest_transforms(snodes, sparent, sbt, sbr, sbs); exts = gltf.get("extensions", {})
		src_vrm0 = ("VRMC_vrm" not in exts and "VRMC_vrm_animation" not in exts) and ("VRM" in exts)
		cq = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32) if (self.is_vrm0 != src_vrm0) else _QID.copy(); cqi = _qconj(cq)
		vmap = _bone_map(gltf); n2b = {ni: bn for bn, ni in vmap.items()}; hscale = 1.0
		if "hips" in vmap and "hips" in self.bone_map and abs(float(sgp[vmap["hips"]][1])) > 1e-4:
			hscale = float(self.rest_gp[self.bone_map["hips"]][1]) / float(sgp[vmap["hips"]][1])
		anims, bname = gltf.get("animations", []), os.path.basename(anim_path)
		for ai, anim in enumerate(anims):
			samps, tracks, min_t, max_t = anim.get("samplers", []), [], None, 0.0
			for ch in anim.get("channels", []):
				sn, path = ch["target"].get("node"), ch["target"].get("path"); bn = n2b.get(sn)
				if path not in ("rotation", "translation", "scale") or bn not in self.bone_map: continue
				dn, sp = self.bone_map[bn], samps[ch["sampler"]]; interp = sp.get("interpolation", "LINEAR")
				times = _accessor_data(gltf, blob, sp["input"]).astype(np.float32); raw = _accessor_data(gltf, blob, sp["output"]).astype(np.float32)
				vals = raw[1::3].copy() if (interp == "CUBICSPLINE" and len(raw) == len(times) * 3) else raw
				if len(times) == 0 or len(vals) != len(times): continue
				min_t = float(times[0]) if min_t is None else min(min_t, float(times[0])); max_t = max(max_t, float(times[-1]))
				if path == "rotation":
					r0i, g, gi, dp = _qconj(sbr[sn]), sgr[sn], _qconj(sgr[sn]), self.parent[dn]
					dpg = self.rest_gr[dp] if dp >= 0 else _QID.copy(); dpgi = _qconj(dpg)
					vals = np.array([_qnorm(_qmul(_qmul(_qmul(dpgi, _qmul(_qmul(cq, _qmul(_qmul(g, _qmul(r0i, _qnorm(v))), gi)), cqi)), dpg), self.base_r[dn])) for v in vals], dtype=np.float32)
				elif path == "translation":
					if bn != "hips": continue
					sp_i, dp_i = sparent[sn], self.parent[dn]
					spg = sgr[sp_i] if sp_i >= 0 else _QID.copy(); dpgi = _qconj(self.rest_gr[dp_i]) if dp_i >= 0 else _QID.copy()
					vals = np.array([self.base_t[dn] + _qrot(dpgi, _qrot(cq, _qrot(spg, v - sbt[sn])) * hscale) for v in vals], dtype=np.float32)
				tracks.append((dn, path, interp, times, vals))
			if tracks:
				dur = max(0.0, max_t - (min_t or 0.0))
				self.clips.append({"name": bname if len(anims) == 1 else f"{bname}#{ai + 1}", "tracks": tracks, "min_t": min_t or 0.0, "dur": dur, "play_dur": dur if dur > 0.0 else 3.0})
	def _eval_clip(self, clip, t_eval):
		ct, cr, cs = [t.copy() for t in self.base_t], [r.copy() for r in self.base_r], [s.copy() for s in self.base_s]
		for ni, path, interp, times, vals in clip["tracks"]:
			if len(times) == 1 or t_eval <= float(times[0]): val = vals[0]
			elif t_eval >= float(times[-1]): val = vals[-1]
			else:
				idx = max(0, min(int(np.searchsorted(times, t_eval, side="right")) - 1, len(times) - 2))
				if interp == "STEP": val = vals[idx]
				else:
					sdt = float(times[idx + 1] - times[idx]); a = float((t_eval - times[idx]) / sdt) if sdt > 1e-6 else 0.0
					val = _qslerp(vals[idx], vals[idx + 1], a) if path == "rotation" else (1.0 - a) * vals[idx] + a * vals[idx + 1]
			if path == "rotation": cr[ni] = val
			elif path == "translation": ct[ni] = val
			elif path == "scale": cs[ni] = val
		return ct, cr, cs
	def _switch_clip(self, new_idx):
		if self.clips:
			c = self.clips[self.clip_idx]
			self.prev_pose = self._eval_clip(c, c["min_t"] + ((self.clip_elapsed % c["dur"]) if c["dur"] > 0.0 else 0.0))
			self.blend_time, self.clip_idx, self.clip_elapsed = self.blend_duration, new_idx % len(self.clips), 0.0
	def _apply_world_delta(self, cr, bone_name, wq):
		ni = self.bone_map.get(bone_name)
		if ni is None: return
		pi = self.parent[ni]
		if pi >= 0:
			r, anc = cr[pi], self.parent[pi]
			while anc >= 0: r = _qmul(cr[anc], r); anc = self.parent[anc]
			p_cur = _qnorm(r); ld = _qmul(_qmul(_qconj(p_cur), wq), p_cur)
		else: ld = wq
		cr[ni] = _qnorm(_qmul(ld, cr[ni]))
	def _update_pose(self, dt, tyaw, tpitch):
		if self.anim_enabled and self.clips:
			self.clip_elapsed += dt; c = self.clips[self.clip_idx]
			if self.auto_cycle and len(self.clips) > 1 and self.clip_elapsed >= c["play_dur"]:
				self.prev_pose = self._eval_clip(c, c["min_t"] + c["dur"]); self.blend_time = self.blend_duration
				self.clip_idx = (self.clip_idx + 1) % len(self.clips); self.clip_elapsed = 0.0; c = self.clips[self.clip_idx]
			elif c["dur"] > 0.0 and self.clip_elapsed >= c["dur"]:
				if not c["name"].lower().startswith("idle.vrma"):
					self.play_clip_by_name("Idle.vrma")
					c = self.clips[self.clip_idx]
				else:
					# Check if start & end poses already match (seamless loop) vs non-looping clip
					ct0, cr0, _ = self._eval_clip(c, c["min_t"])
					ct1, cr1, _ = self._eval_clip(c, c["min_t"] + c["dur"])
					is_seamless = all(float(np.dot(r0, r1)) > 0.999 for r0, r1 in zip(cr0, cr1))
					if not is_seamless:
						self.prev_pose = self._eval_clip(c, c["min_t"] + c["dur"])
						self.blend_time = self.blend_duration
					self.clip_elapsed %= c["dur"]
			ct, cr, cs = self._eval_clip(c, c["min_t"] + ((self.clip_elapsed % c["dur"]) if c["dur"] > 0.0 else 0.0))
			if self.blend_time > 0.0 and self.prev_pose is not None:
				self.blend_time = max(0.0, self.blend_time - dt); a = 1.0 - (self.blend_time / self.blend_duration); pt, pr, ps = self.prev_pose
				for i in range(self.num_nodes): ct[i], cr[i], cs[i] = (1.0 - a) * pt[i] + a * ct[i], _qslerp(pr[i], cr[i], a), (1.0 - a) * ps[i] + a * cs[i]
				if self.blend_time <= 0.0: self.prev_pose = None
		else:
			ct, cr, cs = [t.copy() for t in self.base_t], [r.copy() for r in self.base_r], [s.copy() for s in self.base_s]
			for side, zs in (("leftUpperArm", 1.0), ("rightUpperArm", -1.0)):
				ai = self.bone_map.get(side)
				if ai is not None: cr[ai] = _qnorm(_qmul(self.base_r[ai], _qeuler(0.0, 0.0, zs * 1.15)))
		sm = 1.0 - math.exp(-10.0 * max(0.0, min(dt, 0.1)))
		self.cur_yaw += (tyaw - self.cur_yaw) * sm; self.cur_pitch += (tpitch - self.cur_pitch) * sm
		self._apply_world_delta(cr, "neck", _qeuler(self.cur_yaw * 0.35, self.cur_pitch * 0.35))
		self._apply_world_delta(cr, "head", _qeuler(self.cur_yaw * 0.55, self.cur_pitch * 0.55))
		eq = _qeuler(self.cur_yaw * 0.25, self.cur_pitch * 0.25)
		self._apply_world_delta(cr, "leftEye", eq); self._apply_world_delta(cr, "rightEye", eq)
		gm = [None] * self.num_nodes
		def get_g(i):
			if gm[i] is None: p = self.parent[i]; lm = _trs_to_mat4(ct[i], cr[i], cs[i]); gm[i] = get_g(p) @ lm if p >= 0 else lm
			return gm[i]
		for i in range(self.num_nodes): get_g(i)
		skin_mats = [np.empty((0, 4, 4), dtype=np.float32) if not joints else (np.stack([gm[ni] for ni in joints], axis=0) @ ibm).astype(np.float32, copy=False) for joints, ibm in self.skins]
		return skin_mats, gm
	@staticmethod
	def _perspective(fov_deg, aspect, near, far):
		f = 1.0 / np.tan(np.radians(fov_deg) / 2.0)
		return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0], [0, 0, (far + near) / (near - far), (2 * far * near) / (near - far)], [0, 0, -1, 0]], dtype=np.float32)
	@staticmethod
	def _look_at(eye, target):
		f = (target - eye) / np.linalg.norm(target - eye); s = np.cross(f, np.array([0.0, 1.0, 0.0], dtype=np.float32)); s /= np.linalg.norm(s); u = np.cross(s, f)
		return np.array([[s[0], s[1], s[2], -np.dot(s, eye)], [u[0], u[1], u[2], -np.dot(u, eye)], [-f[0], -f[1], -f[2], np.dot(f, eye)], [0, 0, 0, 1]], dtype=np.float32)

#### APPLICATION & DOCUMENT FORMATTING ####
QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)
log_doc = QTextDocument()
_LOG_COLORS_MODERN = {0: QColor(232, 236, 244), 1: QColor(183, 139, 255), 2: QColor(74, 222, 128), 3: QColor(255, 168, 76)}
_LOG_PEN_MODERN = QPen(QtCore.Qt.PenStyle.NoPen)
_LOG_FONT_MODERN = QFont("Segoe UI", 10)
_LOG_COLORS_CLASSIC = {0: QColor("black"), 1: QColor("violet"), 2: QColor(15, 192, 57), 3: QColor(255, 95, 0)}
_LOG_PEN_CLASSIC = QPen(QtCore.Qt.GlobalColor.black); _LOG_PEN_CLASSIC.setStyle(QtCore.Qt.PenStyle.SolidLine); _LOG_PEN_CLASSIC.setWidthF(1)
_LOG_FONT_CLASSIC = QFont("MS Shell Dlg 2", 11); _LOG_FONT_CLASSIC.setBold(True)
_LOG_COLORS, _LOG_PEN, _LOG_FONT = _LOG_COLORS_MODERN, _LOG_PEN_MODERN, _LOG_FONT_MODERN
_FENCE_RE, _TABLE_SEP_RE = re.compile(r"^\s*(```|''')([a-zA-Z0-9_+-]*)\s*$"), re.compile(r"^\s*\|[\s:|-]+\|\s*$")
_in_box = _box_pos = _in_table = None
_INLINE_MD_RE = re.compile(r"(\*\*\*[^*\n]+\*\*\*|\*\*[^*\n]+\*\*|\*[^*\n]+\*|`[^`\n]+`)")
_LATEX_MAP = tuple((re.compile(p), r) for p, r in (
	(r"(?:\$|\\\()\s*\\(?:rightarrow|to)\s*(?:\$|\\\))|\\(?:rightarrow|to)", "→"),
	(r"(?:\$|\\\()\s*\\(?:leftarrow|gets)\s*(?:\$|\\\))|\\(?:leftarrow|gets)", "←"),
	(r"(?:\$|\\\()\s*\\Rightarrow\s*(?:\$|\\\))|\\Rightarrow", "⇒"),
	(r"(?:\$|\\\()\s*\\Leftarrow\s*(?:\$|\\\))|\\Leftarrow", "⇐"),
	(r"(?:\$|\\\()\s*\\times\s*(?:\$|\\\))|\\times", "×"),
	(r"(?:\$|\\\()\s*\\div\s*(?:\$|\\\))|\\div", "÷"),
	(r"(?:\$|\\\()\s*\\approx\s*(?:\$|\\\))|\\approx", "≈"),
	(r"(?:\$|\\\()\s*\\neq\s*(?:\$|\\\))|\\neq", "≠"),
	(r"(?:\$|\\\()\s*\\leq?\s*(?:\$|\\\))|\\leq?", "≤"),
	(r"(?:\$|\\\()\s*\\geq?\s*(?:\$|\\\))|\\geq?", "≥"),
	(r"(?:\$|\\\()\s*\\pm\s*(?:\$|\\\))|\\pm", "±"),
	(r"(?:\$|\\\()\s*\^?\\circ\s*(?:\$|\\\))|\^?\\circ", "°"),
	(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"\1/\2"), (r"\$([^$\n]+)\$", r"\1"), (r"\\\((.+?)\\\)", r"\1"),
))
def _is_classic_gui():
	return globals().get("CURRENT_GUI_STYLE", globals().get("SELECTED_GUI_STYLE", "modern")) == "classic"
def _center_win_on_screen(win):
	if win is None: return
	scr = QGuiApplication.primaryScreen()
	if scr is None: return
	ag = scr.availableGeometry()
	win.move(ag.center().x() - win.width() // 2, ag.center().y() - win.height() // 2)
def _clamp_win_to_screen(win):
	if win is None: return
	center = win.frameGeometry().center()
	scr = QGuiApplication.screenAt(center) or QGuiApplication.screenAt(win.pos()) or QGuiApplication.primaryScreen()
	if scr is None: return
	ag = scr.availableGeometry()
	w, h = max(1, win.width()), max(1, win.height())
	x = max(ag.left(), min(win.x(), ag.right() - w + 1)) if w <= ag.width() else ag.left()
	y = max(ag.top(), min(win.y(), ag.bottom() - h + 1)) if h <= ag.height() else ag.top()
	if x != win.x() or y != win.y(): win.move(x, y)
def _insert_formatted_line(cur, line: str, base_fmt: QTextCharFormat, classic=None):
	if classic is None: classic = _is_classic_gui()
	log_font = _LOG_FONT_CLASSIC if classic else _LOG_FONT_MODERN
	bold_weight = QFont.Weight.Black if classic else QFont.Weight.Bold
	bold_col = QColor(255, 220, 120) if classic else QColor(255, 224, 150)
	for pat, repl in _LATEX_MAP: line = pat.sub(repl, line)
	if line.lstrip().startswith("|") and line.rstrip().endswith("|") and "||" not in line and line.count("|") >= 3:
		line = "  │\t ".join(c.strip() for c in line.strip().strip("|").split("|"))
		base_fmt = QTextCharFormat(base_fmt)
		base_fmt.setFont(QFont("Consolas", max(8, log_font.pointSize() - 1)))
		base_fmt.setForeground(QColor(255, 215, 140)); base_fmt.setTextOutline(QPen(Qt.PenStyle.NoPen))
	b_fmt, is_heading = QtGui.QTextBlockFormat(), False
	if re.match(r"^\s*([-*_])\1{2,}\s*$", line): line = "────────────────────"
	elif m_h := re.match(r"^\s*#{1,6}\s+(.*)$", line): line = m_h.group(1); is_heading = True
	elif m_q := re.match(r"^\s*>\s?(.*)$", line): line = m_q.group(1); b_fmt.setLeftMargin(14)
	elif m_b := re.match(r"^(\s*)[-*•]\s+(.*)$", line): line = f"{chr(9) * (len(m_b.group(1)) // 2)}• {m_b.group(2)}"
	cur.setBlockFormat(b_fmt); pos = 0
	for m in _INLINE_MD_RE.finditer(line):
		if m.start() > pos: cur.insertText(line[pos:m.start()], base_fmt)
		tok = m.group(0); sf = QTextCharFormat(base_fmt)
		if tok.startswith("***"): sf.setFontWeight(bold_weight); sf.setFontItalic(True); cur.insertText(tok[3:-3], sf)
		elif tok.startswith("**"): sf.setFontWeight(bold_weight); sf.setForeground(bold_col); cur.insertText(tok[2:-2], sf)
		elif tok.startswith("*"): sf.setFontItalic(True); cur.insertText(tok[1:-1], sf)
		elif tok.startswith("`"):
			sf.setFont(QFont("Consolas", max(8, log_font.pointSize() - 1))); sf.setForeground(QColor(255, 215, 140))
			if not classic: sf.setBackground(QColor(28, 30, 40, 180))
			sf.setTextOutline(QPen(Qt.PenStyle.NoPen)); cur.insertText(tok[1:-1], sf)
		pos = m.end()
	if pos < len(line):
		if is_heading:
			hf = QTextCharFormat(base_fmt); hf.setForeground(bold_col); hf.setFontPointSize(log_font.pointSize() + 1)
			if not classic: hf.setFontWeight(QFont.Weight.Bold)
			cur.insertText(line[pos:], hf)
		else: cur.insertText(line[pos:], base_fmt)
_HEADER_LABELS = {
	"----USER INPUT----": ("YOU", QColor(74, 222, 128)),
	"----AI RESPONSE----": ("SOMALYVIA", QColor(255, 148, 56)),
	"----LIVE COMMENTARY----": ("SOMALYVIA // LIVE", QColor(248, 113, 113)),
}
def append_log(self, text, color_idx=0):
	global _in_box, _box_pos, _in_table
	raw, classic = str(text), _is_classic_gui()
	if raw in _HEADER_LABELS:
		_in_box = _box_pos = _in_table = None
		if not classic:
			lbl, col = _HEADER_LABELS[raw]
			cur = QTextCursor(log_doc); cur.movePosition(QTextCursor.MoveOperation.End)
			bf = QtGui.QTextBlockFormat(); bf.setTopMargin(6); bf.setBottomMargin(1)
			if not log_doc.isEmpty(): cur.insertBlock(bf)
			else: cur.setBlockFormat(bf)
			hf = QTextCharFormat(); hf.setForeground(col); hf.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
			cur.insertText(f"▸ {lbl}", hf)
			return
	log_colors = _LOG_COLORS_CLASSIC if classic else _LOG_COLORS_MODERN
	log_pen = _LOG_PEN_CLASSIC if classic else _LOG_PEN_MODERN
	log_font = _LOG_FONT_CLASSIC if classic else _LOG_FONT_MODERN
	for s in raw.splitlines() or [""]:
		m = _FENCE_RE.match(s)
		if m:
			if _in_box is None:
				_in_box = m.group(1); cur = QTextCursor(log_doc); cur.movePosition(QTextCursor.MoveOperation.End)
				ff = QTextFrameFormat()
				ff.setBackground(QColor(18, 18, 18, 210) if classic else QColor(14, 16, 22, 230))
				ff.setBorder(1.0); ff.setBorderBrush(QColor(255, 95, 0) if classic else QColor(255, 120, 40, 160))
				ff.setPadding(6); ff.setTopMargin(4); ff.setBottomMargin(4); cur.insertFrame(ff); _box_pos = cur.position(); continue
			elif m.group(1) == _in_box: _in_box = _box_pos = None; continue
		if _in_box is not None and _box_pos is not None:
			cur = QTextCursor(log_doc); cur.setPosition(_box_pos)
			cf = QTextCharFormat()
			cf.setForeground(QColor(255, 215, 140) if classic else QColor(255, 220, 155))
			cf.setFont(QFont("Consolas", 10 if classic else 9))
			if cur.block().length() > 1: cur.insertBlock()
			cur.insertText(s, cf); _box_pos = cur.position(); continue
		if s.lstrip().startswith("|") and s.rstrip().endswith("|") and "||" not in s and s.count("|") >= 3:
			if _TABLE_SEP_RE.match(s) and "-" in s: continue
			cells = [c.strip() for c in s.strip().strip("|").split("|")]
			if _in_table is None:
				cur = QTextCursor(log_doc); cur.movePosition(QTextCursor.MoveOperation.End)
				tf = QtGui.QTextTableFormat()
				tf.setBackground(QColor(18, 18, 18, 210) if classic else QColor(14, 16, 22, 230))
				tf.setBorder(1.0); tf.setBorderBrush(QColor(255, 95, 0) if classic else QColor(255, 120, 40, 160))
				tf.setCellPadding(5); tf.setCellSpacing(0); tf.setTopMargin(4); tf.setBottomMargin(4)
				_in_table = cur.insertTable(1, len(cells), tf); row_idx, is_hdr = 0, True
			else: row_idx = _in_table.rows(); _in_table.appendRows(1); is_hdr = False
			for col_i, cell_txt in enumerate(cells[:_in_table.columns()]):
				cc = _in_table.cellAt(row_idx, col_i).firstCursorPosition()
				cf = QTextCharFormat()
				if classic: cf.setForeground(QColor(255, 165, 0) if is_hdr else QColor(255, 215, 140))
				else: cf.setForeground(QColor(255, 165, 60) if is_hdr else QColor(255, 224, 170))
				cfont = QFont("Consolas", 10 if classic else 9); cfont.setBold(is_hdr); cf.setFont(cfont); _insert_formatted_line(cc, cell_txt, cf, classic=classic)
			continue
		elif _in_table is not None: _in_table = None
		default_col = QColor("black") if classic else QColor(232, 236, 244)
		fmt = QTextCharFormat(); fmt.setForeground(log_colors.get(color_idx, default_col)); fmt.setTextOutline(log_pen); fmt.setFont(log_font)
		cur = QTextCursor(log_doc); cur.movePosition(QTextCursor.MoveOperation.End)
		if not log_doc.isEmpty() and cur.block().length() > 1: cur.insertBlock()
		_insert_formatted_line(cur, s, fmt, classic=classic)

#### LLM (llama_cpp + Gemma4ChatHandler) ####
print("STARTING LLM")
_RAW_RGB_LOCK, _RAW_RGB_SEQ, _RAW_RGB_STORE = threading.Lock(), 0, {}
def _register_raw_rgb(rgb_img):
	global _RAW_RGB_SEQ
	rgb = np.ascontiguousarray(rgb_img, dtype=np.uint8); h, w = rgb.shape[:2]; data = rgb.tobytes()
	with _RAW_RGB_LOCK: _RAW_RGB_SEQ += 1; uri = f"raw://rgb/{_RAW_RGB_SEQ}"; _RAW_RGB_STORE[uri] = (int(w), int(h), data)
	return uri
def _prune_raw_rgb_store(messages):
	if not _RAW_RGB_STORE: return
	active = {part["image_url"].get("url", "") for msg in messages if isinstance(msg.get("content"), list)
			  for part in msg["content"] if isinstance(part, dict) and part.get("type") == "image_url"
			  and isinstance(part.get("image_url"), dict) and str(part["image_url"].get("url", "")).startswith("raw://rgb/")}
	with _RAW_RGB_LOCK:
		for k in [k for k in _RAW_RGB_STORE if k not in active]: del _RAW_RGB_STORE[k]

class CachedGemma4ChatHandler(Gemma4ChatHandler):
	def __init__(self, clip_model_path, verbose=False, use_gpu=True, mmproj_gpu=None):
		self._mmproj_gpu = mmproj_gpu
		eff_use_gpu = False if mmproj_gpu == "cpu" else bool(use_gpu)
		super().__init__(clip_model_path=clip_model_path, verbose=verbose, use_gpu=eff_use_gpu)
		self.clear_kv_cache()
		self._raw_rgb_supported = True
	def _init_mtmd_context(self, llama):
		if getattr(self, "mtmd_ctx", None) is not None:
			return
		super()._init_mtmd_context(llama)
	def clear_kv_cache(self): self._kv_checkpoints, self._kv_urls, self._kv_input_ids = [], (), None
	def load_image(self, image_url):
		if isinstance(image_url, str) and image_url.startswith("raw://rgb/"):
			with _RAW_RGB_LOCK: raw = _RAW_RGB_STORE.get(image_url)
			if raw is not None:
				buf = io.BytesIO(); Image.frombytes("RGB", (raw[0], raw[1]), raw[2]).save(buf, format="PNG", compress_level=0)
				return buf.getvalue()
		return super().load_image(image_url)
	def _create_bitmap_from_raw_rgb(self, width, height, rgb_bytes):
		if self._raw_rgb_supported and hasattr(self._mtmd_cpp, "mtmd_bitmap_init"):
			try:
				fn = self._mtmd_cpp.mtmd_bitmap_init; argtypes = getattr(fn, "argtypes", None)
				data_arg = rgb_bytes if (argtypes and len(argtypes) >= 3 and argtypes[2] in (ctypes.c_char_p, ctypes.c_void_p)) else (ctypes.c_uint8 * len(rgb_bytes)).from_buffer_copy(rgb_bytes)
				bmp = fn(int(width), int(height), data_arg)
				if bmp: return bmp
			except Exception: self._raw_rgb_supported = False
		buf = io.BytesIO(); Image.frombytes("RGB", (int(width), int(height)), rgb_bytes).save(buf, format="PNG", compress_level=0)
		return self._create_bitmap_from_bytes(buf.getvalue())
	def _eval_mtmd_segment(self, llama, text_seg, url_seg, add_special):
		if not text_seg and not url_seg: return
		bitmaps, mc = [], self._mtmd_cpp
		try:
			for image_url in url_seg:
				raw = None
				if isinstance(image_url, str) and image_url.startswith("raw://rgb/"):
					with _RAW_RGB_LOCK: raw = _RAW_RGB_STORE.get(image_url)
				bitmaps.append(self._create_bitmap_from_raw_rgb(*raw) if raw is not None else self._create_bitmap_from_bytes(self.load_image(image_url)))
			it, tb = mc.mtmd_input_text(), text_seg.encode("utf-8")
			it.text, it.text_len, it.add_special, it.parse_special = tb, len(tb), add_special, True
			chunks = mc.mtmd_input_chunks_init()
			if chunks is None: raise ValueError("Failed to create input chunks")
			try:
				res = mc.mtmd_tokenize(self.mtmd_ctx, chunks, ctypes.byref(it), (mc.mtmd_bitmap_p_ctypes * len(bitmaps))(*bitmaps), len(bitmaps))
				if res != 0: raise ValueError(f"Failed to tokenize input: error code {res}")
				if hasattr(mc, "mtmd_helper_eval_chunks"):
					tot = sum(mc.mtmd_input_chunk_get_n_tokens(mc.mtmd_input_chunks_get(chunks, i)) for i in range(mc.mtmd_input_chunks_size(chunks)))
					if llama.n_tokens + tot > llama.n_ctx(): raise ValueError(f"Prompt exceeds n_ctx: {llama.n_tokens + tot} > {llama.n_ctx()}")
					np_out = llama_cpp.llama_pos(0)
					res = mc.mtmd_helper_eval_chunks(self.mtmd_ctx, llama._ctx.ctx, chunks, llama_cpp.llama_pos(llama.n_tokens), llama_cpp.llama_seq_id(0), llama.n_batch, True, ctypes.byref(np_out))
					if res != 0: raise ValueError(f"Failed to evaluate chunks: error code {res}")
					llama.n_tokens = np_out.value
				else:
					for i in range(mc.mtmd_input_chunks_size(chunks)):
						chunk = mc.mtmd_input_chunks_get(chunks, i)
						if chunk is None: continue
						ct = mc.mtmd_input_chunk_get_type(chunk)
						if ct == mc.MTMD_INPUT_CHUNK_TYPE_TEXT:
							nt = ctypes.c_size_t(); ptr = mc.mtmd_input_chunk_get_tokens_text(chunk, ctypes.byref(nt))
							if ptr and nt.value > 0:
								toks = [ptr[j] for j in range(nt.value)]
								if llama.n_tokens + len(toks) > llama.n_ctx(): raise ValueError(f"Prompt exceeds n_ctx: {llama.n_tokens + len(toks)} > {llama.n_ctx()}")
								llama.eval(toks)
						elif ct in (mc.MTMD_INPUT_CHUNK_TYPE_IMAGE, mc.MTMD_INPUT_CHUNK_TYPE_AUDIO):
							cnt = mc.mtmd_input_chunk_get_n_tokens(chunk)
							if llama.n_tokens + cnt > llama.n_ctx(): raise ValueError(f"Prompt exceeds n_ctx: {llama.n_tokens + cnt} > {llama.n_ctx()}")
							np_out = llama_cpp.llama_pos(0)
							res = mc.mtmd_helper_eval_chunk_single(self.mtmd_ctx, llama._ctx.ctx, chunk, llama_cpp.llama_pos(llama.n_tokens), llama_cpp.llama_seq_id(0), llama.n_batch, False, ctypes.byref(np_out))
							if res != 0: raise ValueError(f"Failed to evaluate chunk: error code {res}")
							llama.n_tokens = np_out.value
			finally: mc.mtmd_input_chunks_free(chunks)
		finally:
			for b in bitmaps: mc.mtmd_bitmap_free(b)
	def __call__(self, *, llama, messages, functions=None, function_call=None, tools=None, tool_choice=None,
				 temperature=0.2, top_p=0.95, top_k=40, min_p=0.05, typical_p=1.0, stream=False, stop=None, seed=None,
				 response_format=None, max_tokens=None, presence_penalty=0.0, frequency_penalty=0.0, repeat_penalty=1.1,
				 tfs_z=1.0, mirostat_mode=0, mirostat_tau=5.0, mirostat_eta=0.1, model=None, logits_processor=None,
				 grammar=None, logit_bias=None, logprobs=None, top_logprobs=None, **kwargs):
		if stop is None: stop = []
		if not all(hasattr(_lcf, a) for a in ("ImmutableSandboxedEnvironment", "Jinja2ChatFormatter", "jinja2")):
			return super().__call__(llama=llama, messages=messages, functions=functions, function_call=function_call, tools=tools,
									tool_choice=tool_choice, temperature=temperature, top_p=top_p, top_k=top_k, min_p=min_p,
									typical_p=typical_p, stream=stream, stop=stop, seed=seed, response_format=response_format,
									max_tokens=max_tokens, presence_penalty=presence_penalty, frequency_penalty=frequency_penalty,
									repeat_penalty=repeat_penalty, tfs_z=tfs_z, mirostat_mode=mirostat_mode, mirostat_tau=mirostat_tau,
									mirostat_eta=mirostat_eta, model=model, logits_processor=logits_processor, grammar=grammar,
									logit_bias=logit_bias, logprobs=logprobs, top_logprobs=top_logprobs, **kwargs)
		self._init_mtmd_context(llama); assert self.mtmd_ctx is not None
		image_urls, media_marker = self.get_image_urls(messages), self._mtmd_cpp.mtmd_default_marker().decode("utf-8")
		env = _lcf.ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True, extensions=[_lcf.Jinja2ChatFormatter.IgnoreGenerationTags, _lcf.jinja2.ext.loopcontrols])
		env.filters["tojson"] = _lcf.Jinja2ChatFormatter.tojson; template = env.from_string(self._get_chat_template(llama))
		def raise_exception(msg): raise ValueError(msg)
		common_tpl = dict(messages=self._get_template_messages(messages, media_marker),
						  eos_token=self._decode_token_piece(llama.detokenize([llama.token_eos()])),
						  bos_token=self._decode_token_piece(llama.detokenize([llama.token_bos()])),
						  raise_exception=raise_exception, functions=functions, function_call=function_call, tools=tools,
						  tool_choice=tool_choice, strftime_now=_lcf.Jinja2ChatFormatter.strftime_now,
						  enable_thinking=False, **kwargs)
		text = self._postprocess_template_text(template.render(add_generation_prompt=True, **common_tpl), image_urls, media_marker)
		pre_gen_text = self._postprocess_template_text(template.render(add_generation_prompt=False, **common_tpl), image_urls, media_marker)
		matched = None
		if self._kv_checkpoints and self._kv_input_ids is not None and text.startswith(pre_gen_text):
			for cp_text, cp_media, cp_kv_pos in reversed(self._kv_checkpoints):
				if (0 < cp_kv_pos <= len(self._kv_input_ids) and cp_media <= len(image_urls) and pre_gen_text.startswith(cp_text)
					and tuple(image_urls[:cp_media]) == self._kv_urls[:cp_media] and pre_gen_text[:len(cp_text)].count(media_marker) == cp_media
					and pre_gen_text[len(cp_text):].count(media_marker) == (len(image_urls) - cp_media)):
					matched = (cp_text, cp_media, cp_kv_pos); break
		reused = False
		if matched is not None:
			m_text, m_media, m_kv_pos = matched
			try:
				if llama.n_tokens >= m_kv_pos and llama._ctx.kv_cache_seq_rm(0, m_kv_pos, -1):
					llama.n_tokens = m_kv_pos; llama.input_ids[:m_kv_pos] = self._kv_input_ids[:m_kv_pos]; reused = True
			except Exception: reused = False
		if not reused:
			m_text, m_media, m_kv_pos = "", 0, 0; self.clear_kv_cache(); llama.reset(); llama._ctx.kv_cache_clear()
		if self.verbose: print(f"[KV CACHE] reused={reused} prefix_tokens={m_kv_pos} media_reused={m_media}/{len(image_urls)}", file=sys.stderr)
		try:
			if text.startswith(pre_gen_text):
				dt, du = pre_gen_text[len(m_text):], image_urls[m_media:]
				if dt or du: self._eval_mtmd_segment(llama, dt, du, add_special=(m_kv_pos == 0))
				new_kv = llama.n_tokens; kept = [cp for cp in self._kv_checkpoints if cp[2] <= m_kv_pos] if reused else []
				if not kept or kept[-1][2] != new_kv: kept.append((pre_gen_text, len(image_urls), new_kv))
				self._kv_checkpoints, self._kv_urls, self._kv_input_ids = kept[-8:], tuple(image_urls), llama.input_ids[:new_kv].copy()
				gs = text[len(pre_gen_text):]
				if gs: self._eval_mtmd_segment(llama, gs, [], add_special=False)
			else:
				self.clear_kv_cache(); llama.reset(); llama._ctx.kv_cache_clear(); self._eval_mtmd_segment(llama, text, image_urls, add_special=True)
		except Exception: self.clear_kv_cache(); raise
		prompt = llama.input_ids[:llama.n_tokens].tolist()
		if response_format is not None and response_format["type"] == "json_object": grammar = _lcf._grammar_for_response_format(response_format)
		if functions is not None: tools = [{"type": "function", "function": fn} for fn in functions]
		if function_call is not None:
			if isinstance(function_call, str) and function_call in ("none", "auto"): tool_choice = function_call
			elif isinstance(function_call, dict) and "name" in function_call: tool_choice = {"type": "function", "function": {"name": function_call["name"]}}
		tool = None
		if tool_choice is not None and isinstance(tool_choice, dict) and tools is not None:
			name = tool_choice["function"]["name"]; tool = next((t for t in tools if t["function"]["name"] == name), None)
			if tool is None: raise ValueError(f"Tool choice '{name}' not found in tools.")
			try: grammar = _lcf.llama_grammar.LlamaGrammar.from_json_schema(json.dumps(tool["function"]["parameters"]), verbose=llama.verbose)
			except Exception as e:
				if llama.verbose: print(str(e), file=sys.stderr)
				grammar = _lcf.llama_grammar.LlamaGrammar.from_string(_lcf.llama_grammar.JSON_GBNF, verbose=llama.verbose)
		res = llama.create_completion(prompt=prompt, temperature=temperature, top_p=top_p, top_k=top_k, min_p=min_p, typical_p=typical_p,
									  logprobs=top_logprobs if logprobs else None, stream=stream, stop=stop, seed=seed, max_tokens=max_tokens,
									  presence_penalty=presence_penalty, frequency_penalty=frequency_penalty, repeat_penalty=repeat_penalty,
									  tfs_z=tfs_z, mirostat_mode=mirostat_mode, mirostat_tau=mirostat_tau, mirostat_eta=mirostat_eta,
									  model=model, logits_processor=logits_processor, grammar=grammar, logit_bias=logit_bias)
		return _lcf._convert_completion_to_chat_function(tool["function"]["name"], res, stream) if tool is not None else _lcf._convert_completion_to_chat(res, stream=stream)
def _probe_llama_backends():
	base = os.path.dirname(getattr(llama_cpp, "__file__", "") or "")
	flags = {"cuda": False, "vulkan": False, "hip": False, "sycl": False}
	if not base or not os.path.isdir(base): return flags
	for root, _, files in os.walk(base):
		for fn in files:
			low = fn.lower()
			if not low.endswith((".dll", ".so", ".dylib")): continue
			if "cuda" in low or "cublas" in low: flags["cuda"] = True
			if "vulkan" in low: flags["vulkan"] = True
			if "hip" in low or "roc" in low: flags["hip"] = True
			if "sycl" in low: flags["sycl"] = True
	return flags

def _probe_cuda_gpus():
	gpus, no_win = [], getattr(subprocess, "CREATE_NO_WINDOW", 0)
	try:
		out = subprocess.check_output(
			["nvidia-smi", "--query-gpu=index,name,memory.total,memory.free", "--format=csv,noheader,nounits"],
			stderr=subprocess.DEVNULL, creationflags=no_win, timeout=2.5, text=True
		)
		for line in out.splitlines():
			parts = [p.strip() for p in line.split(",")]
			if len(parts) >= 2 and parts[0].isdigit():
				try: mb = int(float(parts[2])) if len(parts) > 2 else 0
				except Exception: mb = 0
				try: fmb = int(float(parts[3])) if len(parts) > 3 else 0
				except Exception: fmb = 0
				gpus.append({"index": int(parts[0]), "name": parts[1], "vram_mb": mb, "free_mb": fmb, "backend": "CUDA", "igpu": False})
		if gpus: return gpus
	except Exception: pass
	try:
		nv = ctypes.WinDLL("nvcuda")
		nv.cuInit.argtypes, nv.cuInit.restype = [ctypes.c_uint], ctypes.c_int
		nv.cuDeviceGetCount.argtypes, nv.cuDeviceGetCount.restype = [ctypes.POINTER(ctypes.c_int)], ctypes.c_int
		nv.cuDeviceGet.argtypes, nv.cuDeviceGet.restype = [ctypes.POINTER(ctypes.c_int), ctypes.c_int], ctypes.c_int
		nv.cuDeviceGetName.argtypes, nv.cuDeviceGetName.restype = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int], ctypes.c_int
		mem_fn = getattr(nv, "cuDeviceTotalMem_v2", getattr(nv, "cuDeviceTotalMem", None))
		if mem_fn is not None: mem_fn.argtypes, mem_fn.restype = [ctypes.POINTER(ctypes.c_uint64), ctypes.c_int], ctypes.c_int
		if nv.cuInit(0) == 0:
			cnt = ctypes.c_int(0)
			if nv.cuDeviceGetCount(ctypes.byref(cnt)) == 0 and cnt.value > 0:
				for i in range(cnt.value):
					dev = ctypes.c_int(0)
					if nv.cuDeviceGet(ctypes.byref(dev), i) == 0:
						nbuf = ctypes.create_string_buffer(128)
						name = nbuf.value.decode("utf-8", errors="ignore").strip() if nv.cuDeviceGetName(nbuf, 128, dev.value) == 0 else f"CUDA GPU {i}"
						mb = 0
						if mem_fn is not None:
							tb = ctypes.c_uint64(0)
							if mem_fn(ctypes.byref(tb), dev.value) == 0: mb = int(tb.value // (1024 * 1024))
						gpus.append({"index": i, "name": name, "vram_mb": mb, "free_mb": 0, "backend": "CUDA", "igpu": False})
	except Exception: pass
	return gpus

def _probe_win_vram_map():
	no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0)
	reg_vram, wmi_list = {}, []
	try:
		import winreg
		base_key = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
		with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base_key) as bk:
			for i in range(32):
				try: sub = winreg.EnumKey(bk, i)
				except OSError: break
				if not sub.isdigit(): continue
				try:
					with winreg.OpenKey(bk, sub) as sk:
						desc, _ = winreg.QueryValueEx(sk, "DriverDesc")
						qw, _ = winreg.QueryValueEx(sk, "HardwareInformation.qwMemorySize")
						if isinstance(qw, (int, bytes)):
							val = int.from_bytes(qw, "little") if isinstance(qw, bytes) else int(qw)
							if val > 0: reg_vram[str(desc).strip().lower()] = int(val // (1024 * 1024))
				except OSError: pass
	except Exception: pass
	try:
		out = subprocess.check_output(
			["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress"],
			stderr=subprocess.DEVNULL, creationflags=no_win, timeout=3.0, text=True
		).strip()
		if out:
			raw = json.loads(out)
			items = [raw] if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
			skip_kw = ("microsoft basic", "virtual", "parsec", "remote", "rdp", "citrix", "meta", "vnc")
			for it in items:
				name = str((it or {}).get("Name", "")).strip()
				if not name or any(k in name.lower() for k in skip_kw): continue
				mb = reg_vram.get(name.lower(), 0)
				if mb <= 0:
					try: mb = int(int((it or {}).get("AdapterRAM") or 0) // (1024 * 1024))
					except Exception: mb = 0
				wmi_list.append((name, mb))
	except Exception: pass
	return reg_vram, wmi_list

def _match_vram_mb(name, reg_vram, wmi_list):
	low = str(name or "").strip().lower()
	if not low: return 0
	if low in reg_vram: return reg_vram[low]
	for rn, rm in reg_vram.items():
		if rn in low or low in rn: return rm
	for wn, wm in wmi_list:
		wl = wn.lower()
		if wl in low or low in wl: return wm
	return 0

def _looks_like_igpu(name):
	low = str(name or "").lower()
	return any(k in low for k in ("uhd graphics", "iris", "radeon(tm) graphics", "integrated", "vega "))

def _probe_vulkan_or_wmi_gpus():
	no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0)
	reg_vram, wmi_list = _probe_win_vram_map()
	gpus = []
	try:
		out = subprocess.check_output(["vulkaninfo", "--summary"], stderr=subprocess.DEVNULL, creationflags=no_win, timeout=2.5, text=True)
		cur = None
		for line in out.splitlines():
			s = line.strip()
			if s.startswith("GPU") and s.endswith(":"):
				idx_s = s[3:-1].strip()
				if idx_s.isdigit(): cur = {"index": int(idx_s), "name": f"GPU {idx_s}", "vram_mb": 0, "free_mb": 0, "backend": "Vulkan", "cpu": False, "igpu": False}; gpus.append(cur)
			elif cur is not None:
				if s.startswith("deviceName"): cur["name"] = s.split("=", 1)[-1].strip()
				elif s.startswith("deviceType"):
					up = s.upper()
					if "CPU" in up or "VIRTUAL" in up: cur["cpu"] = True
					elif "INTEGRATED" in up: cur["igpu"] = True
		gpus = [g for g in gpus if not g.get("cpu")]
		if gpus:
			for i, g in enumerate(gpus):
				g["index"] = i
				if g["vram_mb"] <= 0: g["vram_mb"] = _match_vram_mb(g["name"], reg_vram, wmi_list)
				if not g["igpu"]: g["igpu"] = _looks_like_igpu(g["name"])
			return gpus
	except Exception: pass
	for idx, (name, mb) in enumerate(wmi_list):
		gpus.append({"index": idx, "name": name, "vram_mb": mb, "free_mb": 0, "backend": "GPU", "igpu": _looks_like_igpu(name)})
	return gpus

def _detect_llm_gpus():
	be = _probe_llama_backends()
	cuda_gpus = _probe_cuda_gpus()
	if be["cuda"] and not (be["vulkan"] or be["hip"] or be["sycl"]):
		return cuda_gpus
	if be["vulkan"] or be["hip"] or be["sycl"] or not cuda_gpus:
		other = _probe_vulkan_or_wmi_gpus()
		if other:
			if cuda_gpus:
				for g in other:
					gl = g["name"].lower()
					for cg in cuda_gpus:
						cn = cg["name"].lower()
						if cn in gl or gl in cn:
							if g["vram_mb"] <= 0: g["vram_mb"] = cg.get("vram_mb", 0)
							if g.get("free_mb", 0) <= 0: g["free_mb"] = cg.get("free_mb", 0)
							break
			return other
	return cuda_gpus

def _best_gpu_index(gpus):
	best_idx, best_score = 0, (-1, -1)
	for i, g in enumerate(gpus):
		score = (0 if g.get("igpu") else 1, int(g.get("vram_mb") or 0))
		if score > best_score: best_idx, best_score = i, score
	return best_idx

def _default_gpu_order(gpus):
	return [int(g["index"]) for g in sorted(gpus, key=lambda g: (1 if g.get("igpu") else 0, -int(g.get("vram_mb") or 0), int(g["index"])))]

def _estimate_llm_vram_mb(model_path, mmproj_path, n_ctx, swa_full, mmproj_on_gpu):
	try: model_mb = float(os.path.getsize(model_path)) / (1024.0 * 1024.0) if (model_path and os.path.isfile(model_path)) else 2500.0
	except Exception: model_mb = 2500.0
	try: mm_mb = float(os.path.getsize(mmproj_path)) / (1024.0 * 1024.0) if (mmproj_on_gpu and mmproj_path and os.path.isfile(mmproj_path)) else 0.0
	except Exception: mm_mb = 0.0
	kv_mb = (float(n_ctx) / 1000.0) * (32.0 if swa_full else 10.0) + (0.0 if swa_full else 160.0)
	return model_mb + kv_mb + 450.0, mm_mb

def _usable_gpu_mb(g, mm_mb=0.0, is_mmproj_dev=False):
	free_mb, tot_mb = float(g.get("free_mb") or 0), float(g.get("vram_mb") or 0)
	base = free_mb if free_mb > 0 else (tot_mb * 0.88 if tot_mb > 0 else (1024.0 if g.get("igpu") else 4096.0))
	headroom = max(350.0, base * 0.08)
	return max(0.0, base - headroom - ((mm_mb + 250.0) if is_mmproj_dev else 0.0))

def _compute_fill_split(gpus, order, model_path, mmproj_path, n_ctx, swa_full, mmproj_choice):
	by_idx = {int(g["index"]): g for g in gpus}
	mm_on_gpu = (mmproj_choice != "cpu")
	needed_mb, mm_mb = _estimate_llm_vram_mb(model_path, mmproj_path, n_ctx, swa_full, mm_on_gpu)
	mm_gid = int(mmproj_choice) if isinstance(mmproj_choice, int) else 0
	alloc = {int(g["index"]): 0.0 for g in gpus}
	rem = needed_mb
	for gid in order:
		g = by_idx.get(gid)
		if g is None or rem <= 0.0: continue
		cap = _usable_gpu_mb(g, mm_mb, mm_on_gpu and gid == mm_gid)
		take = min(rem, cap)
		if take > 0.0: alloc[gid] += take; rem -= take
	if rem > 0.0:
		cands = [gid for gid in order if gid in by_idx and not by_idx[gid].get("igpu")] or [gid for gid in order if gid in by_idx]
		ws = [max(512.0, float(by_idx[gid].get("vram_mb") or 1024.0)) for gid in cands]
		w_sum = sum(ws) or 1.0
		for gid, w in zip(cands, ws): alloc[gid] += rem * (w / w_sum)
	active = [gid for gid in order if alloc.get(gid, 0.0) > 1.0]
	main_gid = int(order[0]) if order else 0
	if len(active) <= 1:
		only_gid = active[0] if active else main_gid
		return "single", only_gid, None
	tot = sum(alloc.values()) or 1.0
	ratios = [round(alloc[int(g["index"])] / tot, 4) for g in gpus]
	return "layer", main_gid, ratios

class _LauncherModelPathsDialog(QtWidgets.QDialog):
	def __init__(self, parent, model_path, mmproj_path, n_ctx=_DEFAULT_LLM_N_CTX, swa_full=_DEFAULT_LLM_SWA_FULL):
		super().__init__(parent)
		self.model_path = str(model_path or _DEFAULT_LLM_MODEL_PATH)
		self.mmproj_path = str(mmproj_path or _DEFAULT_LLM_MMPROJ_PATH)
		self.n_ctx = max(4000, min(128000, int(n_ctx or _DEFAULT_LLM_N_CTX)))
		self.swa_full = bool(swa_full)
		self._drag_offset = None
		self.setWindowTitle("Model, MMPROJ & Context Settings")
		self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Dialog)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
		W, H = 500, 374
		self.setFixedSize(W, H)
		card = QtWidgets.QFrame(self); card.setGeometry(0, 0, W, H)
		card.setStyleSheet('QFrame { background-color: rgba(13, 14, 19, 250); border: 1px solid rgba(255, 115, 35, 185); border-radius: 12px; }')
		hdr = QtWidgets.QLabel(card); hdr.setGeometry(1, 1, W - 2, 34)
		hdr.setStyleSheet('background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(56, 20, 14, 240), stop:1 rgba(24, 20, 28, 240)); border-top-left-radius: 12px; border-top-right-radius: 12px; border-bottom: 1px solid rgba(255, 115, 35, 115);')
		tl = QtWidgets.QLabel("MODEL SETTINGS // PATHS & CONTEXT", hdr); tl.setGeometry(12, 0, W - 48, 34)
		tl.setStyleSheet('background: transparent; border: none; color: rgb(255, 185, 85); font: 700 8.5pt "Consolas";')
		xb = QtWidgets.QPushButton("✕", hdr); xb.setGeometry(W - 34, 4, 26, 26); xb.setCursor(Qt.CursorShape.PointingHandCursor); xb.clicked.connect(self.reject)
		xb.setStyleSheet('QPushButton { background-color: rgba(165, 35, 25, 180); color: rgb(255, 210, 190); border: 1px solid rgba(255, 100, 70, 130); border-radius: 5px; font: 700 9pt "Segoe UI"; }\nQPushButton:hover { background-color: rgb(225, 48, 36); color: white; }')
		ggufs = []
		if os.path.isdir("./Data/LLM"):
			for rt, _, fns in os.walk("./Data/LLM"):
				for fn in sorted(fns):
					if fn.lower().endswith(".gguf"):
						rel = os.path.relpath(os.path.join(rt, fn), ".").replace("\\", "/")
						if not rel.startswith("./"): rel = "./" + rel
						ggufs.append(rel)
		llm_cands = sorted(ggufs, key=lambda p: ("mmproj" in os.path.basename(p).lower(), p.lower()))
		mm_cands = sorted(ggufs, key=lambda p: ("mmproj" not in os.path.basename(p).lower(), p.lower()))
		cmb_css = ('QComboBox { background-color: rgba(20, 23, 31, 235); color: rgb(235, 238, 245); border: 1px solid rgba(255, 115, 35, 105); border-radius: 7px; padding: 4px 8px; font: 600 8.5pt "Consolas"; }\n'
				   'QComboBox:focus { border-color: rgb(255, 168, 45); }\n'
				   'QComboBox::drop-down { width: 22px; border: none; }\n'
				   'QComboBox QAbstractItemView { background-color: rgb(18, 20, 28); color: rgb(235, 238, 245); selection-background-color: rgba(165, 65, 22, 230); border: 1px solid rgba(255, 115, 35, 140); }')
		br_css = ('QPushButton { background-color: rgba(34, 38, 50, 235); color: rgb(255, 195, 115); border: 1px solid rgba(255, 115, 35, 120); border-radius: 7px; font: 700 8pt "Segoe UI"; }\n'
				  'QPushButton:hover { background-color: rgba(70, 36, 22, 240); border-color: rgb(255, 168, 45); color: white; }')
		def _fill_cmb(cmb, items, cur):
			seen = set()
			for p in ([cur] + items):
				if p and p not in seen: seen.add(p); cmb.addItem(p)
			cmb.setCurrentText(cur)
		lbl1 = QtWidgets.QLabel("LLM MODEL PATH (LLM_MODEL_PATH)", card); lbl1.setGeometry(16, 46, W - 32, 18)
		lbl1.setStyleSheet('background: transparent; border: none; color: rgb(255, 150, 55); font: 700 8pt "Consolas";')
		self.llm_cmb = QtWidgets.QComboBox(card); self.llm_cmb.setEditable(True); self.llm_cmb.setGeometry(16, 66, W - 114, 30); self.llm_cmb.setStyleSheet(cmb_css)
		_fill_cmb(self.llm_cmb, llm_cands, self.model_path)
		b1 = QtWidgets.QPushButton("BROWSE...", card); b1.setGeometry(W - 92, 66, 76, 30); b1.setCursor(Qt.CursorShape.PointingHandCursor); b1.setStyleSheet(br_css)
		self.llm_st = QtWidgets.QLabel("", card); self.llm_st.setGeometry(16, 98, W - 32, 16)
		lbl2 = QtWidgets.QLabel("MMPROJ PATH (LLM_MMPROJ_PATH)", card); lbl2.setGeometry(16, 124, W - 32, 18)
		lbl2.setStyleSheet('background: transparent; border: none; color: rgb(255, 150, 55); font: 700 8pt "Consolas";')
		self.mm_cmb = QtWidgets.QComboBox(card); self.mm_cmb.setEditable(True); self.mm_cmb.setGeometry(16, 144, W - 114, 30); self.mm_cmb.setStyleSheet(cmb_css)
		_fill_cmb(self.mm_cmb, mm_cands, self.mmproj_path)
		b2 = QtWidgets.QPushButton("BROWSE...", card); b2.setGeometry(W - 92, 144, 76, 30); b2.setCursor(Qt.CursorShape.PointingHandCursor); b2.setStyleSheet(br_css)
		self.mm_st = QtWidgets.QLabel("", card); self.mm_st.setGeometry(16, 176, W - 32, 16)
		def _upd_status():
			for cmb, st in ((self.llm_cmb, self.llm_st), (self.mm_cmb, self.mm_st)):
				p = cmb.currentText().strip()
				ok = bool(p) and os.path.isfile(p)
				st.setText("✓ File found" if ok else "✗ File not found at path")
				st.setStyleSheet(f'background: transparent; border: none; font: 600 7.5pt "Segoe UI"; color: {"rgb(110, 235, 160)" if ok else "rgb(255, 115, 95)"};')
		self._upd_status = _upd_status
		self.llm_cmb.currentTextChanged.connect(lambda *_: _upd_status())
		self.mm_cmb.currentTextChanged.connect(lambda *_: _upd_status())
		_upd_status()
		ctx_lbl = QtWidgets.QLabel("CONTEXT LENGTH (LLM_N_CTX)", card); ctx_lbl.setGeometry(16, 204, 260, 18)
		ctx_lbl.setStyleSheet('background: transparent; border: none; color: rgb(255, 150, 55); font: 700 8pt "Consolas";')
		self.ctx_val_lbl = QtWidgets.QLabel("", card); self.ctx_val_lbl.setGeometry(280, 204, W - 296, 18)
		self.ctx_val_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
		self.ctx_val_lbl.setStyleSheet('background: transparent; border: none; color: rgb(255, 222, 150); font: 700 8.5pt "Consolas";')
		self.ctx_slider = QtWidgets.QSlider(Qt.Orientation.Horizontal, card); self.ctx_slider.setGeometry(16, 226, W - 32, 22)
		self.ctx_slider.setRange(4, 128); self.ctx_slider.setSingleStep(2); self.ctx_slider.setPageStep(8)
		self.ctx_slider.setValue(max(4, min(128, int(round(self.n_ctx / 1000.0)))))
		self.ctx_slider.setStyleSheet(
			'QSlider::groove:horizontal { background: rgba(32, 36, 48, 235); height: 6px; border-radius: 3px; border: 1px solid rgba(255, 115, 35, 95); }'
			'QSlider::sub-page:horizontal { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(215, 75, 22), stop:1 rgb(255, 158, 45)); border-radius: 3px; }'
			'QSlider::handle:horizontal { background: rgb(255, 210, 120); border: 2px solid rgb(235, 95, 28); width: 14px; height: 14px; margin: -5px 0; border-radius: 8px; }'
			'QSlider::handle:horizontal:hover { background: white; border-color: rgb(255, 168, 45); }'
		)
		def _upd_ctx_lbl(v):
			self.ctx_val_lbl.setText(f"{int(v) * 1000:,} tokens")
		self.ctx_slider.valueChanged.connect(_upd_ctx_lbl)
		_upd_ctx_lbl(self.ctx_slider.value())
		ctx_hint = QtWidgets.QLabel("4k (Low VRAM) · 16k · 32k · 60k (Default) · 128k (High VRAM)", card); ctx_hint.setGeometry(16, 250, W - 32, 16)
		ctx_hint.setStyleSheet('background: transparent; border: none; color: rgb(155, 162, 178); font: 600 7.5pt "Segoe UI";')
		self.swa_chk = QtWidgets.QCheckBox("Full SWA KV Cache (swa_full) — higher VRAM, always keeps SWA rollbacks", card)
		self.swa_chk.setGeometry(16, 276, W - 32, 24); self.swa_chk.setChecked(self.swa_full); self.swa_chk.setCursor(Qt.CursorShape.PointingHandCursor)
		self.swa_chk.setStyleSheet(
			'QCheckBox { background: transparent; border: none; color: rgb(225, 228, 236); font: 600 8pt "Segoe UI"; spacing: 8px; }'
			'QCheckBox::indicator { width: 15px; height: 15px; border-radius: 4px; border: 1px solid rgba(255, 115, 35, 140); background: rgba(20, 23, 31, 235); }'
			'QCheckBox::indicator:checked { background: rgb(235, 110, 28); border-color: rgb(255, 195, 95); }'
		)
		def _browse(cmb, title):
			cur = cmb.currentText().strip()
			start_dir = os.path.dirname(cur) if (cur and os.path.exists(os.path.dirname(cur))) else ("./Data/LLM" if os.path.isdir("./Data/LLM") else ".")
			fn, _ = QtWidgets.QFileDialog.getOpenFileName(self, title, start_dir, "GGUF Models (*.gguf);;All Files (*)")
			if fn:
				try:
					abs_fn, abs_cwd = os.path.abspath(fn), os.path.abspath(".")
					if os.path.commonpath([abs_fn, abs_cwd]) == abs_cwd:
						fn = "./" + os.path.relpath(abs_fn, abs_cwd).replace("\\", "/")
					else:
						fn = abs_fn.replace("\\", "/")
				except Exception:
					fn = fn.replace("\\", "/")
				cmb.setCurrentText(fn)
		b1.clicked.connect(lambda: _browse(self.llm_cmb, "Select LLM GGUF Model"))
		b2.clicked.connect(lambda: _browse(self.mm_cmb, "Select MMPROJ GGUF Model"))
		rst_btn = QtWidgets.QPushButton("RESET DEFAULTS", card); rst_btn.setGeometry(16, H - 48, 130, 32); rst_btn.setCursor(Qt.CursorShape.PointingHandCursor); rst_btn.setStyleSheet(br_css)
		def _reset():
			self.llm_cmb.setCurrentText(_DEFAULT_LLM_MODEL_PATH); self.mm_cmb.setCurrentText(_DEFAULT_LLM_MMPROJ_PATH); self.ctx_slider.setValue(_DEFAULT_LLM_N_CTX // 1000); self.swa_chk.setChecked(_DEFAULT_LLM_SWA_FULL)
		rst_btn.clicked.connect(_reset)
		can_btn = QtWidgets.QPushButton("CANCEL", card); can_btn.setGeometry(W - 224, H - 48, 96, 32); can_btn.setCursor(Qt.CursorShape.PointingHandCursor); can_btn.clicked.connect(self.reject); can_btn.setStyleSheet(br_css)
		sav_btn = QtWidgets.QPushButton("APPLY", card); sav_btn.setGeometry(W - 120, H - 48, 104, 32); sav_btn.setCursor(Qt.CursorShape.PointingHandCursor); sav_btn.clicked.connect(self._on_save)
		sav_btn.setStyleSheet('QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(225, 78, 24), stop:1 rgb(245, 138, 32)); color: rgb(14, 10, 8); border: 1px solid rgb(255, 195, 95); border-radius: 7px; font: 700 9pt "Segoe UI"; }\nQPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(245, 96, 36), stop:1 rgb(255, 158, 52)); }')
		hdr.mousePressEvent, hdr.mouseMoveEvent, hdr.mouseReleaseEvent = self._start_drag, self._do_drag, self._stop_drag
		if parent is not None:
			pg = parent.frameGeometry(); self.move(pg.center().x() - W // 2, pg.center().y() - H // 2)
	def _on_save(self):
		self.model_path = self.llm_cmb.currentText().strip() or _DEFAULT_LLM_MODEL_PATH
		self.mmproj_path = self.mm_cmb.currentText().strip() or _DEFAULT_LLM_MMPROJ_PATH
		self.n_ctx = int(self.ctx_slider.value()) * 1000
		self.swa_full = bool(self.swa_chk.isChecked())
		self.accept()
	def _start_drag(self, e):
		if e.button() == Qt.MouseButton.LeftButton: self._drag_offset = e.globalPosition().toPoint() - self.pos()
	def _do_drag(self, e):
		if self._drag_offset is not None: self.move(e.globalPosition().toPoint() - self._drag_offset)
	def _stop_drag(self, _e): self._drag_offset = None; _clamp_win_to_screen(self)

class _StartupLauncherDialog(QtWidgets.QDialog):
	def __init__(self, gpus):
		super().__init__()
		self.gpus = gpus
		self.gui_choice = "modern"
		best_pos = _best_gpu_index(gpus) if gpus else 0
		best_gid = int(gpus[best_pos]["index"]) if gpus else 0
		self.gpu_order = _default_gpu_order(gpus) if gpus else [0]
		self.gpu_choice = ("single", best_gid) if gpus else ("cpu", 0)
		self.mmproj_choice = best_gid if gpus else "cpu"
		self.llm_model_path = LLM_MODEL_PATH
		self.llm_mmproj_path = LLM_MMPROJ_PATH
		self.llm_n_ctx = LLM_N_CTX
		self.llm_swa_full = LLM_SWA_FULL
		self._drag_offset = None
		self.setWindowTitle("Somalyvia — Launcher Configuration")
		self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
		if os.path.exists("Data/IMG/I1.png"): self.setWindowIcon(QIcon("Data/IMG/I1.png"))
		W = 500
		is_multi_gpu = len(gpus) > 1
		n_gpu_opts = (len(gpus) + 3) if is_multi_gpu else 1
		gpu_opt_h = (32 if len(gpus) >= 4 else (36 if len(gpus) >= 3 else 40)) if is_multi_gpu else 38
		main_gpu_h = (18 + 32 + 10) if is_multi_gpu else 0
		mmproj_h = (18 + 32 + 10) if is_multi_gpu else 0
		H = 34 + 36 + 20 + (2 * 52 + 6) + 12 + 20 + (n_gpu_opts * gpu_opt_h + max(0, n_gpu_opts - 1) * 5) + 10 + main_gpu_h + mmproj_h + 12 + 48
		self.setFixedSize(W, H)
		card = QtWidgets.QFrame(self); card.setGeometry(0, 0, W, H)
		card.setStyleSheet('QFrame { background-color: rgba(13, 14, 19, 246); border: 1px solid rgba(255, 115, 35, 165); border-radius: 12px; }')
		hdr = QtWidgets.QLabel(card); hdr.setGeometry(1, 1, W - 2, 34)
		hdr.setStyleSheet('background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(56, 20, 14, 240), stop:1 rgba(24, 20, 28, 240)); border-top-left-radius: 12px; border-top-right-radius: 12px; border-bottom: 1px solid rgba(255, 115, 35, 115);')
		tl = QtWidgets.QLabel("SOMALYVIA // LAUNCH CONFIGURATION", hdr); tl.setGeometry(12, 0, W - 48, 34)
		tl.setStyleSheet('background: transparent; border: none; color: rgb(255, 185, 85); font: 700 8.5pt "Consolas";')
		xb = QtWidgets.QPushButton("✕", hdr); xb.setGeometry(W - 34, 4, 26, 26); xb.setCursor(Qt.CursorShape.PointingHandCursor); xb.clicked.connect(self.reject)
		xb.setStyleSheet('QPushButton { background-color: rgba(165, 35, 25, 180); color: rgb(255, 210, 190); border: 1px solid rgba(255, 100, 70, 130); border-radius: 5px; font: 700 9pt "Segoe UI"; }\nQPushButton:hover { background-color: rgb(225, 48, 36); color: white; }')
		sub = QtWidgets.QLabel("Select your preferred GUI layout and GPU acceleration before loading Somalyvia:", card)
		sub.setGeometry(16, 40, W - 56, 32); sub.setWordWrap(True)
		sub.setStyleSheet('background: transparent; border: none; color: rgb(215, 220, 232); font: 600 9pt "Segoe UI";')
		self.paths_btn = QtWidgets.QPushButton("⚙", card)
		self.paths_btn.setGeometry(W - 34, 40, 26, 26)
		self.paths_btn.setCursor(Qt.CursorShape.PointingHandCursor)
		self.paths_btn.setStyleSheet('QPushButton { background-color: rgba(24, 27, 38, 230); color: rgb(255, 175, 75); border: 1px solid rgba(255, 115, 35, 125); border-radius: 6px; font: 700 11pt "Segoe UI Symbol"; padding: 0px; }\nQPushButton:hover { background-color: rgba(88, 38, 18, 240); border-color: rgb(255, 175, 55); color: white; }')
		self._refresh_paths_tooltip()
		self.paths_btn.clicked.connect(self._open_model_paths_dialog)
		gui_lbl = QtWidgets.QLabel("1. INTERFACE STYLE (GUI)", card); gui_lbl.setGeometry(16, 76, W - 32, 18)
		gui_lbl.setStyleSheet('background: transparent; border: none; color: rgb(255, 150, 55); font: 700 8pt "Consolas";')
		card_css = ('QPushButton {{ background-color: rgba(20, 23, 31, 230); color: rgb(235, 238, 245); border: 1px solid rgba(255, 115, 35, 85); border-radius: 8px; text-align: left; padding: 4px 12px; font: 600 8.5pt "Segoe UI"; }}\n'
					'QPushButton:hover {{ background-color: rgba(44, 26, 20, 235); border-color: rgba(255, 155, 50, 185); }}\n'
					'QPushButton:checked {{ background-color: rgba(105, 38, 16, 238); color: rgb(255, 242, 215); border: 2px solid rgb(255, 168, 45); font: 700 8.5pt "Segoe UI"; }}')
		self._gui_grp = QtWidgets.QButtonGroup(self); self._gui_grp.setExclusive(True)
		gui_opts = [
			("MODERN HUD (OVERHAUL)\nTranslucent glass dock · collapsible drawer · avatar cards · live controls", "modern", True),
			("CLASSIC GUI (ORIGINAL)\nOriginal layout · vertical icon sliders · red/black theme · 6-button dock", "classic", False),
		]
		y = 96
		for title, key, checked in gui_opts:
			btn = QtWidgets.QPushButton(title, card); btn.setGeometry(16, y, W - 32, 52)
			btn.setCheckable(True); btn.setChecked(checked); btn.setCursor(Qt.CursorShape.PointingHandCursor)
			btn.setStyleSheet(card_css); btn.clicked.connect(functools.partial(self._pick_gui, key))
			btn.mouseDoubleClickEvent = functools.partial(self._dbl_pick_gui, key)
			self._gui_grp.addButton(btn); y += 52 + 6
		y += 8
		gpu_title = f"2. GPU ACCELERATION ({len(gpus)} GPUS DETECTED)" if is_multi_gpu else "2. GPU ACCELERATION"
		gpu_lbl = QtWidgets.QLabel(gpu_title, card); gpu_lbl.setGeometry(16, y, W - 32, 18)
		gpu_lbl.setStyleSheet('background: transparent; border: none; color: rgb(255, 150, 55); font: 700 8pt "Consolas";')
		y += 20
		self._fill_btn = None
		self._order_btns = {}
		self._order_lbl = None
		if is_multi_gpu:
			self._gpu_grp = QtWidgets.QButtonGroup(self); self._gpu_grp.setExclusive(True)
			tot_mb = sum(max(0, int(g.get("vram_mb") or 0)) for g in gpus)
			gpu_opts = []
			for g in gpus:
				mb = int(g.get("vram_mb") or 0)
				vtxt = f"{mb / 1024.0:.1f} GB VRAM" if mb > 0 else "VRAM unknown"
				tag = " [iGPU]" if g.get("igpu") else (" [PRIMARY]" if (int(g["index"]) == best_gid and mb > 0) else "")
				gpu_opts.append((f"GPU {g['index']} — {g['name']}{tag}\n100% single-GPU offload · {vtxt}", ("single", int(g["index"])), int(g["index"]) == best_gid))
			both_lbl = "BOTH GPUs" if len(gpus) == 2 else f"ALL {len(gpus)} GPUs"
			tot_txt = f"{tot_mb / 1024.0:.1f} GB combined VRAM" if tot_mb > 0 else "proportional split"
			gpu_opts.append((f"USE {both_lbl} — FILL MAIN GPU FIRST\nPacks #1 GPU to safe capacity, spills remainder in order", ("split_fill", None), False))
			gpu_opts.append((f"USE {both_lbl} — AUTO-SPLIT BY VRAM\nBalances layers & KV cache · {tot_txt}", ("split_vram", None), False))
			eq_txt = "50 / 50 layer split" if len(gpus) == 2 else f"equal 1/{len(gpus)} layer split"
			gpu_opts.append((f"USE {both_lbl} — EQUAL SPLIT\nDistributes layers evenly ({eq_txt})", ("split_equal", None), False))
			for title, payload, checked in gpu_opts:
				btn = QtWidgets.QPushButton(title, card); btn.setGeometry(16, y, W - 32, gpu_opt_h)
				btn.setCheckable(True); btn.setChecked(checked); btn.setCursor(Qt.CursorShape.PointingHandCursor)
				btn.setStyleSheet(card_css); btn.clicked.connect(functools.partial(self._pick_gpu, payload))
				btn.mouseDoubleClickEvent = functools.partial(self._dbl_pick_gpu, payload)
				if payload[0] == "split_fill": self._fill_btn = btn
				self._gpu_grp.addButton(btn); y += gpu_opt_h + 5
			y += 5
			self._order_lbl = QtWidgets.QLabel("", card); self._order_lbl.setGeometry(16, y, W - 32, 18)
			self._order_lbl.setStyleSheet('background: transparent; border: none; color: rgb(255, 150, 55); font: 700 8pt "Consolas";')
			y += 18
			chip_css = ('QPushButton { background-color: rgba(20, 23, 31, 230); color: rgb(225, 228, 236); border: 1px solid rgba(255, 115, 35, 85); border-radius: 7px; padding: 3px 6px; font: 600 8pt "Segoe UI"; }\n'
						'QPushButton:hover { background-color: rgba(44, 26, 20, 235); border-color: rgba(255, 155, 50, 185); }\n'
						'QPushButton:checked { background-color: rgba(105, 38, 16, 238); color: rgb(255, 242, 215); border: 2px solid rgb(255, 168, 45); font: 700 8pt "Segoe UI"; }')
			swap_w = 50 if len(gpus) >= 3 else 0
			usable_w = W - 32 - (swap_w + 6 if swap_w else 0)
			ord_w = max(60, (usable_w - max(0, len(gpus) - 1) * 6) // len(gpus))
			for gi, g in enumerate(gpus):
				gid = int(g["index"])
				ob = QtWidgets.QPushButton("", card)
				ob.setGeometry(16 + gi * (ord_w + 6), y, ord_w, 30)
				ob.setCheckable(True); ob.setCursor(Qt.CursorShape.PointingHandCursor)
				ob.setToolTip(f"GPU {gid} — {g['name']}\nClick to set as #1 Main GPU (fill first)")
				ob.setStyleSheet(chip_css); ob.clicked.connect(functools.partial(self._promote_gpu, gid))
				self._order_btns[gid] = ob
			if len(gpus) >= 3:
				sw = QtWidgets.QPushButton("2↔3", card)
				sw.setGeometry(W - 16 - swap_w, y, swap_w, 30)
				sw.setCursor(Qt.CursorShape.PointingHandCursor)
				sw.setToolTip("Swap 2nd and 3rd GPU fill priority")
				sw.setStyleSheet(chip_css); sw.clicked.connect(self._swap_secondary_gpus)
			self._refresh_order_ui()
			y += 38
			mm_lbl = QtWidgets.QLabel("3. MMPROJ DEVICE (VISION / AUDIO PROJECTOR)", card); mm_lbl.setGeometry(16, y, W - 32, 18)
			mm_lbl.setStyleSheet('background: transparent; border: none; color: rgb(255, 150, 55); font: 700 8pt "Consolas";')
			y += 18
			mm_opts = [(f"GPU {g['index']} — {g['name']}", int(g["index"])) for g in gpus] + [("CPU (System RAM)", "cpu")]
			self._mm_grp = QtWidgets.QButtonGroup(self); self._mm_grp.setExclusive(True)
			mm_btn_w = max(60, (W - 32 - max(0, len(mm_opts) - 1) * 6) // len(mm_opts))
			for mi, (mlbl, mval) in enumerate(mm_opts):
				short_lbl = f"GPU {mval}" if isinstance(mval, int) else "CPU"
				mb_btn = QtWidgets.QPushButton(short_lbl, card)
				mb_btn.setToolTip(mlbl)
				mb_btn.setGeometry(16 + mi * (mm_btn_w + 6), y, mm_btn_w, 30)
				mb_btn.setCheckable(True); mb_btn.setChecked(mval == self.mmproj_choice); mb_btn.setCursor(Qt.CursorShape.PointingHandCursor)
				mb_btn.setStyleSheet(chip_css); mb_btn.clicked.connect(functools.partial(self._pick_mmproj, mval))
				self._mm_grp.addButton(mb_btn)
			y += 38
		elif gpus:
			mb = int(gpus[0].get("vram_mb") or 0)
			vtxt = f" · {mb / 1024.0:.1f} GB VRAM" if mb > 0 else ""
			badge = QtWidgets.QLabel(f"✓ GPU 0 — {gpus[0]['name']}{vtxt}\nSingle-GPU acceleration ready (100% offload)", card)
			badge.setGeometry(16, y, W - 32, gpu_opt_h)
			badge.setStyleSheet('background-color: rgba(18, 48, 28, 190); color: rgb(110, 240, 165); border: 1px solid rgba(74, 222, 128, 120); border-radius: 8px; padding: 4px 12px; font: 600 8.5pt "Segoe UI";')
			y += gpu_opt_h + 6
		else:
			badge = QtWidgets.QLabel("CPU Mode — LLM running via system RAM threads (no discrete GPU detected)", card)
			badge.setGeometry(16, y, W - 32, gpu_opt_h)
			badge.setStyleSheet('background-color: rgba(28, 30, 40, 190); color: rgb(215, 220, 232); border: 1px solid rgba(255, 150, 50, 100); border-radius: 8px; padding: 4px 12px; font: 600 8.5pt "Segoe UI";')
			y += gpu_opt_h + 6
		cancel_btn = QtWidgets.QPushButton("EXIT", card); cancel_btn.setGeometry(16, H - 48, 108, 34); cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor); cancel_btn.clicked.connect(self.reject)
		cancel_btn.setStyleSheet('QPushButton { background-color: rgba(22, 25, 34, 230); color: rgb(255, 190, 105); border: 1px solid rgba(255, 105, 35, 125); border-radius: 7px; font: 600 9pt "Segoe UI"; padding: 2px 6px; }\nQPushButton:hover { background-color: rgba(52, 26, 20, 235); border-color: rgb(255, 150, 45); color: rgb(255, 228, 180); }')
		go_btn = QtWidgets.QPushButton("LOAD & LAUNCH", card); go_btn.setGeometry(134, H - 48, W - 150, 34); go_btn.setCursor(Qt.CursorShape.PointingHandCursor); go_btn.clicked.connect(self.accept)
		go_btn.setStyleSheet('QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(225, 78, 24), stop:1 rgb(245, 138, 32)); color: rgb(14, 10, 8); border: 1px solid rgb(255, 195, 95); border-radius: 7px; font: 700 9.5pt "Segoe UI"; padding: 3px 8px; }\nQPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(245, 96, 36), stop:1 rgb(255, 158, 52)); }\nQPushButton:pressed { background-color: rgb(185, 60, 18); color: rgb(255, 235, 200); }')
		hdr.mousePressEvent, hdr.mouseMoveEvent, hdr.mouseReleaseEvent = self._start_drag, self._do_drag, self._stop_drag
		if (scr := QGuiApplication.primaryScreen()) is not None:
			ag = scr.availableGeometry(); self.move(ag.center().x() - W // 2, ag.center().y() - H // 2)
			_clamp_win_to_screen(self)
	def _refresh_order_ui(self):
		if not self._order_btns: return
		ranks = {gid: i + 1 for i, gid in enumerate(self.gpu_order)}
		for g in self.gpus:
			gid = int(g["index"]); mb = int(g.get("vram_mb") or 0); rk = ranks.get(gid, gid + 1)
			vtxt = f" ({mb / 1024.0:.0f}G)" if mb > 0 else ""
			ob = self._order_btns.get(gid)
			if ob is not None:
				ob.setText(f"#{rk} {'MAIN ' if rk == 1 else ''}GPU {gid}{vtxt}")
				ob.setChecked(rk == 1)
		ord_str = " → ".join(f"GPU {gid}" for gid in self.gpu_order)
		if self._order_lbl is not None:
			self._order_lbl.setText(f"MAIN GPU & FILL ORDER (CLICK TO SET #1):  {ord_str}")
		if self._fill_btn is not None:
			both_lbl = "BOTH GPUs" if len(self.gpus) == 2 else f"ALL {len(self.gpus)} GPUs"
			self._fill_btn.setText(f"USE {both_lbl} — FILL IN ORDER ({ord_str})\nPacks #1 GPU to safe VRAM first, spills remainder down the list")
	def _promote_gpu(self, gid, *_):
		gid = int(gid)
		self.gpu_order = [gid] + [x for x in self.gpu_order if x != gid]
		self._refresh_order_ui()
	def _swap_secondary_gpus(self, *_):
		if len(self.gpu_order) >= 3:
			self.gpu_order[1], self.gpu_order[2] = self.gpu_order[2], self.gpu_order[1]
			self._refresh_order_ui()
	def _refresh_paths_tooltip(self):
		self.paths_btn.setToolTip(f"Model Settings\nLLM: {self.llm_model_path}\nMMPROJ: {self.llm_mmproj_path}\nCTX: {self.llm_n_ctx:,} | SWA Full: {'ON' if self.llm_swa_full else 'OFF'}")
	def _open_model_paths_dialog(self):
		d = _LauncherModelPathsDialog(self, self.llm_model_path, self.llm_mmproj_path, self.llm_n_ctx, self.llm_swa_full)
		if d.exec() == QtWidgets.QDialog.DialogCode.Accepted:
			self.llm_model_path = d.model_path
			self.llm_mmproj_path = d.mmproj_path
			self.llm_n_ctx = d.n_ctx
			self.llm_swa_full = d.swa_full
			self._refresh_paths_tooltip()
			self._refresh_order_ui()
	def _pick_gui(self, key, *_): self.gui_choice = key
	def _dbl_pick_gui(self, key, _event): self.gui_choice = key; self.accept()
	def _pick_gpu(self, payload, *_):
		self.gpu_choice = payload
		if payload and payload[0] == "single" and payload[1] is not None:
			self._promote_gpu(int(payload[1]))
	def _dbl_pick_gpu(self, payload, _event): self._pick_gpu(payload); self.accept()
	def _pick_mmproj(self, mval, *_): self.mmproj_choice = mval
	def _start_drag(self, e):
		if e.button() == Qt.MouseButton.LeftButton: self._drag_offset = e.globalPosition().toPoint() - self.pos()
	def _do_drag(self, e):
		if self._drag_offset is not None: self.move(e.globalPosition().toPoint() - self._drag_offset)
	def _stop_drag(self, _e): self._drag_offset = None; _clamp_win_to_screen(self)

def _startup_launcher_dialog():
	global LLM_MODEL_PATH, LLM_MMPROJ_PATH, LLM_N_CTX, LLM_SWA_FULL, SYSTEM_PROMPT
	gpus = _detect_llm_gpus()
	# Re-index sequentially 0..N-1 so disabled GPUs don't leave a stale index=1
	for new_i, g in enumerate(gpus):
		g["index"] = new_i
	dlg = _StartupLauncherDialog(gpus)
	if dlg.exec() != QtWidgets.QDialog.DialogCode.Accepted:
		if _crash_log: _try(_crash_log.flush)
		sys.exit(0)
	LLM_MODEL_PATH = dlg.llm_model_path
	LLM_MMPROJ_PATH = dlg.llm_mmproj_path
	LLM_N_CTX = dlg.llm_n_ctx
	LLM_SWA_FULL = dlg.llm_swa_full
	SYSTEM_PROMPT = build_system_prompt(1, TTS_SPEAKER_ID)
	print(f"LLM CTX: {LLM_N_CTX:,} | SWA_FULL: {LLM_SWA_FULL}")
	sig_params = inspect.signature(Llama.__init__).parameters
	kw = {}
	if gpus and len(gpus) > 1:
		mode, idx = dlg.gpu_choice
		order = [gid for gid in (dlg.gpu_order or []) if 0 <= int(gid) < len(gpus)]
		for g in gpus:
			if int(g["index"]) not in order: order.append(int(g["index"]))
		main_gid = order[0] if order else 0
		if mode == "single" and idx is not None:
			if "main_gpu" in sig_params: kw["main_gpu"] = int(idx)
			if "split_mode" in sig_params: kw["split_mode"] = getattr(llama_cpp, "LLAMA_SPLIT_MODE_NONE", 0)
			gname = next((g["name"] for g in gpus if g["index"] == idx), f"GPU {idx}")
			print(f"LLM GPU OFFLOAD: Single GPU {idx} ({gname})")
		elif mode == "split_fill":
			sm_kind, fill_main, ratios = _compute_fill_split(gpus, order, LLM_MODEL_PATH, LLM_MMPROJ_PATH, LLM_N_CTX, LLM_SWA_FULL, dlg.mmproj_choice)
			if sm_kind == "single" or ratios is None:
				if "main_gpu" in sig_params: kw["main_gpu"] = int(fill_main)
				if "split_mode" in sig_params: kw["split_mode"] = getattr(llama_cpp, "LLAMA_SPLIT_MODE_NONE", 0)
				print(f"LLM GPU OFFLOAD: Fill-First fit on Single GPU {fill_main} -> {kw}")
			else:
				if "split_mode" in sig_params: kw["split_mode"] = getattr(llama_cpp, "LLAMA_SPLIT_MODE_LAYER", 1)
				if "main_gpu" in sig_params: kw["main_gpu"] = int(fill_main)
				if "tensor_split" in sig_params: kw["tensor_split"] = ratios
				print(f"LLM GPU OFFLOAD: Fill-First order {order} -> {kw}")
		else:
			if "split_mode" in sig_params: kw["split_mode"] = getattr(llama_cpp, "LLAMA_SPLIT_MODE_LAYER", 1)
			if "main_gpu" in sig_params: kw["main_gpu"] = int(main_gid)
			if "tensor_split" in sig_params:
				weights = [max(1.0, float(g.get("vram_mb") or 1024)) for g in gpus] if mode == "split_vram" else [1.0 for _ in gpus]
				w_sum = sum(weights) or 1.0
				kw["tensor_split"] = [round(w / w_sum, 4) for w in weights]
			print(f"LLM GPU OFFLOAD: Multi-GPU ({mode}, main={main_gid}) -> {kw}")
		print(f"MMPROJ OFFLOAD: {'CPU' if dlg.mmproj_choice == 'cpu' else f'GPU {dlg.mmproj_choice}'}")
	elif len(gpus) == 1:
		if "main_gpu" in sig_params: kw["main_gpu"] = 0
		if "split_mode" in sig_params: kw["split_mode"] = getattr(llama_cpp, "LLAMA_SPLIT_MODE_NONE", 0)
		print(f"LLM GPU OFFLOAD: Single GPU 0 ({gpus[0]['name']})")
	return dlg.gui_choice, kw, dlg.mmproj_choice

SELECTED_GUI_STYLE, _llm_gpu_kwargs, SELECTED_MMPROJ_GPU = _startup_launcher_dialog()
chat_handler = CachedGemma4ChatHandler(clip_model_path=LLM_MMPROJ_PATH, use_gpu=(SELECTED_MMPROJ_GPU != "cpu"), verbose=False, mmproj_gpu=SELECTED_MMPROJ_GPU)
llm = Llama(model_path=LLM_MODEL_PATH, chat_handler=chat_handler, n_gpu_layers=-1, n_ctx=LLM_N_CTX, n_batch=LLM_BATCH,
			swa_full=LLM_SWA_FULL, flash_attn=True, verbose=False, type_k=1, type_v=1, n_threads=4, n_threads_batch=4, **_llm_gpu_kwargs)
_NO_THINK_BIAS = {}
for _tok_str in (b"<|channel>", b"<|think|>"):
	_toks = llm.tokenize(_tok_str, add_bos=False, special=True)
	if len(_toks) == 1:
		_NO_THINK_BIAS[_toks[0]] = -100.0
print("LLM LOADED")
def _collect_code_consts(code_obj, out=None, seen=None):
	if out is None: out = []
	if seen is None: seen = set()
	if code_obj is None or id(code_obj) in seen: return out
	seen.add(id(code_obj))
	try:
		consts = getattr(code_obj, "co_consts", None)
	except Exception:
		return out
	if not consts:
		return out
	for c in consts:
		if isinstance(c, str): out.append(c)
		elif hasattr(c, "co_consts"): _collect_code_consts(c, out, seen)
	return out
def _detect_audio_mode(handler):
	cls_srcs, mod_srcs, seen = [], [], set()
	for cls in type(handler).__mro__:
		if cls is object: continue
		s = _try(inspect.getsource, cls)
		if s: cls_srcs.append(s)
		mod = inspect.getmodule(cls)
		if mod is not None and id(mod) not in seen:
			seen.add(id(mod)); ms = _try(inspect.getsource, mod)
			if ms: mod_srcs.append(ms)
	cs, ms = "\n".join(cls_srcs), "\n".join(mod_srcs)
	if not cs and not ms:
		c_consts, m_consts = [], []
		for cls in type(handler).__mro__:
			if cls is object: continue
			for v in cls.__dict__.values():
				fn = getattr(v, "__func__", getattr(v, "fget", v))
				code = getattr(fn, "__code__", None)
				if code is not None: _collect_code_consts(code, c_consts)
		for mod_id_cls in type(handler).__mro__:
			mod = inspect.getmodule(mod_id_cls)
			if mod is None or not hasattr(mod, "__dict__"): continue
			for v in list(vars(mod).values()):
				code = getattr(v, "__code__", None)
				if code is not None: _collect_code_consts(code, m_consts)
		if "audio_url" in c_consts: return "audio_url"
		if "image_url" in c_consts and "input_audio" not in c_consts: return "image_url"
		if "audio_url" in m_consts: return "audio_url"
		return "input_audio" if "input_audio" in c_consts else "image_url"
	if '"audio_url"' in cs or "'audio_url'" in cs: return "audio_url"
	if ('"image_url"' in cs or "'image_url'" in cs) and '"input_audio"' not in cs and "'input_audio'" not in cs: return "image_url"
	if '"audio_url"' in ms or "'audio_url'" in ms: return "audio_url"
	return "input_audio" if ('"input_audio"' in cs or "'input_audio'" in cs) else "image_url"
AUDIO_PAYLOAD_MODE = _detect_audio_mode(chat_handler)
MMPROJ_AUDIO_SUPPORTED = False
print("LLM AUDIO PAYLOAD MODE:", AUDIO_PAYLOAD_MODE)
try:
	import llama_cpp.mtmd_cpp as _mtmd_cpp
	_mc = getattr(chat_handler, "mtmd_ctx", None) or getattr(chat_handler, "_mtmd_ctx", None)
	if _mc is None and hasattr(chat_handler, "_init_mtmd_context"):
		_try(chat_handler._init_mtmd_context, llm)
		_mc = getattr(chat_handler, "mtmd_ctx", None) or getattr(chat_handler, "_mtmd_ctx", None)
	if _mc is not None and hasattr(_mtmd_cpp, "mtmd_support_audio"):
		MMPROJ_AUDIO_SUPPORTED = bool(_mtmd_cpp.mtmd_support_audio(_mc))
		print("MMPROJ AUDIO SUPPORT:", MMPROJ_AUDIO_SUPPORTED)
except Exception: pass
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".tga", ".psd", ".hdr", ".pic", ".pnm", ".ppm", ".pgm", ".tif", ".tiff")
AUDIO_EXTS, VIDEO_EXTS = (".mp3", ".wav", ".ogg", ".flac", ".opus"), (".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv", ".flv", ".m4v")
_PLAIN_TEXT_EXTS = (".txt", ".md", ".csv", ".tsv", ".json", ".yaml", ".yml", ".xml", ".html", ".htm", ".log", ".ini", ".cfg", ".toml", ".rst", ".tex", ".py", ".js", ".ts", ".cpp", ".c", ".h", ".java", ".cs", ".sql")
DOC_EXTS = (".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls", ".rtf", ".epub") + _PLAIN_TEXT_EXTS
AUDIO_CHUNK_SECONDS, AUDIO_TARGET_SR, MAX_AUDIO_CHUNKS, MAX_VIDEO_FRAMES = 29, 16000, 20, 400
VIDEO_USE_CONTACT_SHEET, VIDEO_GRID_COLS, VIDEO_GRID_ROWS, VIDEO_GRID_CELL_MAX, MAX_DOC_CHARS = True, 4, 4, 320, 40000
_MIME_MAP = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".bmp": "image/bmp"}
def _pil_to_png_uri(img):
	buf = io.BytesIO(); img.save(buf, format="PNG")
	return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
def _pil_to_jpeg_uri(img, quality=85):
	buf = io.BytesIO()
	if img.mode != "RGB": img = img.convert("RGB")
	img.save(buf, format="JPEG", quality=quality, optimize=False)
	return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
def image_to_base64_data_uri(file_path):
	mime = _MIME_MAP.get(os.path.splitext(file_path)[1].lower())
	if mime is not None:
		with open(file_path, "rb") as f: return f"data:{mime};base64,{base64.b64encode(f.read()).decode('utf-8')}"
	with Image.open(file_path) as img: return _pil_to_png_uri(img.convert("RGBA" if "A" in img.getbands() else "RGB"))
def _pcm_to_wav_base64(samples_int16, sample_rate):
	if samples_int16.ndim > 1: samples_int16 = np.mean(samples_int16, axis=1).astype(np.int16)
	buf = io.BytesIO()
	with wave.open(buf, "wb") as wf:
		wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(int(sample_rate)); wf.writeframes(samples_int16.tobytes())
	return base64.b64encode(buf.getvalue()).decode("utf-8")
def _make_audio_part(b64_data, audio_fmt="wav"):
	if AUDIO_PAYLOAD_MODE in ("audio_url", "image_url"): return {"type": AUDIO_PAYLOAD_MODE, AUDIO_PAYLOAD_MODE: {"url": f"data:audio/{audio_fmt};base64,{b64_data}"}}
	return {"type": "input_audio", "input_audio": {"data": b64_data, "format": audio_fmt}}
def audio_to_content_parts(file_path, chunk_seconds=AUDIO_CHUNK_SECONDS, max_chunks=MAX_AUDIO_CHUNKS):
	ext, fname = os.path.splitext(file_path)[1].lower(), os.path.basename(file_path)
	try:
		audio_data, sr = sf.read(file_path, dtype="float32", always_2d=False); samples = resample_mono(audio_data, sr, AUDIO_TARGET_SR)
		if len(samples) == 0: raise RuntimeError("Audio file is empty.")
		pcm16 = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
		total_sec, chunk_len, parts, used = int(round(len(pcm16) / float(AUDIO_TARGET_SR))), max(1, int(chunk_seconds * AUDIO_TARGET_SR)), [], 0
		for start in range(0, len(pcm16), chunk_len):
			chunk = pcm16[start:start + chunk_len]
			if len(chunk) == 0: continue
			parts.append(_make_audio_part(_pcm_to_wav_base64(chunk, AUDIO_TARGET_SR), "wav")); used += len(chunk)
			if len(parts) >= max_chunks: break
		if not parts: raise RuntimeError("No audio samples could be read.")
		note = ""
		if len(parts) > 1:
			shown = int(round(used / float(AUDIO_TARGET_SR)))
			note = f"[Audio '{fname}': {len(parts)} consecutive ~{chunk_seconds}s segments ({f'first {shown}s of ~{total_sec}s total' if used < len(pcm16) else f'~{total_sec}s total'}) from one continuous recording.]"
		return parts, note
	except Exception as e:
		if str(e) in ("Audio file is empty.", "No audio samples could be read."): raise
	if ext in (".mp3", ".wav", ".flac", ".ogg"):
		with open(file_path, "rb") as af: return [_make_audio_part(base64.b64encode(af.read()).decode("utf-8"), ext.lstrip("."))], ""
	raise RuntimeError(f"Unsupported audio format '{ext}'. Use .wav, .mp3, .flac, .ogg, or .opus.")
def doc_to_text(file_path, max_chars=MAX_DOC_CHARS):
	ext, text = os.path.splitext(file_path)[1].lower(), None
	if MarkItDown is not None:
		try:
			kw = {"enable_plugins": False} if "enable_plugins" in inspect.signature(MarkItDown.__init__).parameters else {}
			res = MarkItDown(**kw).convert(file_path); text = getattr(res, "text_content", None) or getattr(res, "markdown", None)
		except Exception:
			if ext not in _PLAIN_TEXT_EXTS: raise
	if text is None:
		if ext in _PLAIN_TEXT_EXTS:
			with open(file_path, "r", encoding="utf-8", errors="replace") as df: text = df.read()
		else: raise RuntimeError('Document files require markitdown (`pip install "markitdown[all]"`).')
	text = (text or "").strip()
	if not text: raise RuntimeError("No readable text could be extracted from document.")
	if len(text) > max_chars: text = text[:max_chars] + f"\n\n[Document truncated at {max_chars} characters; original length {len(text)} characters.]"
	return f"[Document: {os.path.basename(file_path)}]\n{text}"
def _extract_audio_parts_av(file_path: str, chunk_seconds: int = AUDIO_CHUNK_SECONDS, max_chunks: int = MAX_AUDIO_CHUNKS) -> list[dict]:
	if av is None: return []
	try:
		with av.open(file_path) as container:
			if not container.streams.audio: return []
			resampler, chunks, max_s, tot = av.AudioResampler(format="s16", layout="mono", rate=AUDIO_TARGET_SR), [], AUDIO_TARGET_SR * chunk_seconds * max_chunks, 0
			for frame in container.decode(audio=0):
				for r in resampler.resample(frame):
					arr = r.to_ndarray().flatten(); chunks.append(arr); tot += len(arr)
					if tot >= max_s: break
				if tot >= max_s: break
			if tot < max_s:
				for r in resampler.resample(None): arr = r.to_ndarray().flatten(); chunks.append(arr); tot += len(arr)
			if not chunks: return []
			pcm, cl = np.concatenate(chunks)[:max_s], AUDIO_TARGET_SR * chunk_seconds
			return [_make_audio_part(_pcm_to_wav_base64(pcm[s:s + cl], AUDIO_TARGET_SR), "wav")
					for s in range(0, len(pcm), cl) if len(pcm[s:s + cl]) > 0][:max_chunks]
	except Exception: return []
def _stamp_frame_label(tile_rgb, label):
	if not label: return
	font, sc = cv2.FONT_HERSHEY_SIMPLEX, max(0.36, min(0.55, tile_rgb.shape[1] / 640.0))
	(tw, th), bl = cv2.getTextSize(label, font, sc, 1)
	cv2.rectangle(tile_rgb, (0, 0), (min(tile_rgb.shape[1], tw + 8), min(tile_rgb.shape[0], th + bl + 6)), (0, 0, 0), -1)
	cv2.putText(tile_rgb, label, (4, th + 3), font, sc, (255, 255, 255), 1, cv2.LINE_AA)
def _shrink_video_frame(frame, max_side):
	h, w = frame.shape[:2]
	if max(h, w) > max_side:
		sc = float(max_side) / float(max(h, w))
		return cv2.resize(frame, (max(16, int(round(w * sc))), max(16, int(round(h * sc)))), interpolation=cv2.INTER_LINEAR)
	return frame
def video_to_content_parts(file_path, max_frames=MAX_VIDEO_FRAMES):
	if cv2 is None: raise RuntimeError("Video files require opencv-python (`pip install opencv-python`).")
	fname, cap = os.path.basename(file_path), cv2.VideoCapture(file_path)
	if not cap.isOpened(): raise RuntimeError(f"OpenCV could not open video: {file_path}")
	parts, grid_count, cols_used, rows_used = [], 0, 1, 1
	max_side = VIDEO_GRID_CELL_MAX if VIDEO_USE_CONTACT_SHEET else 448
	try:
		total_frames, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0), float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
		sampled = []
		if total_frames > 0:
			count = min(max_frames, total_frames)
			cur_idx = 0
			for idx in sorted({int(i * (total_frames - 1) / max(1, count - 1)) for i in range(count)}):
				if idx - cur_idx > 32:
					cap.set(cv2.CAP_PROP_POS_FRAMES, idx); ok, frame = cap.read(); cur_idx = idx + 1
				else:
					grabbed = True
					while cur_idx < idx:
						if not cap.grab(): grabbed = False; break
						cur_idx += 1
					if not grabbed: break
					ok, frame = cap.read(); cur_idx += 1
				if ok and frame is not None: sampled.append((_shrink_video_frame(frame, max_side), (idx / fps) if fps > 0 else None))
		else:
			raw_idx = 0
			while True:
				ok, frame = cap.read()
				if not ok or frame is None: break
				sampled.append((_shrink_video_frame(frame, max_side), (raw_idx / fps) if fps > 0 else None)); raw_idx += 1
			if len(sampled) > max_frames:
				step = len(sampled) / max_frames; sampled = [sampled[int(i * step)] for i in range(max_frames)]
		if not sampled: raise RuntimeError("No frames could be extracted from video.")
		n_s = len(sampled)
		if VIDEO_USE_CONTACT_SHEET and n_s > 1:
			cols_used, rows_used = (2, 2) if n_s <= 4 else ((3, 3) if n_s <= 9 else (VIDEO_GRID_COLS, VIDEO_GRID_ROWS))
			per_sheet = max(1, cols_used * rows_used)
			fh, fw = sampled[0][0].shape[:2]; sc = min(1.0, float(VIDEO_GRID_CELL_MAX) / float(max(fh, fw)))
			cw, ch = max(16, int(round(fw * sc))), max(16, int(round(fh * sc)))
			for bs in range(0, n_s, per_sheet):
				batch = sampled[bs:bs + per_sheet]; bc = min(cols_used, len(batch)); br = max(1, math.ceil(len(batch) / bc))
				canvas = np.zeros((br * ch, bc * cw, 3), dtype=np.uint8)
				for j, (fr, ts) in enumerate(batch):
					r, c = divmod(j, bc)
					tile = cv2.cvtColor(cv2.resize(fr, (cw, ch), interpolation=cv2.INTER_LINEAR), cv2.COLOR_BGR2RGB)
					_stamp_frame_label(tile, f"#{bs + j + 1}" + (f" {ts:.1f}s" if ts is not None else ""))
					canvas[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = tile
				parts.append({"type": "image_url", "image_url": {"url": _register_raw_rgb(canvas)}}); grid_count += 1
		else:
			for fr, _ in sampled:
				parts.append({"type": "image_url", "image_url": {"url": _register_raw_rgb(cv2.cvtColor(_shrink_video_frame(fr, 448), cv2.COLOR_BGR2RGB))}})
	finally: cap.release()
	if not parts: raise RuntimeError("No frames could be extracted from video.")
	audio_parts = _extract_audio_parts_av(file_path)
	if audio_parts: parts.extend(audio_parts); audio_status = f"with extracted audio track ({len(audio_parts)} segment{'s' if len(audio_parts) > 1 else ''})"
	else: audio_status = "no audio track"
	dur = f" (~{total_frames / fps:.1f}s)" if (total_frames > 0 and fps > 0) else ""
	note = (f"[Video '{fname}': {len(sampled)} chronological frames sampled evenly from one video{dur}, "
			f"packed into {grid_count} contact-sheet grid image{'s' if grid_count > 1 else ''} "
			f"(up to {cols_used}x{rows_used} tiles per image, read left-to-right then top-to-bottom, labeled #frame and timestamp); {audio_status}.]"
			if grid_count > 0 else f"[Video '{fname}': {len(sampled)} chronological frames sampled evenly from one video{dur}; {audio_status}.]")
	return parts, note
CURRENT_SYSTEM_PROMPT = SYSTEM_PROMPT
def set_system_prompt(prompt):
	global CURRENT_SYSTEM_PROMPT
	CURRENT_SYSTEM_PROMPT = prompt
	with llm_lock:
		if chat_history and chat_history[0].get("role") == "system": chat_history[0]["content"] = prompt
_LIVE_MSG_IDS, _LIVE_SILENT_PAIRS = set(), collections.deque()
def reset_chat_history():
	global chat_history
	if "chat_handler" in globals() and hasattr(chat_handler, "clear_kv_cache"): chat_handler.clear_kv_cache()
	with _RAW_RGB_LOCK: _RAW_RGB_STORE.clear()
	_LIVE_MSG_IDS.clear(); _LIVE_SILENT_PAIRS.clear()
	chat_history = [{"role": "system", "content": CURRENT_SYSTEM_PROMPT}] if CURRENT_SYSTEM_PROMPT.strip() else []
def _collapse_media_msg(msg, placeholder="[Earlier media omitted]"):
	content = msg.get("content")
	if isinstance(content, list):
		txt = " ".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text").strip()
		msg["content"] = f"{placeholder} {txt}".strip() if txt else placeholder
def trim_chat_history():
	global chat_history
	has_sys = bool(chat_history and chat_history[0].get("role") == "system")
	convo = chat_history[1 if has_sys else 0:][-MAX_HISTORY_MESSAGES:]
	live_turns, regular_media_turns = 0, 0
	for msg in reversed(convo):
		content = msg.get("content")
		if isinstance(content, list):
			if id(msg) in _LIVE_MSG_IDS:
				live_turns += 1
				if live_turns > LIVE_MAX_CONTEXT_TURNS: _collapse_media_msg(msg, "[Earlier live screen buffer omitted]")
			else:
				regular_media_turns += 1
				if regular_media_turns > MAX_HISTORY_IMAGES: _collapse_media_msg(msg, "[Earlier media omitted]")
	chat_history = ([chat_history[0]] if has_sys else []) + convo
	active_ids = {id(m) for m in chat_history}
	_LIVE_MSG_IDS.intersection_update(active_ids)
	_prune_raw_rgb_store(chat_history)
def _trim_for_ctx_overflow():
	global chat_history
	has_sys = bool(chat_history and chat_history[0].get("role") == "system")
	start = 1 if has_sys else 0
	stripped = False
	for i in range(start, max(start, len(chat_history) - 1)):
		if isinstance(chat_history[i].get("content"), list):
			_collapse_media_msg(chat_history[i], "[Trimmed for context budget]")
			stripped = True; break
	if not stripped and len(chat_history) > start + 2:
		del chat_history[start:start + 2]; stripped = True
	if stripped:
		if "chat_handler" in globals() and hasattr(chat_handler, "clear_kv_cache"): chat_handler.clear_kv_cache()
		_prune_raw_rgb_store(chat_history)
	return stripped
reset_chat_history()

#### HYBRID LIVE SCREEN + AUDIO COMMENTARY FEED ####
live_feed_active = False
live_feed_mic_enabled = True
live_hud_max_side = LIVE_HUD_MAX_SIDE
_live_mmproj_audio_ok = True
_live_frame_lock, _live_audio_lock = threading.Lock(), threading.Lock()
_live_mic_idle = threading.Event()
_live_mic_idle.set()
_live_motion_frames = collections.deque(maxlen=LIVE_RAW_BUFFER_MAX)
_live_audio_chunks = collections.deque(maxlen=max(16, LIVE_AUDIO_MAX_SAMPLES // 512))
_live_latest_hud = None
_live_latest_change_ts = 0.0
_live_audio_seq = 0
_live_last_spoken_ts = 0.0
_live_threads = []

def _resize_rgb_max(rgb_arr, max_side):
	h, w = rgb_arr.shape[:2]
	if max(h, w) <= max_side: return np.ascontiguousarray(rgb_arr, dtype=np.uint8)
	sc = float(max_side) / float(max(h, w))
	nw, nh = max(16, int(round(w * sc))), max(16, int(round(h * sc)))
	if cv2 is not None: return np.ascontiguousarray(cv2.resize(rgb_arr, (nw, nh), interpolation=cv2.INTER_AREA), dtype=np.uint8)
	return np.ascontiguousarray(np.asarray(Image.fromarray(rgb_arr).resize((nw, nh), Image.Resampling.BILINEAR)), dtype=np.uint8)

def _grab_screen_rgb(sct_inst=None):
	if sct_inst is not None:
		try:
			mon = sct_inst.monitors[1] if len(sct_inst.monitors) > 1 else sct_inst.monitors[0]
			raw = sct_inst.grab(mon)
			bgra = np.asarray(raw, dtype=np.uint8)
			return np.ascontiguousarray(bgra[:, :, 2::-1], dtype=np.uint8)
		except Exception: pass
	shot = ImageGrab.grab()
	if shot.mode != "RGB": shot = shot.convert("RGB")
	return np.ascontiguousarray(np.asarray(shot, dtype=np.uint8), dtype=np.uint8)

def _compute_frame_delta(rgb_arr, prev_tiny):
	if cv2 is not None:
		small = cv2.resize(rgb_arr, (64, 36), interpolation=cv2.INTER_AREA)
		tiny = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.int16)
	else:
		tiny = np.asarray(Image.fromarray(rgb_arr).resize((64, 36), Image.Resampling.BILINEAR).convert("L"), dtype=np.int16)
	if prev_tiny is None: return tiny, 99.0, 99.0
	diff = np.abs(tiny - prev_tiny)
	whole_diff = float(np.mean(diff))
	# Check HUD zones (top score banner + bottom left/right + center) so small HUD score changes trigger updates
	hud_zones = (diff[:8, 16:48], diff[27:, :18], diff[27:, 46:], diff[12:24, 22:42])
	hud_diff = max(float(np.mean(z)) for z in hud_zones)
	return tiny, whole_diff, hud_diff

_live_capture_proc = None
_live_capture_gen = 0

def _stop_capture_proc(proc):
	if proc is None: return
	if getattr(proc, "stdout", None) is not None: _try(proc.stdout.close)
	try:
		proc.wait(timeout=0.3)
		return
	except Exception: pass
	try:
		proc.terminate()
		proc.wait(timeout=0.3)
	except Exception: _try(proc.kill)

def _read_exact(stream, n):
	buf = bytearray()
	while len(buf) < n:
		chunk = stream.read(n - len(buf))
		if not chunk: return None
		buf.extend(chunk)
	return bytes(buf)

def _live_capture_worker():
	global _live_latest_hud, _live_latest_change_ts, _live_capture_proc
	my_gen = _live_capture_gen
	cf = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if sys.platform == "win32" else 0
	proc = None
	if getattr(sys, "frozen", False):
		worker_cmd = [sys.executable, "--capture-worker", str(LIVE_CAPTURE_FPS), str(int(live_hud_max_side)), str(LIVE_GRID_CELL_MAX)]
	else:
		_fallback_file = os.path.abspath(__file__) if "__file__" in globals() else ""
		script_path = os.path.abspath(sys.argv[0]) if (hasattr(sys, "argv") and sys.argv and os.path.exists(sys.argv[0])) else _fallback_file
		worker_cmd = [sys.executable, script_path, "--capture-worker", str(LIVE_CAPTURE_FPS), str(int(live_hud_max_side)), str(LIVE_GRID_CELL_MAX)]
	try:
		proc = subprocess.Popen(
			worker_cmd,
			stdout=subprocess.PIPE,
			stderr=subprocess.DEVNULL,
			stdin=subprocess.DEVNULL,
			bufsize=2 * 1024 * 1024,
			creationflags=cf
		)
		_live_capture_proc = proc
	except Exception as ex:
		print("Subprocess capture start failed, falling back to in-process capture:", ex)
		proc = None

	if proc is not None and proc.stdout is not None:
		hdr_sz = struct.calcsize("<cIdII")
		last_push_t = 0.0
		try:
			while live_feed_active and not closing and _live_capture_gen == my_gen and proc.poll() is None:
				hdr = _read_exact(proc.stdout, hdr_sz)
				if not hdr or len(hdr) < hdr_sz: break
				ptype, seq, ts, w, h = struct.unpack("<cIdII", hdr)
				plen = int(w) * int(h) * 3
				payload = _read_exact(proc.stdout, plen)
				if not payload or len(payload) < plen: break
				arr = np.frombuffer(payload, dtype=np.uint8).reshape((h, w, 3))
				now = time.monotonic()
				with _live_frame_lock:
					if ptype == b'H':
						_live_latest_hud = (ts, arr)
					elif ptype == b'M':
						_live_latest_change_ts = ts
						_live_motion_frames.append((ts, arr))
						last_push_t = ts
					elif ptype == b'T':
						if now - last_push_t >= 0.22:
							_live_motion_frames.append((ts, arr))
							last_push_t = now
		except Exception as e:
			print("Subprocess pipe read error:", e)
		finally:
			_stop_capture_proc(proc)
			if _live_capture_proc is proc: _live_capture_proc = None
		return

	# Fallback to in-process capture if subprocess couldn't be used
	sct = None
	if mss is not None:
		try: sct = mss.mss()
		except Exception: sct = None
	prev_tiny, last_push_t, period = None, 0.0, 1.0 / float(LIVE_CAPTURE_FPS)
	try:
		while live_feed_active and not closing and _live_capture_gen == my_gen:
			t0 = time.monotonic()
			try:
				rgb = _grab_screen_rgb(sct)
				tiny, whole_diff, hud_diff = _compute_frame_delta(rgb, prev_tiny)
				changed = (prev_tiny is None) or (whole_diff >= 1.7) or (hud_diff >= 2.3)
				prev_tiny = tiny
				tile_rgb = _resize_rgb_max(rgb, LIVE_GRID_CELL_MAX)
				hud_rgb = _resize_rgb_max(rgb, int(live_hud_max_side))
				now = time.monotonic()
				with _live_frame_lock:
					_live_latest_hud = (now, hud_rgb)
					if changed: _live_latest_change_ts = now
					if changed or (now - last_push_t >= 0.22):
						_live_motion_frames.append((now, tile_rgb))
						last_push_t = now
			except Exception as e:
				print("Live capture fallback error:", e)
				time.sleep(0.2)
			rem = period - (time.monotonic() - t0)
			if rem > 0.002: time.sleep(rem)
	finally:
		if sct is not None: _try(sct.close)

def _live_audio_worker():
	global _live_audio_seq
	def _push_chunk(pcm_i16):
		global _live_audio_seq
		if not live_feed_active or not live_feed_mic_enabled or closing: return
		if mic_state != 0 or _audio_out_active or (time.monotonic() < _audio_out_until): return
		with _live_audio_lock:
			_live_audio_seq += 1
			_live_audio_chunks.append((_live_audio_seq, time.monotonic(), np.asarray(pcm_i16, dtype=np.int16)))
	# Try sounddevice InputStream first (pauses cleanly when manual mic is active)
	try:
		def _sd_cb(indata, frames, time_info, status):
			if indata is not None and len(indata) > 0:
				_push_chunk(indata[:, 0] if indata.ndim > 1 else indata)
		while live_feed_active and not closing:
			if mic_state != 0 or not live_feed_mic_enabled:
				time.sleep(0.08); continue
			_live_mic_idle.clear()
			try:
				with sd.InputStream(samplerate=AUDIO_TARGET_SR, channels=1, dtype="int16", blocksize=512, callback=_sd_cb):
					while live_feed_active and not closing and mic_state == 0 and live_feed_mic_enabled:
						time.sleep(0.05)
			finally:
				_live_mic_idle.set()
		return
	except Exception:
		_live_mic_idle.set()
	# Fallback to PvRecorder if sounddevice stream fails
	while live_feed_active and not closing:
		if mic_state != 0 or not live_feed_mic_enabled:
			time.sleep(0.15); continue
		rec = None
		_live_mic_idle.clear()
		try:
			rec = PvRecorder(frame_length=512, device_index=-1)
			rec.start()
			while live_feed_active and not closing and mic_state == 0 and live_feed_mic_enabled:
				fr = rec.read()
				_push_chunk(fr)
		except Exception as e:
			print("Live audio capture error:", e)
			time.sleep(0.5)
		finally:
			if rec is not None: _try(rec.stop); _try(rec.delete)
			_live_mic_idle.set()

def _pack_live_contact_sheet(samples_with_ts, now_ts):
	n = len(samples_with_ts)
	if n <= 0: return None
	cols, rows = ((1, 1) if n == 1 else ((2, 2) if n <= 4 else ((3, 3) if n <= 9 else (LIVE_GRID_COLS, LIVE_GRID_ROWS))))
	fh, fw = samples_with_ts[0][1].shape[:2]
	sc = min(1.0, float(LIVE_GRID_CELL_MAX) / float(max(fh, fw)))
	cw, ch = max(16, int(round(fw * sc))), max(16, int(round(fh * sc)))
	canvas = np.zeros((rows * ch, cols * cw, 3), dtype=np.uint8)
	for j, (ts, fr) in enumerate(samples_with_ts[:cols * rows]):
		r, c = divmod(j, cols)
		if cv2 is not None:
			tile = cv2.resize(fr, (cw, ch), interpolation=cv2.INTER_AREA) if (fr.shape[1], fr.shape[0]) != (cw, ch) else fr.copy()
			_stamp_frame_label(tile, f"#{j + 1} -{max(0.0, now_ts - ts):.1f}s")
		else:
			tile = np.asarray(Image.fromarray(fr).resize((cw, ch), Image.Resampling.BILINEAR), dtype=np.uint8)
		canvas[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = tile
	return canvas

def _collect_live_audio_since(last_audio_seq):
	if not live_feed_mic_enabled: return last_audio_seq, None, ""
	with _live_audio_lock:
		if not _live_audio_chunks or _live_audio_seq <= last_audio_seq:
			return last_audio_seq, None, ""
		chunks = [arr for seq, _, arr in _live_audio_chunks if seq > last_audio_seq]
		new_seq = _live_audio_seq
	if not chunks: return new_seq, None, ""
	pcm = np.concatenate(chunks)
	if len(pcm) < 1600: return new_seq, None, ""
	rms = float(np.sqrt(np.mean(pcm.astype(np.float32) ** 2)))
	if rms < 110.0: return new_seq, None, ""
	# Run fast CPU Vosk recognition on the active speech slice
	transcript = ""
	try:
		boosted = np.clip(pcm.astype(np.int32) * 8, -32768, 32767).astype(np.int16)
		rec, parts = vosk.KaldiRecognizer(stt_model, AUDIO_TARGET_SR), []
		for i in range(0, len(boosted), 4000):
			if rec.AcceptWaveform(boosted[i:i + 4000].tobytes()) and (t := json.loads(rec.Result()).get("text", "")): parts.append(t)
		if ft := json.loads(rec.FinalResult()).get("text", ""): parts.append(ft)
		transcript = " ".join(parts).strip()
	except Exception:
		transcript = ""
	if not transcript and rms < 260.0: return new_seq, None, ""
	wav_pcm = pcm[-AUDIO_TARGET_SR * 10:] if len(pcm) > AUDIO_TARGET_SR * 10 else pcm
	return new_seq, (wav_pcm if (MMPROJ_AUDIO_SUPPORTED and _live_mmproj_audio_ok) else None), transcript

def _run_live_tick(motion_slice, hud_rgb, now_ts, wav_pcm, transcript, first_tick=False):
	global is_busy, _live_last_spoken_ts, _live_mmproj_audio_ok
	parts = []
	grid_rgb = _pack_live_contact_sheet(motion_slice, now_ts)
	if grid_rgb is not None and len(motion_slice) > 1:
		parts.append({"type": "image_url", "image_url": {"url": _register_raw_rgb(grid_rgb)}})
	parts.append({"type": "image_url", "image_url": {"url": _register_raw_rgb(hud_rgb)}})
	used_audio_part = False
	if wav_pcm is not None and MMPROJ_AUDIO_SUPPORTED and _live_mmproj_audio_ok:
		parts.append(_make_audio_part(_pcm_to_wav_base64(wav_pcm, AUDIO_TARGET_SR), "wav"))
		used_audio_part = True
	sec_since_spoken = max(0.0, now_ts - _live_last_spoken_ts)
	ctx_lines = [
		f"[LIVE SCREEN FEED | {'Initial snapshot' if first_tick else f'{sec_since_spoken:.0f}s since last spoken comment'}]",
		f"Image 1 is a {len(motion_slice)}-frame real-time motion strip from the last {LIVE_MOTION_WINDOW_SEC:.1f}s (sampled normal-speed snapshots, NOT slow-motion/slideshow); Image 2 is the live crisp current frame."
		if (grid_rgb is not None and len(motion_slice) > 1) else
		"Live high-resolution current screen frame attached."
	]
	if transcript: ctx_lines.append(f'[User live speech]: "{transcript}"')
	elif wav_pcm is not None: ctx_lines.append("[Recent microphone audio clip attached.]")
	if first_tick:
		ctx_lines.append("Live commentary just started. Acknowledge what you see right now in 1 short punchy sentence.")
	elif transcript or wav_pcm is not None:
		ctx_lines.append("Respond directly and briefly in 1-2 short natural sentences to what the user just said using what is on screen.")
	else:
		ctx_lines.append(
			"If something notable changed (new match/round event, score/HUD change, win/death, error/popup, app/page switch, or interesting action), "
			"reply in 1 short punchy sentence (max ~15 words) — never comment on frame rate or slideshows. If nothing notable changed, output ONLY [SILENT]."
		)
	user_msg = {"role": "user", "content": parts + [{"type": "text", "text": "\n".join(ctx_lines)}]}
	_LIVE_MSG_IDS.add(id(user_msg))
	with llm_lock:
		if not live_feed_active or closing:
			_LIVE_MSG_IDS.discard(id(user_msg)); _prune_raw_rgb_store(chat_history); return
		prev_hist = list(chat_history)
		chat_history.append(user_msg); trim_chat_history()
		is_busy = True; ui_bridge.send_sig.emit("🛑"); ui_bridge.status_sig.emit("LIVE THINKING", "thinking")
		stop_llm_event.clear()
		full_resp = buf = pending_head = ""
		decided_output, is_silent_reply = False, False
		try:
			for attempt in range(3):
				try:
					full_resp = buf = pending_head = ""
					decided_output = is_silent_reply = False
					for chunk in llm.create_chat_completion(messages=chat_history, temperature=0.7, top_p=0.95, top_k=40, min_p=0.05, repeat_penalty=1.1, max_tokens=100, stream=True, logit_bias=_NO_THINK_BIAS):
						if stop_llm_event.is_set() or closing or not live_feed_active: break
						tok = chunk["choices"][0].get("delta", {}).get("content", "")
						if not tok: continue
						if not full_resp:
							tok = tok.lstrip("_\r\n ")
							if not tok: continue
						full_resp += tok; buf += tok
						if not decided_output:
							pending_head += tok
							cleaned_head = _clean_model_output(pending_head).strip()
							if "[SILENT]" in cleaned_head.upper() or cleaned_head.upper() == "SILENT":
								is_silent_reply = True; break
							if len(cleaned_head) < 14 and "[" in cleaned_head and "]" not in cleaned_head:
								continue
							if len(cleaned_head) < 10 and "SILENT".startswith(cleaned_head.upper().lstrip("[")):
								continue
							buf = pending_head; pending_head = ""
							decided_output = True
							ui_bridge.log_sig.emit("----LIVE COMMENTARY----", 1)
							ui_bridge.status_sig.emit("LIVE SPEAKING", "speaking")
						while True:
							in_code = (full_resp.count("```") % 2 == 1) or (full_resp.count("'''") % 2 == 1)
							if "\n" in buf:
								part, buf = buf.split("\n", 1)
							else:
								mt, ms = TAG_FLUSH_PATTERN.search(buf), SENT_END_PATTERN.search(buf)
								if mt and (not ms or mt.end() <= ms.end()): part, buf = buf[:mt.end()], buf[mt.end():]
								elif ms: part, buf = buf[:ms.end()], buf[ms.end():]
								elif len(buf) >= 240:
									cut = next((buf.rfind(s, 0, 240) + len(s) for s in (", ", "; ", ": ", " ") if buf.rfind(s, 0, 240) > 0), 240)
									part, buf = buf[:cut], buf[cut:]
								else: break
							if part.strip(): emit_ai_text(part, in_code=in_code)
					break
				except Exception as e:
					es = str(e)
					if used_audio_part and ("audio" in es.lower() or "tokenize" in es.lower()):
						_live_mmproj_audio_ok = False; used_audio_part = False
						user_msg["content"] = [p for p in user_msg["content"] if p.get("type") in ("image_url", "text")]
						if hasattr(chat_handler, "clear_kv_cache"): chat_handler.clear_kv_cache()
						continue
					if "n_ctx" in es and _trim_for_ctx_overflow():
						continue
					raise
			if not is_silent_reply and not stop_llm_event.is_set() and not closing and live_feed_active:
				if pending_head.strip():
					cleaned_h = _clean_model_output(pending_head).strip()
					if "[SILENT]" in cleaned_h.upper() or cleaned_h.upper() == "SILENT":
						is_silent_reply = True
					else:
						buf = pending_head + buf
						if not decided_output:
							decided_output = True
							ui_bridge.log_sig.emit("----LIVE COMMENTARY----", 1)
							ui_bridge.status_sig.emit("LIVE SPEAKING", "speaking")
				if not is_silent_reply and buf.strip():
					emit_ai_text(buf, in_code=(full_resp.count("```") % 2 == 1) or (full_resp.count("'''") % 2 == 1))
			clean_final = _clean_model_output(full_resp).strip()
			if is_silent_reply or not clean_final or clean_final.upper() in ("[SILENT]", "SILENT"):
				# Keep only 1 rolling silent observation in history so context & RAM never overflow
				while len(_LIVE_SILENT_PAIRS) >= 1:
					old_u, old_a = _LIVE_SILENT_PAIRS.popleft()
					for m_old in (old_u, old_a):
						if m_old in chat_history: chat_history.remove(m_old)
						_LIVE_MSG_IDS.discard(id(m_old))
				if clean_final:
					a_msg = {"role": "assistant", "content": "[SILENT]"}
					chat_history.append(a_msg)
					_LIVE_SILENT_PAIRS.append((user_msg, a_msg))
				else:
					chat_history[:] = prev_hist; _LIVE_MSG_IDS.discard(id(user_msg))
				_prune_raw_rgb_store(chat_history)
			else:
				_live_last_spoken_ts = time.monotonic()
				chat_history.append({"role": "assistant", "content": full_resp})
				trim_chat_history()
		except Exception as e:
			chat_history[:] = prev_hist; _LIVE_MSG_IDS.discard(id(user_msg)); _prune_raw_rgb_store(chat_history)
			print("Live commentary error:", e); ui_bridge.log_sig.emit(f"Live Feed Error: {e}", 1)
		finally:
			is_busy = False
			if not closing:
				ui_bridge.send_sig.emit("✅")
				ui_bridge.status_sig.emit(f"LIVE {LIVE_CAPTURE_FPS} FPS" if live_feed_active else "READY", "live" if live_feed_active else "ready")

def _live_eval_worker():
	global _live_last_spoken_ts
	last_eval_t, last_seen_change_ts, last_audio_seq = 0.0, 0.0, 0
	first_tick = True
	_live_last_spoken_ts = time.monotonic()
	max_tiles = max(1, LIVE_GRID_COLS * LIVE_GRID_ROWS)
	while live_feed_active and not closing:
		time.sleep(0.2)
		if not live_feed_active or closing: break
		now = time.monotonic()
		tts_busy = tts_generating or (not tts_gen_queue.empty()) or (not tts_play_queue.empty())
		if is_busy or llm_lock.locked() or _audio_out_active or tts_busy or (now < _audio_out_until): continue
		with _live_frame_lock:
			hud_snap = _live_latest_hud
			change_ts = _live_latest_change_ts
			motion_copy = [item for item in _live_motion_frames if now - item[0] <= LIVE_MOTION_WINDOW_SEC]
		if hud_snap is None: continue
		audio_seq, wav_pcm, transcript = _collect_live_audio_since(last_audio_seq)
		has_speech = bool(transcript) or (wav_pcm is not None)
		has_visual_change = change_ts > last_seen_change_ts
		speak_cooldown_ok = (now - _live_last_spoken_ts) >= LIVE_SPEAK_COOLDOWN_SEC
		heartbeat_due = (now - last_eval_t >= LIVE_IDLE_HEARTBEAT_SEC) and speak_cooldown_ok
		min_wait = 0.25 if first_tick else (0.8 if has_speech else LIVE_TICK_MIN_SEC)
		if (now - last_eval_t) < min_wait: continue
		if not first_tick and not has_speech:
			if not speak_cooldown_ok or (not has_visual_change and not heartbeat_due):
				last_audio_seq = audio_seq; continue
		if len(motion_copy) > max_tiles:
			idxs = [int(i * (len(motion_copy) - 1) / max(1, max_tiles - 1)) for i in range(max_tiles)]
			motion_slice = [motion_copy[i] for i in idxs]
		else:
			motion_slice = motion_copy
		last_audio_seq = audio_seq
		last_seen_change_ts = change_ts
		last_eval_t = now
		was_first = first_tick; first_tick = False
		_run_live_tick(motion_slice, hud_snap[1], now, wav_pcm, transcript, first_tick=was_first)

def _restart_live_capture():
	global _live_capture_gen, _live_capture_proc, _live_latest_hud
	if not live_feed_active or closing: return
	_live_capture_gen += 1
	proc = _live_capture_proc
	_live_capture_proc = None
	_stop_capture_proc(proc)
	with _live_frame_lock: _live_latest_hud = None
	t_cap = threading.Thread(target=_live_capture_worker, daemon=True)
	_live_threads.append(t_cap)
	t_cap.start()

def live_feed_toggle(force_state=None):
	global live_feed_active, _live_latest_hud, _live_latest_change_ts, _live_audio_seq, _live_threads, _live_capture_proc
	if closing and force_state is not False: return
	target = (not live_feed_active) if force_state is None else bool(force_state)
	if target == live_feed_active: return
	if target:
		with _live_frame_lock:
			_live_motion_frames.clear(); _live_latest_hud = None; _live_latest_change_ts = 0.0
		with _live_audio_lock:
			_live_audio_chunks.clear(); _live_audio_seq = 0
		live_feed_active = True
		ui_bridge.live_sig.emit(True)
		ui_bridge.status_sig.emit(f"LIVE {LIVE_CAPTURE_FPS} FPS", "live")
		t_cap = threading.Thread(target=_live_capture_worker, daemon=True)
		t_aud = threading.Thread(target=_live_audio_worker, daemon=True)
		t_evl = threading.Thread(target=_live_eval_worker, daemon=True)
		_live_threads = [t_cap, t_aud, t_evl]
		for t in _live_threads: t.start()
	else:
		live_feed_active = False
		stop_llm_event.set()
		if _live_capture_proc is not None:
			proc = _live_capture_proc; _live_capture_proc = None
			_stop_capture_proc(proc)
		with _live_frame_lock:
			_live_motion_frames.clear(); _live_latest_hud = None
		with _live_audio_lock:
			_live_audio_chunks.clear()
		ui_bridge.live_sig.emit(False)
		if not is_busy: ui_bridge.status_sig.emit("READY", "ready")

#### INPUT / OUTPUT, TAG PARSING & CHAT WORKER ####
def enqueue_speech_and_tags(text_chunk):
	text_chunk = _TTS_CTRL_STRIP_RE.sub("", text_chunk)
	ep, segs = tts_epoch, TAG_PATTERN.split(text_chunk)
	for i in range(1, len(segs)):
		if segs[i] in (". ", "! ", "? "): segs[i - 1] = str(segs[i - 1]) + str(segs[i]); segs[i] = ""
		elif len(segs[i]) < 2: segs[i] = (segs[i] + ".") if segs[i].isalnum() else ""
	for seg in segs:
		if not seg or seg in (" ", "*", ". ", "! ", "? "): continue
		norm = seg.replace("(", "[").replace(")", "]")
		if norm in VALID_TAGS: tts_gen_queue.put((ep, "TAG", norm))
		else:
			clean = seg.replace("(", "").replace(")", "").replace("[", "").replace("]", "")
			if any(c.isalnum() for c in clean): tts_gen_queue.put((ep, "SPEECH", clean))
_OUTPUT_CLEANUPS = ((re.compile(r"<\|channel>thought.*?<channel\|>", re.DOTALL), ""), (re.compile(r"<\|/?(?:turn|thought|tool_call|tool_response)\|?>"), ""))
def _clean_model_output(text: str) -> str:
	for p, r in _OUTPUT_CLEANUPS: text = p.sub(r, text)
	return text
def emit_ai_text(chunk_text, in_code=None):
	chunk_text = _clean_model_output(chunk_text); clean_out = TAG_STRIP_PATTERN.sub("", chunk_text).rstrip("\r\n")
	if clean_out.strip(): ui_bridge.log_sig.emit(clean_out, 3)
	is_code = (_in_box is not None) if in_code is None else bool(in_code)
	if not is_code and not _FENCE_RE.match(clean_out):
		vt2 = " ".join(_TTS_CTRL_STRIP_RE.sub("", chunk_text).strip().split())
		if vt2: enqueue_speech_and_tags(vt2)
def parse_media_command(raw_line, prefix):
	rest = raw_line[len(prefix):].strip()
	if not rest: return None, ""
	if rest.startswith('"') and (eq := rest.find('"', 1)) != -1: return rest[1:eq], rest[eq + 1:].strip()
	if os.path.exists(rest.strip('"')): return rest.strip('"'), ""
	parts = rest.split(" ", 1); return parts[0].strip('"'), (parts[1].strip() if len(parts) > 1 else "")
def run_llm_chat(raw_input):
	global is_busy, _ati_streak
	raw_input = raw_input.strip()
	is_ati_turn = (raw_input == "[ATI]")
	try:
		if raw_input in ("/clear", "/reset"):
			_ati_streak = 0
			ui_bridge.ati_stop_sig.emit(); stop_llm_event.set(); clear_tts_queues()
			with llm_lock: reset_chat_history()
			ui_bridge.log_sig.emit("AI READY", 1); return
		if raw_input in ("/gui", "/gui modern", "/gui overhaul", "/gui classic", "/gui original"):
			target = "classic" if raw_input in ("/gui classic", "/gui original") else ("modern" if raw_input in ("/gui modern", "/gui overhaul") else ("classic" if CURRENT_GUI_STYLE == "modern" else "modern"))
			ui_bridge.gui_sig.emit(target)
			ui_bridge.log_sig.emit(f"Switched GUI to {'Classic (Original)' if target == 'classic' else 'Modern HUD (Overhaul)'}.", 1); return
		if raw_input in ("/live", "/stream"):
			live_feed_toggle(); return
		media_parts, media_notes, doc_texts, prompt_lines, has_media, has_doc, used = [], [], [], [], False, False, set()
		for line in raw_input.splitlines():
			sline = line.strip()
			cmd = next((c for c in ("/image", "/audio", "/video", "/doc", "/screen") if sline == c or sline.startswith(c + " ")), None)
			if cmd is None: prompt_lines.append(line); continue
			used.add(cmd)
			if cmd == "/doc": has_doc = True
			else: has_media = True
			if cmd == "/screen":
				sp = sline[7:].strip()
				if sp: prompt_lines.append(sp)
				try:
					shot = ImageGrab.grab()
					if shot.mode not in ("RGB", "RGBA"): shot = shot.convert("RGB")
					shot.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
					media_parts.append({"type": "image_url", "image_url": {"url": _pil_to_png_uri(shot)}})
				except Exception as e: ui_bridge.log_sig.emit(f"Failed to capture screen: {e}", 1); return
				continue
			mpath, ip = parse_media_command(sline, cmd)
			if ip: prompt_lines.append(ip)
			if not mpath or not os.path.exists(mpath): ui_bridge.log_sig.emit(f"File not found: {mpath}", 1); return
			try:
				if cmd == "/image":
					media_parts.append({"type": "image_url", "image_url": {"url": image_to_base64_data_uri(mpath)}})
				elif cmd == "/audio":
					if not MMPROJ_AUDIO_SUPPORTED:
						media_notes.append(f"[Audio '{os.path.basename(mpath)}' skipped: audio projector disabled.]")
					else:
						ps, nt = audio_to_content_parts(mpath)
						media_parts.extend(ps)
						if nt: media_notes.append(nt)
				elif cmd == "/video":
					ps, nt = video_to_content_parts(mpath)
					media_parts.extend(ps)
					if nt: media_notes.append(nt)
				elif cmd == "/doc":
					doc_texts.append(doc_to_text(mpath))
			except Exception as e: ui_bridge.log_sig.emit(f"Failed to load {cmd[1:]}: {e}", 1); return
		if has_media:
			pt = "\n".join(prompt_lines).strip()
			if not pt and not doc_texts:
				pt = ("Listen to this audio and respond." if used == {"/audio"} else
					  "Describe what happens in this video." if "/video" in used else
					  "Describe what is on my screen." if ("/screen" in used and "/image" not in used) else "Describe what you see in this image.")
			user_msg = {"role": "user", "content": media_parts + [{"type": "text", "text": "\n\n".join(doc_texts + media_notes + ([pt] if pt else [])).strip()}]}
		elif has_doc:
			pt = "\n".join(prompt_lines).strip() or "Summarize or analyze this document."
			user_msg = {"role": "user", "content": "\n\n".join(doc_texts + [pt]).strip()}
		else: user_msg = {"role": "user", "content": raw_input}
		stop_llm_event.clear()
		with llm_lock:
			prev_hist = list(chat_history); chat_history.append(user_msg); trim_chat_history()
			ui_bridge.status_sig.emit("THINKING", "thinking")
			full_resp = buf = ""
			try:
				for attempt in range(3):
					try:
						full_resp = buf = ""
						for chunk in llm.create_chat_completion(messages=chat_history, temperature=0.7, top_p=0.95, top_k=40, min_p=0.05, repeat_penalty=1.1, max_tokens=LLM_BATCH, stream=True, logit_bias=_NO_THINK_BIAS):
							if stop_llm_event.is_set() or closing: break
							tok = chunk["choices"][0].get("delta", {}).get("content", "")
							if not tok: continue
							if not full_resp:
								tok = tok.lstrip("_\r\n.!?,;: ")
								if not tok: continue
								ui_bridge.status_sig.emit("SPEAKING", "speaking")
							full_resp += tok; buf += tok
							in_code = (full_resp.count("```") % 2 == 1) or (full_resp.count("'''") % 2 == 1)
							while True:
								if "\n" in buf:
									part, buf = buf.split("\n", 1)
									if in_code and not part.strip():
										ui_bridge.log_sig.emit("", 3)
										continue
								elif in_code: break
								else:
									mt, ms = TAG_FLUSH_PATTERN.search(buf), SENT_END_PATTERN.search(buf)
									if mt and (not ms or mt.end() <= ms.end()): part, buf = buf[:mt.end()], buf[mt.end():]
									elif ms: part, buf = buf[:ms.end()], buf[ms.end():]
									elif len(buf) >= 280:
										cut = next((buf.rfind(s, 0, 280) + len(s) for s in (", ", "; ", ": ", " ") if buf.rfind(s, 0, 280) > 0), 280)
										ob = buf.rfind("[", 0, cut)
										if ob > 0 and "]" not in buf[ob:cut]: cut = ob
										part, buf = buf[:cut], buf[cut:]
									else: break
								if part.strip(): emit_ai_text(part, in_code=in_code)
						if not full_resp.strip() and isinstance(user_msg.get("content"), list) and attempt < 2:
							txt_only = " ".join(p.get("text", "") for p in user_msg["content"] if isinstance(p, dict) and p.get("type") == "text").strip()
							user_msg["content"] = txt_only or "Hello! Introduce yourself and ask my name."
							if hasattr(chat_handler, "clear_kv_cache"): chat_handler.clear_kv_cache()
							continue
						break
					except Exception as ctx_err:
						es = str(ctx_err)
						if isinstance(user_msg.get("content"), list) and not full_resp.strip() and attempt < 2:
							txt_only = " ".join(p.get("text", "") for p in user_msg["content"] if isinstance(p, dict) and p.get("type") == "text").strip()
							user_msg["content"] = txt_only or "Hello! Introduce yourself and ask my name."
							if hasattr(chat_handler, "clear_kv_cache"): chat_handler.clear_kv_cache()
							continue
						if "n_ctx" in es and not full_resp.strip() and _trim_for_ctx_overflow():
							continue
						raise
				if buf.strip() and not stop_llm_event.is_set() and not closing:
					emit_ai_text(buf, in_code=(full_resp.count("```") % 2 == 1) or (full_resp.count("'''") % 2 == 1))
				if full_resp.strip():
					has_ati = bool(_ATI_TRAIL_RE.search(full_resp))
					stored_resp = _ATI_TRAIL_RE.sub("", full_resp).strip()
					cleaned_chk = _clean_model_output(stored_resp).strip().upper()
					if is_ati_turn and (not stored_resp or cleaned_chk in ("[SILENT]", "SILENT")):
						chat_history[:] = prev_hist; _ati_streak = 0
					elif stored_resp:
						chat_history.append({"role": "assistant", "content": stored_resp})
						if has_ati and not stop_llm_event.is_set() and not closing and not live_feed_active and _ati_streak < ATI_MAX_CHAIN:
							ui_bridge.ati_sched_sig.emit()
						else:
							_ati_streak = 0
					else:
						chat_history[:] = prev_hist
						if has_ati and not stop_llm_event.is_set() and not closing and not live_feed_active and _ati_streak < ATI_MAX_CHAIN:
							ui_bridge.ati_sched_sig.emit()
						else:
							_ati_streak = 0
				else: chat_history[:] = prev_hist; _ati_streak = 0
			except Exception as e:
				if not full_resp.strip(): chat_history[:] = prev_hist
				err = f"LLM Error: {e}"; print(err); ui_bridge.log_sig.emit(err, 1)
	finally:
		is_busy = False
		if not closing:
			ui_bridge.send_sig.emit("✅")
			ui_bridge.status_sig.emit(f"LIVE {LIVE_CAPTURE_FPS} FPS" if live_feed_active else "READY", "live" if live_feed_active else "ready")

#### LIVE2D INSTANCE, DISPATCH & SHUTDOWN ####
l2d_win, vrm_win = L2DWin(), None
active_win, render_mode, requested_render_mode = l2d_win, "2d", "2d"
def test_all_motions(model_json_path=None):
	global is_busy
	is_busy = True; ui_bridge.send_sig.emit("🛑"); ui_bridge.status_sig.emit("TESTING MOTIONS", "thinking"); stop_llm_event.clear()
	try:
		if render_mode == "3d" and vrm_win is not None:
			for c in list(vrm_win.clips):
				if closing or stop_llm_event.is_set(): return
				msg = f"TEST 3D MOTION: {c['name']}"; print(msg); ui_bridge.log_sig.emit(msg, 1)
				queue_live2d("motion", (c["name"], 0, 3)); time.sleep(1.5)
		else:
			with open(model_json_path or getattr(l2d_win, "current_model_path", MDL_PATHS[0]), "r", encoding="utf-8") as f:
				refs = json.load(f).get("FileReferences", {})
			for en in (e.get("Name") for e in refs.get("Expressions", []) if e.get("Name")):
				if closing or stop_llm_event.is_set(): return
				msg = f"TEST EXPR: {en}"; print(msg); ui_bridge.log_sig.emit(msg, 1); queue_live2d("expr", en); time.sleep(0.8)
			for grp, items in refs.get("Motions", {}).items():
				for idx, item in enumerate(items):
					if closing or stop_llm_event.is_set(): return
					msg = f"TEST MOTION: {grp}[{idx}] ({item.get('File', '')})"; print(msg); ui_bridge.log_sig.emit(msg, 1)
					queue_live2d("motion", (grp, idx, 3)); time.sleep(1.5)
		ui_bridge.log_sig.emit("TEST COMPLETE", 1)
	except Exception as e: print("TEST MOTIONS ERROR:", e); ui_bridge.log_sig.emit(f"TEST ERROR: {e}", 1)
	finally:
		is_busy = False
		if not closing:
			ui_bridge.send_sig.emit("✅")
			ui_bridge.status_sig.emit(f"LIVE {LIVE_CAPTURE_FPS} FPS" if live_feed_active else "READY", "live" if live_feed_active else "ready")
def dispatch_user_message(text, is_silent=False, show_ai_header=False):
	global _ati_streak
	text = str(text)
	if not text.strip(): return
	ui_bridge.ati_stop_sig.emit(); cmd = text.strip()
	if cmd != "[ATI]": _ati_streak = 0
	if cmd == "/exit": shutdown(); return
	if cmd == "/testmotions": threading.Thread(target=test_all_motions, daemon=True).start(); return
	if not is_silent: chat_win.log_box.append("----USER INPUT----", 1); chat_win.log_box.append(text, 2); chat_win.log_box.append("----AI RESPONSE----", 1)
	elif show_ai_header: chat_win.log_box.append("----AI RESPONSE----", 1)
	threading.Thread(target=run_llm_chat, args=(text,), daemon=True).start()
def toggle_stop():
	global is_busy
	if not is_busy: is_busy = True; ui_bridge.send_sig.emit("🛑")
	else: stop_llm_event.set()
def send_msg(text, is_silent=False, show_ai_header=False):
	if not str(text).strip(): return
	if not is_busy: chat_win.in_box.setEnabled(False); toggle_stop(); chat_win.in_box.setEnabled(True)
	dispatch_user_message(text, is_silent=is_silent, show_ai_header=show_ai_header)
def shutdown():
	global closing, live_feed_active, _live_capture_proc
	if closing: return
	closing = True; live_feed_active = False
	if (proc := globals().get("_live_capture_proc")) is not None:
		_live_capture_proc = None
		_stop_capture_proc(proc)
	ui_bridge.ati_stop_sig.emit(); stop_llm_event.set(); clear_tts_queues(reset_anim=False)
	_try(sd.stop)
	for tn in ("l2d_timer", "ati_timer"):
		if (t := globals().get(tn)) is not None: _try(t.stop)
	if (hk := globals().get("hotkey_listener")) is not None: _try(hk.stop)
	try: tts_gen_queue.put(None); tts_play_queue.put(None); _tts_gen_thread.join(timeout=0.25); _tts_play_thread.join(timeout=0.25)
	except Exception: pass
	for wo in (globals().get("vrm_win"), globals().get("l2d_win"), globals().get("active_win")):
		if wo is not None: _try(wo.cleanup, terminate_glfw=False)
	_try(glfw.terminate)
	for wn in ("cfg_win_modern", "cfg_win_classic", "cfg_win", "cr_win", "chat_win_modern", "chat_win_classic", "chat_win"):
		if (w := globals().get(wn)) is not None: _try(w.close)
	_try(_crash_log.flush); QtWidgets.QApplication.quit()

#### SETTINGS WINDOW (CLASSIC & MODERN) ####
def _cfg_scale_css_classic(pt):
	return (f'QPushButton {{ background-color: rgba(0, 85, 255, 150); color: rgb(255, 0, 0); border: 1px solid rgb(0, 140, 255); border-radius: 4px; font: 75 {pt}pt "MS Shell Dlg 2"; }}\n'
			"QPushButton:hover { background-color: rgba(0, 120, 255, 200); }\nQPushButton:checked, QPushButton:disabled { background-color: rgba(0, 85, 255, 220); border: 2px solid rgb(255, 165, 0); }")
def _cfg_mdl_css_classic(pt):
	return (f'QPushButton {{ background-color: rgb(26, 26, 26); color: rgb(255, 60, 60); border: 1px solid rgb(120, 0, 0); border-radius: 4px; font: 75 {pt}pt "MS Shell Dlg 2"; }}\n'
			"QPushButton:hover { background-color: rgb(60, 15, 15); border-color: rgb(255, 0, 0); }\nQPushButton:pressed { background-color: rgb(110, 0, 0); }\n"
			"QPushButton:checked { background-color: rgb(120, 28, 0); color: rgb(255, 220, 120); border: 2px solid rgb(255, 165, 0); }")
def _cfg_cmb_css_classic(pt):
	return (f'QComboBox {{ background-color: rgb(32, 32, 32); color: rgb(255, 165, 0); border: 1px solid rgb(200, 40, 40); border-radius: 4px; padding: 2px 22px 2px 6px; font: 75 {pt}pt "MS Shell Dlg 2"; }}\n'
			"QComboBox:hover { border-color: rgb(255, 80, 0); }\nQComboBox:disabled { background-color: rgb(20, 20, 20); color: rgb(130, 85, 40); border: 1px solid rgb(80, 0, 0); }\n"
			"QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 20px; border-left: 1px solid rgb(120, 0, 0); background-color: rgb(48, 12, 12); border-top-right-radius: 3px; border-bottom-right-radius: 3px; }\n"
			"QComboBox::down-arrow { width: 0px; height: 0px; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 6px solid rgb(255, 165, 0); }\n"
			"QComboBox::down-arrow:disabled { border-top-color: rgb(130, 85, 40); }\n"
			"QComboBox QAbstractItemView { background-color: rgb(20, 20, 20); color: rgb(255, 165, 0); selection-background-color: rgb(110, 0, 0); selection-color: rgb(255, 220, 120); border: 1px solid rgb(200, 40, 40); outline: 0px; }")
def _cfg_btn_css_classic(pt, checkable=False):
	chk = ("QPushButton:checked { background-color: rgb(140, 20, 10); color: rgb(255, 220, 120); border: 2px solid rgb(255, 165, 0); }\n" if checkable else "")
	return (f'QPushButton {{ background-color: rgb(26, 26, 26); color: rgb(255, 165, 0); border: 1px solid rgb(200, 40, 40); border-radius: 4px; font: 75 {pt}pt "MS Shell Dlg 2"; }}\n'
			"QPushButton:hover { background-color: rgb(60, 15, 15); border-color: rgb(255, 80, 0); }\nQPushButton:pressed { background-color: rgb(110, 0, 0); color: rgb(255, 220, 120); }\n"
			+ chk +
			"QPushButton:disabled { background-color: rgb(20, 20, 20); color: rgb(130, 85, 40); border: 1px solid rgb(80, 0, 0); }")
def _sl_css_classic(groove_h, handle_sz=40):
	half = handle_sz // 2
	return ("QSlider { padding: 0px; margin: 0px; }\n"
			f"QSlider::groove:vertical {{ background-color: rgba(58, 58, 58, 0); width: 2px; height: {groove_h}px; border-radius: 5px; top: {half}px; bottom: {half}px; }}\n"
			f"QSlider::handle:vertical {{ border-image: url(Data/IMG/8e.png); width: {handle_sz}px; height: {handle_sz}px; margin: -{half}px -{max(1, half - 1)}px; }}")
def _btn_css_classic(color, size=12, checked_mode=False):
	st = "checked" if checked_mode else "pressed"
	return (f'QPushButton {{ background-color: rgba(172, 172, 172, 0); font: 75 {size}pt "Terminal"; color: rgb({color}); border: 0.25px solid black; padding: 5px; border-radius: 5px; }}\n'
			f'QPushButton:{st} {{ background-color: rgba(70, 70, 70, 96); font: 75 {size}pt "Terminal"; color: rgb({color}); border: 0.25px solid black; padding: 5px; border-radius: 5px; }}')

def _cfg_scale_css(pt, rad=6):
	return (f'QPushButton {{ background-color: rgba(24, 27, 36, 220); color: rgb(208, 214, 228); border: 1px solid rgba(255, 120, 40, 85); border-radius: {rad}px; font: 600 {pt}pt "Consolas"; padding: 2px; }}\n'
			"QPushButton:hover { background-color: rgba(45, 32, 24, 235); border-color: rgb(255, 145, 45); color: rgb(255, 220, 160); }\n"
			"QPushButton:checked, QPushButton:disabled { background-color: rgba(215, 88, 20, 230); color: rgb(16, 12, 10); border: 1px solid rgb(255, 195, 95); font-weight: 700; }")
def _cfg_cmb_css(pt, rad=6):
	return (f'QComboBox {{ background-color: rgba(20, 23, 31, 235); color: rgb(255, 212, 145); border: 1px solid rgba(255, 110, 35, 120); border-radius: {rad}px; padding: 3px 22px 3px 8px; font: 600 {pt}pt "Segoe UI"; }}\n'
			"QComboBox:hover { border-color: rgb(255, 155, 55); }\n"
			"QComboBox:disabled { background-color: rgba(16, 18, 24, 180); color: rgb(115, 95, 80); border-color: rgba(120, 50, 30, 80); }\n"
			f"QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right; width: 22px; border-left: 1px solid rgba(255, 110, 35, 90); background-color: rgba(42, 22, 18, 210); border-top-right-radius: {rad}px; border-bottom-right-radius: {rad}px; }}\n"
			"QComboBox::down-arrow { width: 0px; height: 0px; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 6px solid rgb(255, 165, 50); }\n"
			"QComboBox::down-arrow:disabled { border-top-color: rgb(115, 95, 80); }\n"
			"QComboBox QAbstractItemView { background-color: rgb(18, 20, 28); color: rgb(255, 212, 145); selection-background-color: rgb(195, 78, 20); selection-color: rgb(255, 250, 240); border: 1px solid rgb(255, 120, 40); outline: 0px; }")
def _cfg_btn_css(pt, rad=6, primary=False, checked_amber=False):
	if primary:
		return (f'QPushButton {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(225, 78, 24), stop:1 rgb(245, 138, 32)); color: rgb(14, 10, 8); border: 1px solid rgb(255, 195, 95); border-radius: {rad}px; font: 700 {pt}pt "Segoe UI"; padding: 3px 8px; }}\n'
				"QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(245, 96, 36), stop:1 rgb(255, 158, 52)); }\n"
				"QPushButton:pressed { background-color: rgb(185, 60, 18); color: rgb(255, 235, 200); }\n"
				"QPushButton:disabled { background: rgb(35, 28, 26); color: rgb(120, 95, 85); border: 1px solid rgba(120, 60, 40, 90); }")
	chk = ("QPushButton:checked { background-color: rgba(215, 95, 24, 215); color: rgb(18, 12, 8); border: 1px solid rgb(255, 190, 90); font-weight: 700; }\n" if checked_amber else "")
	return (f'QPushButton {{ background-color: rgba(22, 25, 34, 230); color: rgb(255, 190, 105); border: 1px solid rgba(255, 105, 35, 125); border-radius: {rad}px; font: 600 {pt}pt "Segoe UI"; padding: 2px 6px; }}\n'
			"QPushButton:hover { background-color: rgba(52, 26, 20, 235); border-color: rgb(255, 150, 45); color: rgb(255, 228, 180); }\n"
			"QPushButton:pressed { background-color: rgba(120, 38, 16, 235); color: rgb(255, 240, 215); }\n"
			+ chk +
			"QPushButton:disabled { background-color: rgba(16, 18, 24, 170); color: rgb(110, 85, 65); border: 1px solid rgba(110, 45, 30, 75); }")

def _get_session_vol_ctl(win):
	if win._vol_ctl is not None: return win._vol_ctl
	try:
		for s in AudioUtilities.GetAllSessions():
			if s.Process and s.Process.pid == win._pid:
				win._vol_ctl = s._ctl.QueryInterface(ISimpleAudioVolume); return win._vol_ctl
	except Exception as e: print("Volume lookup error:", e)
	return None
def _set_session_app_volume(win, vx):
	ctl = _get_session_vol_ctl(win)
	if ctl is None: return
	try: ctl.SetMasterVolume(vx / 100.0, None)
	except Exception:
		win._vol_ctl = None; ctl = _get_session_vol_ctl(win)
		if ctl is not None: _try(ctl.SetMasterVolume, vx / 100.0, None)
def _sync_session_initial_volume(win, move_btn=False):
	if closing: return
	ctl = _get_session_vol_ctl(win)
	if ctl is not None:
		try:
			win.vol_btn.setText("🔇" if ctl.GetMute() else "🔊"); win.vol_sl.setValue(int(round(ctl.GetMasterVolume() * 100)))
			if move_btn and hasattr(win, "_move_vol_btn"): win._move_vol_btn()
			return
		except Exception: win._vol_ctl = None
	QtCore.QTimer.singleShot(500, functools.partial(_sync_session_initial_volume, win, move_btn))
def _toggle_session_mute(win):
	ctl = _get_session_vol_ctl(win)
	if ctl is None: return
	try: m = 1 if ctl.GetMute() == 0 else 0; ctl.SetMute(m, None); win.vol_btn.setText("🔇" if m else "🔊")
	except Exception: win._vol_ctl = None
def _handle_picked_media_file(win, file_name):
	if not file_name: return
	low = file_name.lower()
	for exts, cmd in ((AUDIO_EXTS, "/audio"), (VIDEO_EXTS, "/video"), (IMAGE_EXTS, "/image"), (DOC_EXTS, "/doc")):
		if low.endswith(exts): win.in_box.append(f'{cmd} "{file_name}"\n'); return
	try:
		with Image.open(file_name) as img: img.verify()
		win.in_box.append(f'/image "{file_name}"\n')
	except UnidentifiedImageError: print("Skipped: Selected file is not a supported image, audio, video, or document file.")
	except Exception as e: print(f"Error reading file: {e}")
def _pick_media_file_dialog(win):
	dlg = QtWidgets.QFileDialog(win, "Open File", "", "All Files (*.*)")
	dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose); dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
	dlg.setOption(QtWidgets.QFileDialog.Option.DontUseNativeDialog, False); dlg.fileSelected.connect(win._on_file_picked); dlg.open()
def _cfg_toggle_cfg_popup(chat_obj):
	global cfg_win
	if cfg_win is None: return
	if cfg_win.isVisible(): cfg_win.hide(); return
	anchor = chat_obj.cfg_btn.mapToGlobal(QPoint(chat_obj.cfg_btn.width(), 0))
	x, y = anchor.x() - cfg_win.width(), anchor.y(); scr = QGuiApplication.screenAt(anchor) or QGuiApplication.primaryScreen()
	if scr is not None:
		av_g = scr.availableGeometry()
		x, y = max(av_g.left(), min(x, av_g.right() - cfg_win.width() + 1)), max(av_g.top(), min(y, av_g.bottom() - cfg_win.height() + 1))
	cfg_win.move(x, y); cfg_win.show(); cfg_win.raise_(); cfg_win.activateWindow()
def _cfg_get_selected_vrm(win):
	if win.sel_vrm == 1: return str(VRM_PATHS[0])
	cp = win.m_cmb.currentData()
	if cp and os.path.exists(str(cp)): return str(cp)
	return str(VRM_PATHS[1]) if len(VRM_PATHS) > 1 else str(VRM_PATHS[0])
def _cfg_sync_all_toggles():
	high = int(live_hud_max_side) >= 1024
	mic_on = bool(live_feed_mic_enabled)
	live_on = bool(live_feed_active)
	cur_style = globals().get("CURRENT_GUI_STYLE", globals().get("SELECTED_GUI_STYLE", "modern"))
	cm, cc = globals().get("chat_win_modern"), globals().get("chat_win_classic")
	for cw in (globals().get("cfg_win_modern"), globals().get("cfg_win_classic")):
		if cw is None: continue
		if hasattr(cw, "hud_btn"):
			cw.hud_btn.setChecked(high)
			cw.hud_btn.setText("HUD: HIGH (1024px)" if high else "HUD: BAL (768px)")
		if hasattr(cw, "live_mic_btn"):
			cw.live_mic_btn.setChecked(mic_on)
			cw.live_mic_btn.setText("LIVE MIC: ON" if mic_on else "LIVE MIC: OFF")
		if hasattr(cw, "gui_btn"):
			cw.gui_btn.setText("GUI: CLASSIC" if cur_style == "classic" else "GUI: MODERN")
		if hasattr(cw, "set_live_visual"):
			cw.set_live_visual(live_on)
	if (cwm := globals().get("cfg_win_modern")) is not None and cm is not None:
		cwm.tint_btn.setText("GLASS: OBSIDIAN" if getattr(cm, "_dark_bg", True) else "GLASS: FROST")
	if (cwc := globals().get("cfg_win_classic")) is not None and cc is not None:
		cwc.tint_btn.setText("BOX: DARK" if getattr(cc, "_dark_bg", False) else "BOX: LIGHT")
def _cfg_toggle_hud_res(btn):
	global live_hud_max_side
	live_hud_max_side = 1024 if btn.isChecked() else 768
	_cfg_sync_all_toggles()
	if live_feed_active: _restart_live_capture()
def _cfg_toggle_live_mic(btn):
	global live_feed_mic_enabled
	live_feed_mic_enabled = bool(btn.isChecked())
	_cfg_sync_all_toggles()
def _cfg_toggle_gui_style(*_):
	switch_gui("classic" if CURRENT_GUI_STYLE == "modern" else "modern")
def _cfg_toggle_tint(*_):
	cw = globals().get("chat_win")
	if cw is None: return
	cw._dark_bg = not getattr(cw, "_dark_bg", _is_classic_gui() is False)
	cw._apply_styles(cw._scale_factor)
	_cfg_sync_all_toggles()
def _cfg_notify_mode_switch(win, is_3d):
	if is_3d:
		idx = win.cur_vrm
		m_name, img_id, _ = VRM_INFO[idx - 1]
		if idx == 2: m_name = f"{win.m_cmb.currentText()} (3D)"
		updates = [f"3D VRM model changed to {m_name}"]
	else:
		idx = win.cur_mdl
		m_name, img_id, _ = MODEL_INFO[idx - 1]
		updates = [f"display model changed to {m_name}"]
	prompt_parts, has_img, has_aud, v_lbl = [], False, False, None
	ip = f"Data/IMG/{img_id}.png"
	if os.path.exists(ip): prompt_parts.append(f"/image {ip}"); has_img = True
	pending_voice = getattr(win, "_pending_voice_update", None)
	win._pending_voice_update = None
	if pending_voice is not None:
		v_lbl, ap = pending_voice
		updates.append(f"voice changed to {v_lbl}")
		if ap: prompt_parts.append(f"/audio {ap}"); has_aud = True
	em = max(0, int((time.perf_counter() - T0) // 60))
	win._events.append(f"[{time.strftime('%I:%M %p').lstrip('0')}{f' (+{em}m later)' if em > 0 else ''}] {'; '.join(updates)}.")
	set_system_prompt(build_system_prompt(model_idx=win.cur_mdl, voice_sid=win.cur_sid, events=win._events, is_3d=is_3d, vrm_idx=win.cur_vrm))
	if closing or is_busy or llm_lock.locked(): return
	if pending_voice is not None:
		msg = ("Your display model and voice/accent have just been changed to the ones shown in this image and audio." if has_img and has_aud else
			   f"Your display model has just been changed to the one in this image, and your voice/accent has been changed to {v_lbl}." if has_img else
			   f"Your display model has just been changed to {m_name}, and your voice/accent has been changed to the one in this audio." if has_aud else
			   f"Your display model and voice/accent have just been changed to {m_name} and {v_lbl}.")
	else:
		msg = "Your display model has just been changed to the one in this image." if has_img else f"Your display model has just been changed to {m_name}."
	prompt_parts.append(msg); send_msg("\n".join(prompt_parts))
def _cfg_apply_changes(win):
	global TTS_SPEAKER_ID, TTS_LANG, requested_render_mode
	if closing or is_busy or llm_lock.locked(): return
	data = win.v_cmb.currentData()
	sid, lang, v_lbl = (int(data[0]) if data is not None else win.cur_sid), (str(data[1]) if data is not None else TTS_LANG), win.v_cmb.currentText()
	voice_changed = data is not None and sid != win.cur_sid
	if win.sel_mode != render_mode:
		if voice_changed:
			with _tts_cfg_lock: TTS_SPEAKER_ID, TTS_LANG = sid, lang
			win.cur_sid = sid
			ap = next((f"{pf}SID{sid}{ex}" for ex in (".ogg", ".wav") for pf in ("Data/AUD/", "") if os.path.exists(f"{pf}SID{sid}{ex}")), None)
			win._pending_voice_update = (v_lbl, ap)
		else:
			win._pending_voice_update = None
		requested_render_mode = win.sel_mode
		return
	is_3d = (render_mode == "3d" and vrm_win is not None); target_vrm = win.get_selected_vrm_path() if is_3d else None
	model_changed = (win.sel_vrm != win.cur_vrm or vrm_win.current_model_path != target_vrm) if is_3d else (win.sel_mdl != win.cur_mdl)
	if not model_changed and not voice_changed: return
	prompt_parts, updates, m_name, has_img, has_aud = [], [], (VRM_INFO[win.cur_vrm - 1][0] if is_3d else MODEL_INFO[win.cur_mdl - 1][0]), False, False
	if model_changed:
		if is_3d:
			idx = win.sel_vrm
			if vrm_win.switch_model(target_vrm):
				win.cur_vrm = idx; m_name, img_id, _ = VRM_INFO[idx - 1]
				if idx == 2: m_name = f"{win.m_cmb.currentText()} (3D)"
				updates.append(f"3D VRM model changed to {m_name}"); ip = f"Data/IMG/{img_id}.png"
				if os.path.exists(ip): prompt_parts.append(f"/image {ip}"); has_img = True
			else: model_changed = False
		else:
			idx = win.sel_mdl
			if l2d_win.switch_model(str(MDL_PATHS[idx - 1])):
				win.cur_mdl = idx; m_name, img_id, _ = MODEL_INFO[idx - 1]
				updates.append(f"display model changed to {m_name}"); ip = f"Data/IMG/{img_id}.png"
				if os.path.exists(ip): prompt_parts.append(f"/image {ip}"); has_img = True
			else: model_changed = False
	if voice_changed:
		with _tts_cfg_lock: TTS_SPEAKER_ID, TTS_LANG = sid, lang
		win.cur_sid = sid; updates.append(f"voice changed to {v_lbl}")
		ap = next((f"{pf}SID{sid}{ex}" for ex in (".ogg", ".wav") for pf in ("Data/AUD/", "") if os.path.exists(f"{pf}SID{sid}{ex}")), None)
		if ap: prompt_parts.append(f"/audio {ap}"); has_aud = True
	if not model_changed and not voice_changed: return
	em = max(0, int((time.perf_counter() - T0) // 60))
	win._events.append(f"[{time.strftime('%I:%M %p').lstrip('0')}{f' (+{em}m later)' if em > 0 else ''}] {'; '.join(updates)}.")
	set_system_prompt(build_system_prompt(model_idx=win.cur_mdl, voice_sid=win.cur_sid, events=win._events, is_3d=is_3d, vrm_idx=win.cur_vrm))
	if model_changed and voice_changed:
		msg = ("Your display model and voice/accent have just been changed to the ones shown in this image and audio." if has_img and has_aud else
			   f"Your display model has just been changed to the one in this image, and your voice/accent has been changed to {v_lbl}." if has_img else
			   f"Your display model has just been changed to {m_name}, and your voice/accent has been changed to the one in this audio." if has_aud else
			   f"Your display model and voice/accent have just been changed to {m_name} and {v_lbl}.")
	elif model_changed: msg = "Your display model has just been changed to the one in this image." if has_img else f"Your display model has just been changed to {m_name}."
	else: msg = "Your voice and accent have just been changed to the one in this audio." if has_aud else f"Your voice and accent have just been changed to {v_lbl}."
	prompt_parts.append(msg); send_msg("\n".join(prompt_parts))
def _cfg_play_voice_preview(win):
	global _preview_seq, _preview_active, _audio_out_active, _audio_out_until
	if closing or is_busy: return
	data = win.v_cmb.currentData()
	if data is not None: sid = int(data[0])
	else:
		with _tts_cfg_lock: sid = int(TTS_SPEAKER_ID)
	sample = VOICE_SFX_MAP.get(sid)
	if sample is None: print(f"Voice sample not loaded: Data/AUD/SID{sid}.ogg"); return
	samples, sr = sample
	with _preview_lock:
		_preview_seq += 1; seq = _preview_seq
		if _preview_active:
			with audio_lock: _try(sd.stop)
	def _play_preview():
		global _preview_active, _audio_out_active, _audio_out_until
		try:
			with audio_lock:
				if closing or is_busy: return
				with _preview_lock:
					if seq != _preview_seq: return
					_preview_active = True
				sd.stop()
				_audio_out_active = True
				if inited: queue_live2d("speaking_mouth", True)
				sd.play(samples, samplerate=float(sr), blocking=True)
		except Exception as e: print(f"Voice preview error (SID{sid}):", e)
		finally:
			_audio_out_active = False; _audio_out_until = time.monotonic() + 0.35
			with _preview_lock:
				is_latest = (seq == _preview_seq)
				if is_latest: _preview_active = False
			if is_latest and inited and not is_busy and not closing: queue_live2d("speaking_mouth", False); queue_live2d("mouth", 0.0)
	threading.Thread(target=_play_preview, daemon=True).start()

class _AvatarCardBtn(QtWidgets.QPushButton):
	def __init__(self, img_path, caption, tooltip="", parent=None):
		super().__init__(parent)
		self.setCheckable(True); self.setCursor(Qt.CursorShape.PointingHandCursor)
		if tooltip: self.setToolTip(tooltip)
		self._raw_pix = QPixmap(img_path) if (img_path and os.path.exists(img_path)) else QPixmap()
		self._caption = caption
		self.img_lbl = QtWidgets.QLabel(self); self.img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter); self.img_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
		self.cap_lbl = QtWidgets.QLabel(caption, self); self.cap_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter); self.cap_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
		self._apply_card_style(1.0)
	def _apply_card_style(self, factor):
		w, h = max(1, self.width()), max(1, self.height())
		cap_h = max(14, int(round(18 * factor)))
		pad = max(3, int(round(4 * factor)))
		rad = max(4, int(round(7 * factor)))
		pt = max(6, int(round(7.5 * factor)))
		self.img_lbl.setGeometry(pad, pad, max(1, w - 2 * pad), max(1, h - cap_h - 2 * pad))
		self.cap_lbl.setGeometry(pad, max(1, h - cap_h - pad // 2), max(1, w - 2 * pad), cap_h)
		self.cap_lbl.setStyleSheet(f'background: transparent; color: rgb(235, 200, 155); font: 600 {pt}pt "Segoe UI";')
		if not self._raw_pix.isNull() and self.img_lbl.width() > 4 and self.img_lbl.height() > 4:
			sp = self._raw_pix.scaled(self.img_lbl.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
			self.img_lbl.setPixmap(sp)
		else:
			self.img_lbl.setText(self._caption[:2].upper())
			self.img_lbl.setStyleSheet(f'background: transparent; color: rgb(255, 150, 55); font: 700 {max(8, int(round(13 * factor)))}pt "Consolas";')
		self.setStyleSheet(
			f'QPushButton {{ background-color: rgba(20, 23, 31, 225); border: 1px solid rgba(255, 110, 35, 70); border-radius: {rad}px; }}\n'
			f'QPushButton:hover {{ background-color: rgba(42, 26, 22, 235); border-color: rgba(255, 150, 50, 180); }}\n'
			f'QPushButton:checked {{ background-color: rgba(92, 34, 14, 235); border: 2px solid rgb(255, 168, 45); }}\n'
			f'QPushButton:disabled {{ background-color: rgba(15, 17, 23, 170); border-color: rgba(90, 45, 30, 55); }}'
		)

class _ModeToggleBtn(QtWidgets.QPushButton):
	def __init__(self, text="MODE: 2D", parent=None, compact_labels=False):
		super().__init__(text, parent)
		self._compact_labels = bool(compact_labels)
		self._is_3d, self._hovered, self._pressed = "3D" in text.upper(), False, False
		self._anim_pos = 1.0 if self._is_3d else 0.0
		self._anim = QtCore.QVariantAnimation(self)
		self._anim.setDuration(180); self._anim.setEasingCurve(QtCore.QEasingCurve.Type.OutCubic)
		self._anim.valueChanged.connect(self._on_anim)
		self.setCursor(Qt.CursorShape.PointingHandCursor); self.setToolTip("Select 2D Live2D or 3D VRM, then click APPLY")
	def _on_anim(self, val): self._anim_pos = float(val); self.update()
	def setText(self, text):
		super().setText(text); t3d = "3D" in str(text).upper()
		if t3d != self._is_3d:
			self._is_3d = t3d; self._anim.stop(); self._anim.setStartValue(self._anim_pos)
			self._anim.setEndValue(1.0 if t3d else 0.0); self._anim.start()
		else: self.update()
	def enterEvent(self, e): self._hovered = True; self.update(); super().enterEvent(e)
	def leaveEvent(self, e): self._hovered = self._pressed = False; self.update(); super().leaveEvent(e)
	def mousePressEvent(self, e):
		if e.button() == Qt.MouseButton.LeftButton: self._pressed = True; self.update()
		super().mousePressEvent(e)
	def mouseReleaseEvent(self, e): self._pressed = False; self.update(); super().mouseReleaseEvent(e)
	def paintEvent(self, event):
		p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
		w, h = float(self.width()), float(self.height())
		if w <= 2 or h <= 2: return
		t, en, c, pad = max(0.0, min(1.0, self._anim_pos)), self.isEnabled(), min(w, h) * 0.24, 1.5
		op = QtGui.QPainterPath()
		op.addPolygon(QtGui.QPolygonF([QtCore.QPointF(pad + c, pad), QtCore.QPointF(w - pad, pad), QtCore.QPointF(w - pad, h - pad - c),
									   QtCore.QPointF(w - pad - c, h - pad), QtCore.QPointF(pad, h - pad), QtCore.QPointF(pad, pad + c)]))
		op.closeSubpath()
		bg = QtGui.QLinearGradient(0, 0, 0, h)
		if self._compact_labels:
			bg.setColorAt(0.0, QColor(24, 16, 18) if en else QColor(18, 16, 16)); bg.setColorAt(1.0, QColor(10, 10, 12)); p.fillPath(op, bg)
		else:
			bg.setColorAt(0.0, QColor(24, 18, 22) if en else QColor(18, 16, 18)); bg.setColorAt(1.0, QColor(10, 11, 16)); p.fillPath(op, bg)
		p.save(); p.setClipPath(op); ip, hw = 3.0, (w - 6.0) * 0.5; px, sl = ip + t * hw, min(6.0, h * 0.16)
		pp = QtGui.QPainterPath()
		pp.addPolygon(QtGui.QPolygonF([
			QtCore.QPointF(px + (sl * 0.5 if t > 0.5 else 0.0), ip), QtCore.QPointF(px + hw + (0.0 if t > 0.5 else sl * 0.5), ip),
			QtCore.QPointF(px + hw - (0.0 if t > 0.5 else sl * 0.5), h - ip), QtCore.QPointF(px - (sl * 0.5 if t > 0.5 else 0.0), h - ip),
		])); pp.closeSubpath()
		if not en: r1, g1, b1, r2, g2, b2 = 60, 28, 22, 34, 18, 16
		elif self._compact_labels:
			r1, g1, b1 = int(165 + 60 * t), int(20 + 75 * t), int(16 - 16 * t)
			r2, g2, b2 = int(85 + 50 * t), int(8 + 20 * t), 8
			if self._pressed: r1, g1 = min(255, r1 + 25), min(255, g1 + 25)
		else:
			r1, g1, b1 = int(175 + 55 * t), int(38 + 68 * t), int(20 - 12 * t)
			r2, g2, b2 = int(95 + 45 * t), int(14 + 26 * t), 10
			if self._pressed: r1, g1 = min(255, r1 + 25), min(255, g1 + 25)
		ag = QtGui.QLinearGradient(px, 0, px + hw, h)
		ag.setColorAt(0.0, QColor(r1, g1, b1, 235)); ag.setColorAt(1.0, QColor(r2, g2, b2, 240)); p.fillPath(pp, ag)
		p.setPen(QtGui.QPen(QColor(255, 190, 90, 140 if en else 50), max(1.0, h * 0.03))); p.drawPath(pp)
		mx = w * 0.5; p.setPen(QtGui.QPen(QColor(255, 90, 40, 85), max(1.0, h * 0.028)))
		p.drawLine(QtCore.QPointF(mx + sl * 0.45, ip + 2), QtCore.QPointF(mx - sl * 0.45, h - ip - 2)); p.restore()
		if self._compact_labels:
			bc = QColor(90, 30, 25) if not en else (QColor(255, 165, 0) if self._hovered else (QColor(235, 120, 20) if self._is_3d else QColor(210, 45, 45)))
		else:
			bc = QColor(90, 35, 28) if not en else (QColor(255, 168, 45) if self._hovered else (QColor(235, 125, 30) if self._is_3d else QColor(215, 65, 45)))
		p.setPen(QtGui.QPen(bc, max(1.2, h * 0.038), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); p.drawPath(op)
		tk = max(3.0, c * 0.55); p.setPen(QtGui.QPen(QColor(255, 205, 100, 200 if en else 70), max(1.2, h * 0.04)))
		p.drawLine(QtCore.QPointF(w - pad - tk, pad), QtCore.QPointF(w - pad, pad)); p.drawLine(QtCore.QPointF(w - pad, pad), QtCore.QPointF(w - pad, pad + tk))
		p.drawLine(QtCore.QPointF(pad, h - pad - tk), QtCore.QPointF(pad, h - pad)); p.drawLine(QtCore.QPointF(pad, h - pad), QtCore.QPointF(pad + tk, h - pad))
		def _col(aw):
			if self._compact_labels:
				return QColor(125, 80, 50) if not en else QColor(int(120 + 135 * aw), int(65 + 160 * aw), int(65 + 65 * aw))
			return QColor(125, 85, 58) if not en else QColor(int(128 + 127 * aw), int(85 + 150 * aw), int(75 + 90 * aw))
		ic = max(6.0, h * 0.28)
		if self._compact_labels:
			f = QFont("MS Shell Dlg 2"); f.setPixelSize(max(7, int(round(h * 0.34)))); f.setWeight(QtGui.QFont.Weight.Bold); p.setFont(f)
			lx, ly, off = w * 0.25 - ic * 0.95, (h - ic) * 0.5, ic * 0.22
			p.setPen(QtGui.QPen(_col(1.0 - t), max(1.0, h * 0.036), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
			p.setBrush(Qt.BrushStyle.NoBrush); p.drawRect(QtCore.QRectF(lx + off, ly - off * 0.5, ic * 0.78, ic * 0.86))
			p.drawRect(QtCore.QRectF(lx, ly + off * 0.5, ic * 0.78, ic * 0.86))
			p.drawText(QtCore.QRectF(w * 0.25 - ic * 0.1, 0, w * 0.25, h), Qt.AlignmentFlag.AlignCenter, "2D")
			p.setPen(QtGui.QPen(_col(t), max(1.0, h * 0.036), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
			cx3, cy3, r = w * 0.75 - ic * 0.55, h * 0.5, ic * 0.54; dx, dy = r * 0.866, r * 0.5
			pts = [QtCore.QPointF(cx3, cy3 - r), QtCore.QPointF(cx3 + dx, cy3 - dy), QtCore.QPointF(cx3 + dx, cy3 + dy),
				   QtCore.QPointF(cx3, cy3 + r), QtCore.QPointF(cx3 - dx, cy3 + dy), QtCore.QPointF(cx3 - dx, cy3 - dy)]
			ctr = QtCore.QPointF(cx3, cy3); p.drawPolygon(QtGui.QPolygonF(pts))
			for pt in (pts[5], pts[1], pts[3]): p.drawLine(pt, ctr)
			p.drawText(QtCore.QRectF(w * 0.75 - ic * 0.05, 0, w * 0.25, h), Qt.AlignmentFlag.AlignCenter, "3D")
		else:
			f = QFont("Segoe UI"); f.setPixelSize(max(8, int(round(h * 0.34)))); f.setWeight(QtGui.QFont.Weight.Bold); p.setFont(f)
			lx, ly, off = w * 0.25 - ic * 1.15, (h - ic) * 0.5, ic * 0.22
			p.setPen(QtGui.QPen(_col(1.0 - t), max(1.0, h * 0.036), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
			p.setBrush(Qt.BrushStyle.NoBrush); p.drawRect(QtCore.QRectF(lx + off, ly - off * 0.5, ic * 0.78, ic * 0.86))
			p.drawRect(QtCore.QRectF(lx, ly + off * 0.5, ic * 0.78, ic * 0.86))
			p.drawText(QtCore.QRectF(w * 0.25 - ic * 0.2, 0, w * 0.30, h), Qt.AlignmentFlag.AlignCenter, "2D LIVE2D")
			p.setPen(QtGui.QPen(_col(t), max(1.0, h * 0.036), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
			cx3, cy3, r = w * 0.75 - ic * 0.95, h * 0.5, ic * 0.54; dx, dy = r * 0.866, r * 0.5
			pts = [QtCore.QPointF(cx3, cy3 - r), QtCore.QPointF(cx3 + dx, cy3 - dy), QtCore.QPointF(cx3 + dx, cy3 + dy),
				   QtCore.QPointF(cx3, cy3 + r), QtCore.QPointF(cx3 - dx, cy3 + dy), QtCore.QPointF(cx3 - dx, cy3 - dy)]
			ctr = QtCore.QPointF(cx3, cy3); p.drawPolygon(QtGui.QPolygonF(pts))
			for pt in (pts[5], pts[1], pts[3]): p.drawLine(pt, ctr)
			p.drawText(QtCore.QRectF(w * 0.75 - ic * 0.2, 0, w * 0.30, h), Qt.AlignmentFlag.AlignCenter, "3D VRM")

class _VoiceComboBox(QtWidgets.QComboBox):
	def __init__(self, parent=None):
		super().__init__(parent); lv = QtWidgets.QListView(self); self.setView(lv); popup = lv.window()
		if popup is not None and popup is not self: popup.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
	def showPopup(self):
		super().showPopup(); popup = self.view().window()
		if popup is not None and popup is not self: popup.raise_()

class CfgWinModern(QWidget):
	def __init__(self):
		super().__init__(); self.setObjectName("CfgWinModern")
		self.setWindowTitle("Settings"); self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
		self._scale_factor, self._active_scale_idx, self._drag_offset = 1.0, 1, None
		self.cur_mdl = self.sel_mdl = self.cur_vrm = self.sel_vrm = 1; self.cur_sid, self._events = TTS_SPEAKER_ID, []
		self.sel_mode, self._pending_voice_update = "2d", None
		self.root_card = QtWidgets.QFrame(self)
		self.drag_bar = QtWidgets.QLabel(self.root_card)
		self.title_lbl = QtWidgets.QLabel("SOMALYVIA // CONTROL", self.drag_bar)
		self.close_btn = QtWidgets.QPushButton("✕", self.drag_bar)
		self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.close_btn.clicked.connect(self.hide)
		self.mode_btn = _ModeToggleBtn("MODE: 2D", parent=self.root_card); self.mode_btn.clicked.connect(self.on_toggle_mode)
		self.av_lbl = QtWidgets.QLabel("2D LIVE2D AVATARS", self.root_card)
		self.model_btns = []
		cards_2d = (("Groz-A 1", "A1.png"), ("Groz-A 2", "A2.png"), ("Groz-B 1", "B1.png"),
					("Groz-B 2", "B2.png"), ("Groz-C 1", "C1.png"), ("Groz-C 2", "C2.png"),
					("Groz-D 1", "D1.png"), ("Groz-D 2", "D2.png"), ("Senko", "E1.png"))
		for idx, (cap, img_fn) in enumerate(cards_2d, 1):
			b = _AvatarCardBtn(os.path.join("Data", "IMG", img_fn), cap, MODEL_INFO[idx - 1][0], parent=self.root_card)
			if idx == 1: b.setChecked(True)
			b.clicked.connect(functools.partial(self.on_select_model, idx)); self.model_btns.append(b)
		self.vrm_lbl = QtWidgets.QLabel("3D VRM AVATARS", self.root_card)
		self.vrm_btns = []
		for idx, (cap, img_fn) in enumerate((("Somalyvia 3D", "F1.png"), ("Custom 3D", "F2.png")), 1):
			b = _AvatarCardBtn(os.path.join("Data", "IMG", img_fn), cap, VRM_INFO[idx - 1][0], parent=self.root_card)
			if idx == 1: b.setChecked(True)
			b.clicked.connect(functools.partial(self.on_select_vrm, idx)); self.vrm_btns.append(b)
		self.m_lbl = QtWidgets.QLabel("CUSTOM VRM FILE", self.root_card)
		self.m_cmb = _VoiceComboBox(parent=self.root_card); self.m_cmb.setMaxVisibleItems(10)
		for vp in VRM_PATHS[1:]: self.m_cmb.addItem(os.path.splitext(os.path.basename(vp))[0], vp)
		if self.m_cmb.count() == 0: self.m_cmb.addItem("None found", None)
		self.m_cmb.setCurrentIndex(0)
		self.m_cmb.activated.connect(self._on_custom_vrm_activated)
		self.scale_box = QtWidgets.QGroupBox("UI SCALE", parent=self.root_card)
		self.scale_btns = []
		self._scale_factors = (0.75, 1.00, 1.25, 1.50, 1.75, 2.00)
		for idx, factor in enumerate(self._scale_factors):
			sc = QtWidgets.QPushButton(f"{factor:.2f}×", parent=self.scale_box)
			sc.setCheckable(True); sc.setCursor(Qt.CursorShape.PointingHandCursor)
			if factor == 1.00: sc.setChecked(True); sc.setEnabled(False)
			sc.clicked.connect(functools.partial(self.apply_scale, factor, sc)); self.scale_btns.append(sc)
		self.v_lbl = QtWidgets.QLabel("VOICE PROFILE", self.root_card)
		self.v_cmb = _VoiceComboBox(parent=self.root_card); self.v_cmb.setMaxVisibleItems(10)
		def_idx = 0
		for i, (lbl, sid, lang) in enumerate(TTS_VOICES):
			self.v_cmb.addItem(lbl, (sid, lang))
			if sid == TTS_SPEAKER_ID: def_idx = i
		self.v_cmb.setCurrentIndex(def_idx)
		self.v_test_btn = QtWidgets.QPushButton("TEST VOICE", parent=self.root_card); self.v_test_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.v_test_btn.clicked.connect(self.on_test_voice)
		self.live_box = QtWidgets.QGroupBox("LIVE SCREEN FEED", parent=self.root_card)
		self.hud_btn = QtWidgets.QPushButton("HUD: BAL (768px)", parent=self.live_box); self.hud_btn.setCheckable(True); self.hud_btn.setChecked(False); self.hud_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.hud_btn.clicked.connect(self.on_toggle_hud_res)
		self.live_mic_btn = QtWidgets.QPushButton("LIVE MIC: ON", parent=self.live_box); self.live_mic_btn.setCheckable(True); self.live_mic_btn.setChecked(True); self.live_mic_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.live_mic_btn.clicked.connect(self.on_toggle_live_mic)
		self.tint_btn = QtWidgets.QPushButton("GLASS: OBSIDIAN", parent=self.root_card); self.tint_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.tint_btn.clicked.connect(self.on_toggle_tint)
		self.gui_btn = QtWidgets.QPushButton("GUI: MODERN", parent=self.root_card); self.gui_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.gui_btn.setToolTip("Switch between Modern HUD and Classic GUI"); self.gui_btn.clicked.connect(_cfg_toggle_gui_style)
		self.apply_btn = QtWidgets.QPushButton("APPLY CHANGES", parent=self.root_card); self.apply_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.apply_btn.clicked.connect(self.on_apply)
		self.drag_bar.mousePressEvent, self.drag_bar.mouseMoveEvent, self.drag_bar.mouseReleaseEvent = self._start_drag, self._do_drag, self._stop_drag
		self._relayout(1.0)
	def _on_custom_vrm_activated(self, _index=0):
		if self.m_cmb.currentData(): self.on_select_vrm(2)
	def _relayout(self, f):
		def S(v): return max(1, int(round(v * f)))
		W, H = S(476), S(564)
		self.setFixedSize(W, H); self.root_card.setGeometry(0, 0, W, H)
		rad, hdr_h = max(6, S(12)), S(34)
		self.root_card.setStyleSheet(f'QFrame {{ background-color: rgba(13, 14, 19, 242); border: 1px solid rgba(255, 115, 35, 145); border-radius: {rad}px; }}')
		self.drag_bar.setGeometry(1, 1, W - 2, hdr_h)
		self.drag_bar.setStyleSheet(f'background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(52, 18, 14, 240), stop:1 rgba(24, 20, 28, 240)); border-top-left-radius: {rad}px; border-top-right-radius: {rad}px; border-bottom: 1px solid rgba(255, 115, 35, 110);')
		hdr_pt = max(6, int(round(8.5 * f)))
		self.title_lbl.setGeometry(S(12), 0, W - S(48), hdr_h)
		self.title_lbl.setStyleSheet(f'background: transparent; color: rgb(255, 185, 85); font: 700 {hdr_pt}pt "Consolas"; border: none;')
		self.close_btn.setGeometry(W - S(34), S(4), S(26), S(26))
		self.close_btn.setStyleSheet(f'QPushButton {{ background-color: rgba(165, 35, 25, 180); color: rgb(255, 210, 190); border: 1px solid rgba(255, 100, 70, 130); border-radius: {max(3, S(5))}px; font: 700 {max(6, int(round(9 * f)))}pt "Segoe UI"; }}\nQPushButton:hover {{ background-color: rgb(225, 48, 36); color: white; }}')
		self.mode_btn.setGeometry(S(14), hdr_h + S(10), W - S(28), S(40)); self.mode_btn.update()
		top_y = hdr_h + S(58)
		sec_pt, sm_pt = max(6, int(round(7.5 * f))), max(6, int(round(8.5 * f)))
		lbl_css = f'background: transparent; border: none; color: rgb(255, 145, 55); font: 700 {sec_pt}pt "Consolas";'
		self.av_lbl.setGeometry(S(14), top_y, S(262), S(16)); self.av_lbl.setStyleSheet(lbl_css)
		cw, ch, gap = S(82), S(86), S(6)
		for i, b in enumerate(self.model_btns):
			r, c = divmod(i, 3)
			b.setGeometry(S(14) + c * (cw + gap), top_y + S(20) + r * (ch + gap), cw, ch)
			b._apply_card_style(f)
		vrm_y = top_y + S(20) + 3 * (ch + gap) + S(8)
		self.vrm_lbl.setGeometry(S(14), vrm_y, S(262), S(16)); self.vrm_lbl.setStyleSheet(lbl_css)
		vw, vh = S(126), S(76)
		for i, b in enumerate(self.vrm_btns):
			b.setGeometry(S(14) + i * (vw + S(8)), vrm_y + S(20), vw, vh)
			b._apply_card_style(f)
		cm_y = vrm_y + S(20) + vh + S(8)
		self.m_lbl.setGeometry(S(14), cm_y, S(260), S(16)); self.m_lbl.setStyleSheet(lbl_css)
		self.m_cmb.setGeometry(S(14), cm_y + S(18), S(260), S(28)); self.m_cmb.setStyleSheet(_cfg_cmb_css(sm_pt, max(3, S(6))))
		rx, rw = S(288), W - S(288) - S(14)
		gb_css = (f'QGroupBox {{ background-color: rgba(18, 20, 27, 175); color: rgb(255, 145, 55); border: 1px solid rgba(255, 110, 35, 85); border-radius: {max(4, S(8))}px; margin-top: {S(8)}px; font: 700 {sec_pt}pt "Consolas"; }}\n'
				  f'QGroupBox::title {{ subcontrol-origin: margin; left: {S(8)}px; padding: 0 {S(4)}px; }}')
		self.scale_box.setGeometry(rx, top_y, rw, S(104)); self.scale_box.setStyleSheet(gb_css)
		sw, sh = (rw - S(22)) // 2, S(23)
		sc_css = _cfg_scale_css(max(6, int(round(8 * f))), max(3, S(5)))
		for i, sc in enumerate(self.scale_btns):
			r, c = divmod(i, 2)
			sc.setGeometry(S(8) + c * (sw + S(6)), S(20) + r * (sh + S(5)), sw, sh)
			sc.setStyleSheet(sc_css)
		vy = top_y + S(114)
		self.v_lbl.setGeometry(rx, vy, rw, S(16)); self.v_lbl.setStyleSheet(lbl_css)
		self.v_cmb.setGeometry(rx, vy + S(18), rw, S(28)); self.v_cmb.setStyleSheet(_cfg_cmb_css(sm_pt, max(3, S(6))))
		btn_css = _cfg_btn_css(sm_pt, max(3, S(6)))
		btn_chk_css = _cfg_btn_css(sm_pt, max(3, S(6)), checked_amber=True)
		self.v_test_btn.setGeometry(rx, vy + S(52), rw, S(28)); self.v_test_btn.setStyleSheet(btn_css)
		ly = vy + S(90)
		self.live_box.setGeometry(rx, ly, rw, S(86)); self.live_box.setStyleSheet(gb_css)
		self.hud_btn.setGeometry(S(8), S(20), rw - S(16), S(26)); self.hud_btn.setStyleSheet(btn_chk_css)
		self.live_mic_btn.setGeometry(S(8), S(51), rw - S(16), S(26)); self.live_mic_btn.setStyleSheet(btn_chk_css)
		self.tint_btn.setGeometry(rx, ly + S(94), rw, S(28)); self.tint_btn.setStyleSheet(btn_css)
		self.gui_btn.setGeometry(rx, ly + S(128), rw, S(28)); self.gui_btn.setStyleSheet(btn_css)
		self.apply_btn.setGeometry(rx, H - S(52), rw, S(36)); self.apply_btn.setStyleSheet(_cfg_btn_css(max(6, int(round(9 * f))), max(4, S(7)), primary=True))
	def get_selected_vrm_path(self): return _cfg_get_selected_vrm(self)
	def on_toggle_hud_res(self): _cfg_toggle_hud_res(self.hud_btn)
	def on_toggle_live_mic(self): _cfg_toggle_live_mic(self.live_mic_btn)
	def on_toggle_tint(self): _cfg_toggle_tint()
	def apply_scale(self, factor, active_btn):
		self._scale_factor = float(factor)
		for idx, b in enumerate(self.scale_btns):
			is_act = (b is active_btn)
			b.setChecked(is_act); b.setEnabled(not is_act)
			if is_act: self._active_scale_idx = idx
		self._relayout(self._scale_factor); _clamp_win_to_screen(self)
		if (cw := globals().get("chat_win")) is not None: cw.set_scale(self._scale_factor)
	def notify_mode_switch(self, is_3d): _cfg_notify_mode_switch(self, is_3d)
	def on_apply(self): _cfg_apply_changes(self)
	def on_test_voice(self): _cfg_play_voice_preview(self)
	def on_select_model(self, idx):
		if closing or is_busy or llm_lock.locked(): return
		self.sel_mdl = idx
		for i, b in enumerate(self.model_btns, 1): b.setChecked(i == idx)
	def on_select_vrm(self, idx):
		if closing or is_busy or llm_lock.locked(): return
		self.sel_vrm = idx
		for i, b in enumerate(self.vrm_btns, 1): b.setChecked(i == idx)
	def on_toggle_mode(self):
		if closing or is_busy or llm_lock.locked(): return
		self.sel_mode = "3d" if self.sel_mode == "2d" else "2d"
		self.mode_btn.setText("MODE: 3D" if self.sel_mode == "3d" else "MODE: 2D")
	def _start_drag(self, event):
		if event.button() == Qt.MouseButton.LeftButton: self._drag_offset = event.globalPosition().toPoint() - self.pos()
	def _do_drag(self, event):
		if self._drag_offset is not None: self.move(event.globalPosition().toPoint() - self._drag_offset)
	def _stop_drag(self, event): self._drag_offset = None; _clamp_win_to_screen(self)

class CfgWinClassic(QWidget):
	def __init__(self):
		super().__init__(); self.setObjectName("CfgWinClassic"); self.resize(368, 542)
		bg = QtWidgets.QLabel(parent=self); bg.setGeometry(QtCore.QRect(0, 20, 368, 522)); bg.setStyleSheet("background-color: rgb(0, 0, 0);")
		self.drag_bar = QtWidgets.QLabel(parent=self); self.drag_bar.setGeometry(QtCore.QRect(0, 0, 368, 21)); self.drag_bar.setStyleSheet("background-color: rgb(255, 0, 0);")
		self.close_btn = QtWidgets.QPushButton("X", parent=self); self.close_btn.setGeometry(QtCore.QRect(347, 0, 21, 21))
		self.close_btn.setStyleSheet('background-color: rgb(255, 85, 0); font: 75 10pt "MS Shell Dlg 2"; color: rgb(255, 0, 0);')
		groups = (("Groz-A", (50, 22, 151, 90), [("A1.png", (10, 20, 61, 61)), ("A2.png", (75, 20, 68, 61))]),
				  ("Groz-B", (50, 113, 151, 90), [("B1.png", (10, 20, 61, 61)), ("B2.png", (75, 20, 68, 61))]),
				  ("Groz-C", (50, 204, 151, 90), [("C1.png", (10, 20, 61, 61)), ("C2.png", (75, 20, 68, 61))]),
				  ("Groz-D", (50, 295, 151, 90), [("D1.png", (10, 20, 61, 61)), ("D2.png", (75, 20, 68, 61))]),
				  ("3D VRM", (50, 386, 151, 90), [("F1.png", (10, 20, 61, 61)), ("F2.png", (75, 20, 68, 61))]),
				  ("Senko", (254, 22, 92, 90), [("E1.png", (15, 20, 61, 61))]))
		for title, rect, thumbs in groups:
			gb = QtWidgets.QGroupBox(title, parent=self); gb.setGeometry(QtCore.QRect(*rect)); gb.setStyleSheet("color: rgb(255, 0, 0);")
			for img_name, (lx, ly, lw, lh) in thumbs:
				lbl = QtWidgets.QLabel(parent=gb); lbl.setGeometry(QtCore.QRect(lx, ly, lw, lh))
				p = os.path.join("Data", "IMG", img_name); pix = QPixmap(p) if os.path.exists(p) else QPixmap()
				if not pix.isNull():
					spix = pix.scaled(lw, lh, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
					cnv = QPixmap(lw, lh); cnv.fill(Qt.GlobalColor.transparent); ptr = QtGui.QPainter(cnv)
					ptr.drawPixmap((lw - spix.width()) // 2, (lh - spix.height()) // 2, spix); ptr.end(); lbl.setPixmap(cnv)
		mb_style = _cfg_mdl_css_classic(9)
		self.cur_mdl = self.sel_mdl = self.cur_vrm = self.sel_vrm = 1; self.cur_sid, self._events = TTS_SPEAKER_ID, []
		self.sel_mode, self._pending_voice_update = "2d", None
		self.model_btns = []
		for idx, (lbl, (bx, by)) in enumerate((("1", (10, 32)), ("2", (10, 72)), ("1", (10, 123)), ("2", (10, 163)),
												("1", (10, 214)), ("2", (10, 254)), ("1", (10, 305)), ("2", (10, 345)), ("1", (214, 52))), 1):
			b = QtWidgets.QPushButton(lbl, parent=self); b.setGeometry(QtCore.QRect(bx, by, 31, 31)); b.setStyleSheet(mb_style); b.setCheckable(True)
			if idx == 1: b.setChecked(True)
			b.clicked.connect(functools.partial(self.on_select_model, idx)); self.model_btns.append(b)
		self.vrm_btns = []
		for idx, (lbl, (bx, by)) in enumerate((("1", (10, 396)), ("2", (10, 436))), 1):
			b = QtWidgets.QPushButton(lbl, parent=self); b.setGeometry(QtCore.QRect(bx, by, 31, 31)); b.setStyleSheet(mb_style); b.setCheckable(True)
			b.setToolTip(VRM_INFO[idx - 1][0])
			if idx == 1: b.setChecked(True)
			b.clicked.connect(functools.partial(self.on_select_vrm, idx)); self.vrm_btns.append(b)
		# Moved Custom VRM selector slightly higher under 3D VRM
		self.m_lbl = QtWidgets.QLabel("Custom VRM", parent=self); self.m_lbl.setGeometry(QtCore.QRect(10, 478, 191, 16)); self.m_lbl.setStyleSheet('color: rgb(255, 0, 0); font: 75 8pt "MS Shell Dlg 2";')
		self.m_cmb = _VoiceComboBox(parent=self); self.m_cmb.setGeometry(QtCore.QRect(10, 495, 191, 26)); self.m_cmb.setStyleSheet(_cfg_cmb_css_classic(8)); self.m_cmb.setMaxVisibleItems(10)
		for vp in VRM_PATHS[1:]: self.m_cmb.addItem(os.path.splitext(os.path.basename(vp))[0], vp)
		if self.m_cmb.count() == 0: self.m_cmb.addItem("None found", None)
		self.m_cmb.setCurrentIndex(0)
		self.m_cmb.activated.connect(self._on_custom_vrm_activated)
		# Right column tightened to match bottom at y = 526
		self.scale_box = QtWidgets.QGroupBox("SCALE", parent=self); self.scale_box.setGeometry(QtCore.QRect(212, 116, 144, 118))
		self.scale_box.setStyleSheet("QGroupBox { color: rgb(255, 0, 0); border: 1px solid rgb(120, 0, 0); border-radius: 4px; margin-top: 8px; }\n"
									 "QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 3px; }")
		sc_style = _cfg_scale_css_classic(14); self.scale_btns = []
		for factor, rect, tip in ((0.75, (10, 22, 36, 36), "Scale 0.75x"), (1.00, (54, 22, 36, 36), "Scale 1.00x"), (1.25, (98, 22, 36, 36), "Scale 1.25x"),
								  (1.50, (10, 68, 36, 36), "Scale 1.50x"), (1.75, (54, 68, 36, 36), "Scale 1.75x"), (2.00, (98, 68, 36, 36), "Scale 2.00x")):
			sc = QtWidgets.QPushButton("🟧", parent=self.scale_box); sc.setGeometry(QtCore.QRect(*rect)); sc.setStyleSheet(sc_style); sc.setToolTip(tip); sc.setCheckable(True)
			if factor == 1.00: sc.setChecked(True); sc.setEnabled(False)
			sc.clicked.connect(functools.partial(self.apply_scale, factor, sc)); self.scale_btns.append(sc)
		self.v_lbl = QtWidgets.QLabel("VOICE", parent=self); self.v_lbl.setGeometry(QtCore.QRect(212, 238, 144, 15)); self.v_lbl.setStyleSheet('color: rgb(255, 0, 0); font: 75 8pt "MS Shell Dlg 2";')
		self.v_cmb = _VoiceComboBox(parent=self); self.v_cmb.setGeometry(QtCore.QRect(212, 255, 144, 25)); self.v_cmb.setStyleSheet(_cfg_cmb_css_classic(8)); self.v_cmb.setMaxVisibleItems(10)
		def_idx = 0
		for i, (lbl, sid, lang) in enumerate(TTS_VOICES):
			self.v_cmb.addItem(lbl, (sid, lang))
			if sid == TTS_SPEAKER_ID: def_idx = i
		self.v_cmb.setCurrentIndex(def_idx)
		self.v_test_btn = QtWidgets.QPushButton("TEST VOICE", parent=self); self.v_test_btn.setGeometry(QtCore.QRect(212, 284, 144, 24)); self.v_test_btn.setStyleSheet(_cfg_btn_css_classic(8)); self.v_test_btn.clicked.connect(self.on_test_voice)
		self.apply_btn = QtWidgets.QPushButton("APPLY", parent=self); self.apply_btn.setGeometry(QtCore.QRect(212, 312, 144, 25)); self.apply_btn.setStyleSheet(_cfg_btn_css_classic(8)); self.apply_btn.clicked.connect(self.on_apply)
		self.mode_btn = _ModeToggleBtn("MODE: 2D", parent=self, compact_labels=True); self.mode_btn.setGeometry(QtCore.QRect(212, 341, 144, 38)); self.mode_btn.clicked.connect(self.on_toggle_mode)
		self.gui_btn = QtWidgets.QPushButton("GUI: CLASSIC", parent=self); self.gui_btn.setGeometry(QtCore.QRect(212, 383, 144, 23)); self.gui_btn.setToolTip("Switch between Classic GUI and Modern HUD"); self.gui_btn.setStyleSheet(_cfg_btn_css_classic(8)); self.gui_btn.clicked.connect(_cfg_toggle_gui_style)
		self.tint_btn = QtWidgets.QPushButton("BOX: LIGHT", parent=self); self.tint_btn.setGeometry(QtCore.QRect(212, 409, 144, 23)); self.tint_btn.setStyleSheet(_cfg_btn_css_classic(8)); self.tint_btn.clicked.connect(self.on_toggle_tint)
		self.live_btn = QtWidgets.QPushButton("LIVE: OFF", parent=self); self.live_btn.setGeometry(QtCore.QRect(212, 435, 144, 23)); self.live_btn.setCheckable(True); self.live_btn.setToolTip(f"Record Live Screen + Mic Feed ({LIVE_CAPTURE_FPS} FPS)"); self.live_btn.setStyleSheet(_cfg_btn_css_classic(8, checkable=True)); self.live_btn.clicked.connect(self.on_toggle_live)
		self.hud_btn = QtWidgets.QPushButton("HUD: BAL (768px)", parent=self); self.hud_btn.setGeometry(QtCore.QRect(212, 461, 144, 23)); self.hud_btn.setCheckable(True); self.hud_btn.setChecked(False); self.hud_btn.setToolTip("Toggle Live Feed HUD resolution (768px / 1024px)"); self.hud_btn.setStyleSheet(_cfg_btn_css_classic(8, checkable=True)); self.hud_btn.clicked.connect(self.on_toggle_hud_res)
		self.live_mic_btn = QtWidgets.QPushButton("LIVE MIC: ON", parent=self); self.live_mic_btn.setGeometry(QtCore.QRect(212, 487, 144, 23)); self.live_mic_btn.setCheckable(True); self.live_mic_btn.setChecked(True); self.live_mic_btn.setToolTip("Include microphone audio in Live Feed"); self.live_mic_btn.setStyleSheet(_cfg_btn_css_classic(8, checkable=True)); self.live_mic_btn.clicked.connect(self.on_toggle_live_mic)
		self.setWindowTitle("Settings"); self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
		self._drag_offset = None
		self.drag_bar.mousePressEvent, self.drag_bar.mouseMoveEvent, self.drag_bar.mouseReleaseEvent = self._start_drag, self._do_drag, self._stop_drag
		self.close_btn.clicked.connect(self.hide); self._base_size = self.size(); self._widget_geometries = {}
		for w in self.findChildren(QWidget):
			if w.isWindow(): continue
			p, in_c = w.parentWidget(), False
			while p is not None:
				if isinstance(p, QtWidgets.QComboBox): in_c = True; break
				p = p.parentWidget()
			if not in_c: self._widget_geometries[w] = w.geometry()
	def _on_custom_vrm_activated(self, _index=0):
		if self.m_cmb.currentData(): self.on_select_vrm(2)
	def on_toggle_live(self, *_): live_feed_toggle()
	def on_toggle_hud_res(self): _cfg_toggle_hud_res(self.hud_btn)
	def on_toggle_live_mic(self): _cfg_toggle_live_mic(self.live_mic_btn)
	def set_live_visual(self, active):
		self.live_btn.setChecked(bool(active))
		self.live_btn.setText("LIVE: ON" if active else "LIVE: OFF")
	def get_selected_vrm_path(self): return _cfg_get_selected_vrm(self)
	def on_toggle_tint(self): _cfg_toggle_tint()
	def notify_mode_switch(self, is_3d): _cfg_notify_mode_switch(self, is_3d)
	def apply_scale(self, factor, active_btn):
		for w, g in self._widget_geometries.items():
			w.setGeometry(int(round(g.x() * factor)), int(round(g.y() * factor)), max(1, int(round(g.width() * factor))), max(1, int(round(g.height() * factor))))
		self.setFixedSize(max(1, int(round(self._base_size.width() * factor))), max(1, int(round(self._base_size.height() * factor))))
		sc_pt, ex_pt, mb_pt, vc_pt = max(6, int(round(14 * factor))), max(6, int(round(10 * factor))), max(6, int(round(9 * factor))), max(6, int(round(8 * factor)))
		self.close_btn.setStyleSheet(f'background-color: rgb(255, 85, 0); font: 75 {ex_pt}pt "MS Shell Dlg 2"; color: rgb(255, 0, 0);')
		mb_style = _cfg_mdl_css_classic(mb_pt)
		for b in self.model_btns + self.vrm_btns: b.setStyleSheet(mb_style)
		self.v_lbl.setStyleSheet(f'color: rgb(255, 0, 0); font: 75 {vc_pt}pt "MS Shell Dlg 2";'); self.v_cmb.setStyleSheet(_cfg_cmb_css_classic(vc_pt))
		self.m_lbl.setStyleSheet(f'color: rgb(255, 0, 0); font: 75 {vc_pt}pt "MS Shell Dlg 2";'); self.m_cmb.setStyleSheet(_cfg_cmb_css_classic(vc_pt))
		vs, vchk = _cfg_btn_css_classic(vc_pt), _cfg_btn_css_classic(vc_pt, checkable=True)
		for b in (self.v_test_btn, self.apply_btn, self.gui_btn, self.tint_btn): b.setStyleSheet(vs)
		for b in (self.live_btn, self.hud_btn, self.live_mic_btn): b.setStyleSheet(vchk)
		self.mode_btn.update()
		sc_style = _cfg_scale_css_classic(sc_pt)
		for b in self.scale_btns: b.setStyleSheet(sc_style); b.setEnabled(True); b.setChecked(False)
		active_btn.setChecked(True); active_btn.setEnabled(False)
		_clamp_win_to_screen(self)
		if (cw := globals().get("chat_win")) is not None: cw.set_scale(factor)
	def on_apply(self): _cfg_apply_changes(self)
	def on_test_voice(self): _cfg_play_voice_preview(self)
	def on_select_model(self, idx):
		if closing or is_busy or llm_lock.locked(): return
		self.sel_mdl = idx
		for i, b in enumerate(self.model_btns, 1): b.setChecked(i == idx)
	def on_select_vrm(self, idx):
		if closing or is_busy or llm_lock.locked(): return
		self.sel_vrm = idx
		for i, b in enumerate(self.vrm_btns, 1): b.setChecked(i == idx)
	def on_toggle_mode(self):
		if closing or is_busy or llm_lock.locked(): return
		self.sel_mode = "3d" if self.sel_mode == "2d" else "2d"
		self.mode_btn.setText("MODE: 3D" if self.sel_mode == "3d" else "MODE: 2D")
	def _start_drag(self, event):
		if event.button() == Qt.MouseButton.LeftButton: self._drag_offset = event.globalPosition().toPoint() - self.pos()
	def _do_drag(self, event):
		if self._drag_offset is not None: self.move(event.globalPosition().toPoint() - self._drag_offset)
	def _stop_drag(self, event): self._drag_offset = None; _clamp_win_to_screen(self)


#### SPEECH TO TEXT (Vosk + PvRecorder) ####
vosk.SetLogLevel(-1)
stt_model, mic_state = vosk.Model("./Data/AUD/VSK"), 0
for index, device in enumerate(PvRecorder.get_available_devices()): print(f"[{index}] {device}")
def stt_toggle(reset=False):
	global mic_state
	if reset: mic_state = 0; ui_bridge.mic_sig.emit("⭕", True)
	elif mic_state == 0: mic_state = 1; ui_bridge.mic_sig.emit("🔴", True); threading.Thread(target=stt_record, daemon=True).start()
	elif mic_state == 1: mic_state = 2; ui_bridge.mic_sig.emit("🔴", False)
def stt_record():
	recorded = []; play_sfx_safe(SFX_MIC_ON)
	_live_mic_idle.wait(timeout=0.5)
	recorder = PvRecorder(frame_length=512, device_index=-1)
	quiet_frames = quiet_ticks = speech_state = 0
	try:
		recorder.start()
		while not closing:
			frame = recorder.read(); recorded.extend(frame); arr = np.asarray(frame, dtype=np.float32)
			if float(np.sqrt(np.mean(arr * arr))) < 90.0: quiet_frames += 1
			else:
				quiet_frames = quiet_ticks = 0
				if speech_state == 0: speech_state = 1
			if quiet_frames > 12: quiet_frames = 0; quiet_ticks += 1
			if quiet_ticks > 9 or mic_state == 2:
				if speech_state == 1: speech_state = 2
				break
	except Exception as e: print("Audio recording error:", e)
	finally: _try(recorder.stop); _try(recorder.delete)
	play_sfx_safe(SFX_MIC_OFF)
	if not closing and speech_state == 2 and recorded: ui_bridge.mic_sig.emit("🟢", False); stt_transcribe(recorded)
	if not closing: stt_toggle(reset=True)
def stt_transcribe(recorded_audio, mode=2):
	if not recorded_audio: return
	pcm = np.clip(np.asarray(recorded_audio, dtype=np.int32) * 10, -32768, 32767).astype(np.int16)
	if pcm.ndim > 1: pcm = pcm[:, 0]
	rec, parts = vosk.KaldiRecognizer(stt_model, 16000), []
	for i in range(0, len(pcm), 4000):
		if rec.AcceptWaveform(pcm[i:i + 4000].tobytes()) and (txt := json.loads(rec.Result()).get("text", "")): parts.append(txt)
	if final_txt := json.loads(rec.FinalResult()).get("text", ""): parts.append(final_txt)
	out = " ".join(parts).strip()
	if out: (send_msg if mode == 1 else ui_bridge.in_sig.emit)(out)
	print("SPEECH TO TEXT OUTPUT:", out)

class ChatWinClassic(QWidget):
	def __init__(self):
		super().__init__(); self.setObjectName("ChatWinClassic"); self.setWindowTitle("Chat")
		self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground); self.setFixedSize(331, 274)
		self.in_box, self.log_box = QtWidgets.QTextEdit(parent=self), QtWidgets.QTextBrowser(parent=self)
		self.in_box.setGeometry(QtCore.QRect(20, 181, 291, 93)); self.in_box.setFixedSize(291, 93); self.in_box.setAcceptRichText(False)
		self.log_box.setGeometry(QtCore.QRect(20, 181, 291, 162)); self.log_box.setFixedSize(291, 162)
		for box in (self.in_box, self.log_box):
			box.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); box.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
			box.setTabStopDistance(28.0); box.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
		self.drag_lbl, self.pin_lbl = QtWidgets.QLabel(parent=self), QtWidgets.QLabel(parent=self)
		self.drag_lbl.setGeometry(QtCore.QRect(-3, 154, 51, 51)); self.drag_lbl.setStyleSheet("image: url(Data/IMG/8.png);")
		self.pin_lbl.setGeometry(QtCore.QRect(291, 161, 41, 41)); self.pin_lbl.setStyleSheet("image: url(Data/IMG/8e.png);"); self.pin_lbl.hide()
		for lbl in (self.drag_lbl, self.pin_lbl): lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
		self.sep_in, self.sep_log, self.sep_h = QtWidgets.QFrame(parent=self), QtWidgets.QFrame(parent=self), QtWidgets.QFrame(parent=self)
		self.sep_in.setGeometry(QtCore.QRect(292, 179, 40, 90)); self.sep_log.setGeometry(QtCore.QRect(292, 185, 40, 159)); self.sep_h.setGeometry(QtCore.QRect(20, 171, 291, 20))
		self.sep_in.setFrameShape(QtWidgets.QFrame.Shape.VLine); self.sep_log.setFrameShape(QtWidgets.QFrame.Shape.VLine); self.sep_h.setFrameShape(QtWidgets.QFrame.Shape.HLine)
		for sep in (self.sep_in, self.sep_log, self.sep_h): sep.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
		self._scale_factor, self._handle_size, self._handle_half = 1.0, 40, 20
		self.vol_sl, self.log_sl, self.in_sl = QtWidgets.QSlider(Qt.Orientation.Vertical, self), QtWidgets.QSlider(Qt.Orientation.Vertical, self), QtWidgets.QSlider(Qt.Orientation.Vertical, self)
		self.vol_sl.setGeometry(QtCore.QRect(292, 160, 40, 130)); self.vol_sl.setRange(0, 100); self.vol_sl.setValue(100)
		for s, r in ((self.log_sl, (292, 176, 40, 170)), (self.in_sl, (292, 160, 40, 130))):
			s.setRange(0, 100); s.setInvertedAppearance(True); s.setInvertedControls(True); s.setValue(0); s.setGeometry(QtCore.QRect(*r)); s.hide()
		self._sync_log = self._sync_in = self._fmt_in = False
		self._icon_raw = QtGui.QPixmap("Data/IMG/8e.png") if os.path.exists("Data/IMG/8e.png") else QtGui.QPixmap()
		self._icon_mask = None if self._icon_raw.isNull() else self._icon_raw.scaled(40, 40, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation).mask()
		self._pid, self._vol_ctl, self._dark_bg = os.getpid(), None, False
		for idx, s in enumerate((self.vol_sl, self.log_sl, self.in_sl)):
			s._drag_offset = s._last_mask_pos = s._last_mask_size = None
			s.mousePressEvent = functools.partial(self._slider_press, s); s.mouseMoveEvent = functools.partial(self._slider_move, s); s.mouseReleaseEvent = functools.partial(self._slider_release, s)
		self.log_box.verticalScrollBar().valueChanged.connect(self._on_log_scroll)
		self.in_box.verticalScrollBar().valueChanged.connect(self._on_in_scroll); self.in_box.verticalScrollBar().rangeChanged.connect(self._on_in_scroll)
		self.vol_sl.valueChanged.connect(functools.partial(self._update_slider_hitbox, 1))
		self.in_sl.valueChanged.connect(functools.partial(self._update_slider_hitbox, 2))
		self.log_sl.valueChanged.connect(functools.partial(self._update_slider_hitbox, 3))
		self.vol_sl.mouseDoubleClickEvent = self._on_vol_double_click
		self.vol_btn = QtWidgets.QPushButton("🔊", parent=self); self.vol_btn.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
		self.vol_btn.setGeometry(QtCore.QRect(296, 164, 31, 31)); self.vol_btn.setFixedSize(31, 31)
		self.exit_btn = QtWidgets.QPushButton("❌", parent=self); self.exit_btn.setGeometry(QtCore.QRect(5, 166, 31, 31)); self.exit_btn.setFixedSize(31, 31); self.exit_btn.clicked.connect(shutdown)
		self.top_btn = QtWidgets.QPushButton("🔼", parent=self); self.top_btn.setGeometry(QtCore.QRect(280, 181, 31, 31)); self.top_btn.setFixedSize(31, 31)
		self.top_btn.setCheckable(True); self.top_btn.setChecked(True); self.top_btn.toggled.connect(self._toggle_topmost)
		self.cfg_btn = QtWidgets.QPushButton("⚙️", parent=self); self.cfg_btn.setGeometry(QtCore.QRect(280, 212, 31, 31)); self.cfg_btn.setFixedSize(31, 31); self.cfg_btn.clicked.connect(self._toggle_cfg)
		self.mic_btn = QtWidgets.QPushButton("⭕", parent=self); self.mic_btn.setGeometry(QtCore.QRect(280, 181, 31, 31)); self.mic_btn.setFixedSize(31, 31); self.mic_btn.clicked.connect(stt_toggle)
		self.file_btn = QtWidgets.QPushButton("⚡", parent=self); self.file_btn.setGeometry(QtCore.QRect(280, 212, 31, 31)); self.file_btn.setFixedSize(31, 31); self.file_btn.clicked.connect(self._pick_file)
		self.send_btn = QtWidgets.QPushButton("✅", parent=self); self.send_btn.setGeometry(QtCore.QRect(280, 243, 31, 31)); self.send_btn.setFixedSize(31, 31); self.send_btn.clicked.connect(self._on_send_btn)
		for w in (self.log_box, self.in_box, self.sep_in, self.sep_log, self.sep_h, self.exit_btn, self.top_btn, self.cfg_btn,
				  self.mic_btn, self.file_btn, self.send_btn, self.drag_lbl, self.pin_lbl, self.in_sl, self.log_sl, self.vol_sl, self.vol_btn): w.raise_()
		self.in_box.installEventFilter(self)
		self.in_box.textChanged.connect(functools.partial(self._fmt_in_box, True))
		self.in_box.currentCharFormatChanged.connect(functools.partial(self._fmt_in_box, False))
		self._base_size = (331, 274)
		self._base_static = {self.in_box: (20, 181, 291, 93), self.drag_lbl: (-3, 154, 51, 51), self.pin_lbl: (291, 161, 41, 41),
							 self.sep_h: (20, 171, 291, 20), self.sep_in: (292, 179, 40, 90), self.vol_sl: (292, 160, 40, 130),
							 self.in_sl: (292, 160, 40, 130), self.vol_btn: (296, 164, 31, 31), self.mic_btn: (280, 181, 31, 31),
							 self.file_btn: (280, 212, 31, 31), self.send_btn: (280, 243, 31, 31)}
		self._base_drawer = {self.log_box: ((20, 181, 291, 162), (20, 20, 291, 162)), self.top_btn: ((280, 181, 31, 31), (280, 20, 31, 31)),
							 self.cfg_btn: ((280, 212, 31, 31), (280, 51, 31, 31)), self.exit_btn: ((5, 166, 31, 31), (5, 5, 31, 31)),
							 self.log_sl: ((292, 176, 40, 170), (292, 15, 40, 170)), self.sep_log: ((292, 185, 40, 159), (292, 24, 40, 159))}
		self._drawer_widgets = (self.top_btn, self.cfg_btn, self.exit_btn, self.log_sl, self.sep_log, self.log_box)
		self._fixed_widgets = {self.in_box, self.log_box, self.vol_btn, self.exit_btn, self.top_btn, self.cfg_btn, self.mic_btn, self.file_btn, self.send_btn}
		self._drag_offset, self._anim_dir, self._anim_step, self._anim_timer, self.pinned = None, 0, 0, QTimer(self), 1
		self._anim_timer.timeout.connect(self._step_drawer_anim)
		self._apply_styles(1.0); self._fmt_in_box(True); self._update_slider_hitbox(0); self._update_slider_hitbox(2); self.log_box.clear()
		self.log_box.append = types.MethodType(append_log, self.log_box)
		for w in self._drawer_widgets: w.show()
		self._update_slider_hitbox(3); self._move_vol_btn(); self._anim_dir = 1; self._anim_timer.start(16)
		QtCore.QTimer.singleShot(500, self._sync_initial_volume)
	def set_send_visual(self, busy):
		self.send_btn.setText("⏸️" if busy else "✅")
	def set_mic_visual(self, txt, enabled):
		self.mic_btn.setText(txt); self.mic_btn.setEnabled(enabled)
	def set_live_visual(self, active):
		self.file_btn.setToolTip("Live Feed: ON" if active else "Attach file (/image, /doc, /audio, /video)")
	def set_status(self, text, kind): pass
	def _get_vol_ctl(self): return _get_session_vol_ctl(self)
	def _set_app_volume(self, vx): _set_session_app_volume(self, vx)
	def _sync_initial_volume(self): _sync_session_initial_volume(self, move_btn=True)
	def _move_vol_btn(self):
		opt = QtWidgets.QStyleOptionSlider(); self.vol_sl.initStyleOption(opt)
		r = self.vol_sl.style().subControlRect(QtWidgets.QStyle.ComplexControl.CC_Slider, opt, QtWidgets.QStyle.SubControl.SC_SliderHandle, self.vol_sl)
		self.vol_btn.move(self.vol_sl.x() + r.x() + int(round(6 * self._scale_factor)), self.vol_sl.y() + r.y() + int(round(5 * self._scale_factor)))
	def _apply_mask(self, slider, force=False):
		if self._icon_mask is None or (not force and not slider.isVisible()): return
		opt = QtWidgets.QStyleOptionSlider(); slider.initStyleOption(opt)
		tl = slider.style().subControlRect(QtWidgets.QStyle.ComplexControl.CC_Slider, opt, QtWidgets.QStyle.SubControl.SC_SliderHandle, slider).topLeft()
		if not force and slider._last_mask_pos == tl and slider._last_mask_size == self._handle_size: return
		slider._last_mask_pos, slider._last_mask_size = tl, self._handle_size
		reg = QtGui.QRegion(self._icon_mask); reg.translate(tl); slider.setMask(reg)
	def _update_slider_hitbox(self, idx, *_):
		if idx == 0: self._apply_mask(self.vol_sl, force=True); self._move_vol_btn()
		elif idx == 1: self._apply_mask(self.vol_sl); self._move_vol_btn(); self._set_app_volume(self.vol_sl.value())
		elif idx in (2, 3):
			sl, box, attr = (self.in_sl, self.in_box, "_sync_in") if idx == 2 else (self.log_sl, self.log_box, "_sync_log")
			self._apply_mask(sl)
			if not getattr(self, attr):
				sb = box.verticalScrollBar()
				if sb.maximum() > 0: setattr(self, attr, True); sb.setValue(int(round(sl.value() * sb.maximum() / 100.0))); setattr(self, attr, False)
	def _on_log_scroll(self, val):
		if self._sync_log: return
		sb = self.log_box.verticalScrollBar()
		if sb.maximum() > 0: self._sync_log = True; self.log_sl.setValue(int(round(val * 100.0 / sb.maximum()))); self._sync_log = False
	def _on_in_scroll(self, *_):
		if self._sync_in: return
		sb = self.in_box.verticalScrollBar(); self._sync_in = True
		self.in_sl.setValue(int(round(sb.value() * 100.0 / sb.maximum())) if sb.maximum() > 0 else 0); self._sync_in = False
	def _slider_press(self, slider, event):
		if event.button() == QtCore.Qt.MouseButton.RightButton:
			if slider == self.vol_sl:
				slider.hide(); self.vol_btn.hide(); slider._drag_offset = None; self._on_in_scroll(); self.in_sl.show(); self._apply_mask(self.in_sl)
			elif slider == self.in_sl:
				slider.hide(); slider._drag_offset = None; self.vol_sl.show(); self.vol_btn.show(); self._update_slider_hitbox(0)
			event.accept(); return
		opt = QtWidgets.QStyleOptionSlider(); slider.initStyleOption(opt)
		r = slider.style().subControlRect(QtWidgets.QStyle.ComplexControl.CC_Slider, opt, QtWidgets.QStyle.SubControl.SC_SliderHandle, slider)
		if r.contains(event.position().toPoint()): slider._drag_offset = (event.position().y(), r.center().y() - self._handle_half)
	def _slider_move(self, slider, event):
		if slider._drag_offset is None: return
		sc = 1.2 if slider == self.vol_sl else 0.8
		pos = int(slider._drag_offset[1] + (event.position().y() - slider._drag_offset[0]) * sc)
		slider.setValue(QtWidgets.QStyle.sliderValueFromPosition(0, 100, pos, max(1, slider.height() - self._handle_size), upsideDown=(slider == self.vol_sl)))
		if slider == self.vol_sl: self._move_vol_btn()
	def _slider_release(self, slider, event): slider._drag_offset = None
	def _on_vol_double_click(self, event):
		if event.button() == QtCore.Qt.MouseButton.LeftButton: _toggle_session_mute(self)
	def _fmt_in_box(self, format_doc=True, *_):
		if self._fmt_in: return
		self._fmt_in = True
		try:
			fmt = QTextCharFormat(); fmt.setForeground(QColor(39, 139, 34)); fmt.setTextOutline(_LOG_PEN_CLASSIC)
			qf = QFont("MS Shell Dlg 2", 11); qf.setBold(True); fmt.setFont(qf)
			doc = self.in_box.document()
			if format_doc and not doc.isEmpty():
				cur = QTextCursor(doc); cur.beginEditBlock(); cur.select(QTextCursor.SelectionType.Document); cur.mergeCharFormat(fmt); cur.endEditBlock()
			self.in_box.setCurrentCharFormat(fmt)
		finally: self._fmt_in = False
	def _apply_styles(self, factor):
		h_sz, in_pt, btn_pt, pad, rad = self._handle_size, 10, max(5, int(round(12 * factor))), max(1, int(round(5 * factor))), max(1, int(round(5 * factor)))
		self.vol_sl.setStyleSheet(_sl_css_classic(max(10, int(round(69 * factor))), h_sz))
		self.log_sl.setStyleSheet(_sl_css_classic(max(10, int(round(136 * factor))), h_sz))
		self.in_sl.setStyleSheet(_sl_css_classic(max(10, int(round(69 * factor))), h_sz))
		bg = "rgba(0, 0, 0, 140)" if getattr(self, "_dark_bg", False) else "rgba(172, 172, 172, 96)"
		self.in_box.setStyleSheet(f'background-color: {bg}; font: 75 {in_pt}pt "Consolas"; color: rgb(39, 139, 34); border: 0.25px solid black; padding: {pad}px; border-radius: {rad}px;')
		self.log_box.setStyleSheet(
			f'QTextBrowser {{ background-color: {bg}; font: 75 {in_pt}pt "Consolas"; color: rgb(255, 165, 0); border: 1px solid black; padding: {pad}px; border-radius: {rad}px; }}\n'
			f'QTextBrowser QScrollBar:vertical {{ background: transparent; width: {max(4, int(round(10 * factor)))}px; margin: 0px; padding: 0px; }}\n'
			'QTextBrowser QScrollBar::add-page:vertical, QTextBrowser QScrollBar::sub-page:vertical { background: rgba(58, 58, 58, 0); }\n'
			f'QTextBrowser QScrollBar::handle:vertical {{ border-image: url(Data/IMG/8e.png); width: {h_sz}px; height: {h_sz}px; min-height: {h_sz}px; max-height: {h_sz}px; }}\n'
			'QTextBrowser QScrollBar::add-line:vertical, QTextBrowser QScrollBar::sub-line:vertical { height: 0px; width: 0px; background: none; border: none; }'
		)
		self.vol_btn.setStyleSheet(f'QPushButton {{ background-color: rgba(172, 172, 172, 0); font: 75 {in_pt}pt "Terminal"; color: rgba(255, 0, 0, 191); border: 0.25px solid rgba(0, 0, 0, 191); padding: {pad}px; border-radius: {rad}px; }}')
		self.exit_btn.setStyleSheet(_btn_css_classic("255, 0, 0", btn_pt)); self.top_btn.setStyleSheet(_btn_css_classic("255, 165, 0", btn_pt, checked_mode=True))
		ob = _btn_css_classic("255, 165, 0", btn_pt)
		for b in (self.cfg_btn, self.mic_btn, self.file_btn, self.send_btn): b.setStyleSheet(ob)
	def set_scale(self, factor):
		self._scale_factor = factor
		if self._anim_timer.isActive():
			self._anim_timer.stop(); self._anim_step = 0
			if self._anim_dir < 0:
				for w in self._drawer_widgets: w.hide()
			self._anim_dir = 0
		bw, bh = self._base_size; self.setFixedSize(max(1, int(round(bw * factor))), max(1, int(round(bh * factor))))
		for w, (x, y, ww, wh) in self._base_static.items():
			sw, sh = max(1, int(round(ww * factor))), max(1, int(round(wh * factor)))
			if w in self._fixed_widgets: w.setFixedSize(sw, sh)
			w.setGeometry(int(round(x * factor)), int(round(y * factor)), sw, sh)
		is_open = self.log_box.isVisible()
		for w, (cr, orr) in self._base_drawer.items():
			x, y, ww, wh = orr if is_open else cr; sw, sh = max(1, int(round(ww * factor))), max(1, int(round(wh * factor)))
			if w in self._fixed_widgets: w.setFixedSize(sw, sh)
			w.setGeometry(int(round(x * factor)), int(round(y * factor)), sw, sh)
		h_sz = max(10, int(round(40 * factor))); self._handle_size, self._handle_half = h_sz, h_sz // 2
		if not self._icon_raw.isNull(): self._icon_mask = self._icon_raw.scaled(h_sz, h_sz, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation).mask()
		self._apply_styles(factor)
		for s in (self.vol_sl, self.log_sl, self.in_sl): s._last_mask_pos = None
		self._update_slider_hitbox(0); self._update_slider_hitbox(2); self._update_slider_hitbox(3); self._fmt_in_box(True); self._move_vol_btn(); _clamp_win_to_screen(self)
	def eventFilter(self, obj, event):
		if obj == self.in_box and event.type() == QEvent.Type.KeyPress:
			if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
				txt = self.in_box.toPlainText()
				if txt.strip() and not is_busy:
					send_msg(txt); self.in_box.clear()
					if self.pinned == 0: self.hide()
				return True
			if event.key() == Qt.Key.Key_Escape: self.hide(); return True
		return super().eventFilter(obj, event)
	def mousePressEvent(self, event: QMouseEvent):
		pos = event.position().toPoint()
		in_drag, in_pin = self.drag_lbl.geometry().contains(pos), self.pin_lbl.geometry().contains(pos)
		if not (in_drag or in_pin): super().mousePressEvent(event); return
		btn = event.button()
		if btn == Qt.MouseButton.RightButton:
			if in_pin: self.pinned = 0
			else: self.hide()
		elif btn == Qt.MouseButton.LeftButton:
			if in_pin: self.pinned = 1
			else: self._drag_offset = event.globalPosition().toPoint() - self.pos()
		elif btn == Qt.MouseButton.MiddleButton and not self._anim_timer.isActive():
			if self.log_box.isVisible(): self._anim_dir = -1
			else:
				for w in self._drawer_widgets: w.show()
				self._update_slider_hitbox(3); self._anim_dir = 1
			self._anim_step = 0; self._anim_timer.start(16)
		event.accept()
	def _move_drawer_t(self, t):
		f = self._scale_factor
		for w, ((cx, cy, _, _), (ox, oy, _, _)) in self._base_drawer.items():
			w.move(int(round((cx + (ox - cx) * t) * f)), int(round((cy + (oy - cy) * t) * f)))
	def _step_drawer_anim(self):
		self._anim_step += 1; done = self._anim_step >= 55
		t = (1.0 if done else self._anim_step / 55.0) if self._anim_dir > 0 else (0.0 if done else 1.0 - self._anim_step / 55.0)
		self._move_drawer_t(t)
		if done:
			self._anim_timer.stop(); self._anim_step = 0
			if self._anim_dir < 0:
				for w in self._drawer_widgets: w.hide()
			self._anim_dir = 0
	def mouseMoveEvent(self, event: QMouseEvent):
		if self._drag_offset is not None: self.move(event.globalPosition().toPoint() - self._drag_offset)
		else: super().mouseMoveEvent(event)
	def mouseReleaseEvent(self, event: QMouseEvent):
		had_drag = self._drag_offset is not None
		self._drag_offset = None
		if had_drag: _clamp_win_to_screen(self)
		super().mouseReleaseEvent(event)
	def _toggle_topmost(self, checked):
		flags = self.windowFlags()
		self.setWindowFlags((flags | Qt.WindowType.WindowStaysOnTopHint) if checked else (flags & ~Qt.WindowType.WindowStaysOnTopHint)); self.show()
	def _toggle_cfg(self): _cfg_toggle_cfg_popup(self)
	def _on_file_picked(self, file_name): _handle_picked_media_file(self, file_name)
	def _pick_file(self): _pick_media_file_dialog(self)
	def _on_send_btn(self):
		if is_busy: toggle_stop(); return
		txt = self.in_box.toPlainText()
		if txt.strip(): send_msg(txt); self.in_box.clear()

#### CHAT & INPUT POPUP (MODERN HUD / chat_win_modern) ####
def _hud_btn_css(pt, rad=6, tone="neutral", checkable=False):
	if tone == "live":
		return (f'QPushButton {{ background-color: rgba(28, 30, 40, 225); color: rgb(225, 228, 236); border: 1px solid rgba(255, 110, 45, 95); border-radius: {rad}px; font: 700 {pt}pt "Consolas"; padding: 2px 7px; }}\n'
				"QPushButton:hover { background-color: rgba(55, 24, 24, 235); border-color: rgb(248, 113, 113); }\n"
				"QPushButton:checked { background-color: rgba(210, 38, 48, 240); color: rgb(255, 245, 245); border: 1px solid rgb(255, 155, 130); }")
	if tone == "primary":
		return (f'QPushButton {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(225, 82, 22), stop:1 rgb(245, 145, 34)); color: rgb(16, 12, 8); border: 1px solid rgb(255, 198, 100); border-radius: {rad}px; font: 700 {pt}pt "Consolas"; padding: 2px 10px; }}\n'
				"QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(245, 100, 34), stop:1 rgb(255, 165, 55)); }\n"
				"QPushButton:pressed { background-color: rgb(180, 62, 16); color: white; }")
	if tone == "danger":
		return (f'QPushButton {{ background-color: rgba(165, 34, 34, 225); color: rgb(255, 230, 225); border: 1px solid rgba(255, 110, 95, 165); border-radius: {rad}px; font: 700 {pt}pt "Consolas"; padding: 2px 8px; }}\n'
				"QPushButton:hover { background-color: rgb(220, 45, 45); color: white; }")
	if tone == "mic_on":
		return (f'QPushButton {{ background-color: rgba(215, 42, 42, 235); color: white; border: 1px solid rgb(255, 145, 120); border-radius: {rad}px; font: 700 {pt}pt "Consolas"; padding: 2px 7px; }}')
	if tone == "mic_stt":
		return (f'QPushButton {{ background-color: rgba(24, 155, 82, 235); color: white; border: 1px solid rgb(110, 240, 165); border-radius: {rad}px; font: 700 {pt}pt "Consolas"; padding: 2px 7px; }}')
	chk = ("QPushButton:checked { background-color: rgba(220, 105, 24, 225); color: rgb(18, 12, 8); border: 1px solid rgb(255, 195, 95); }\n" if checkable else "")
	return (f'QPushButton {{ background-color: rgba(26, 29, 38, 220); color: rgb(245, 188, 110); border: 1px solid rgba(255, 115, 40, 85); border-radius: {rad}px; font: 600 {pt}pt "Consolas"; padding: 2px 6px; }}\n'
			"QPushButton:hover { background-color: rgba(54, 30, 22, 235); border-color: rgb(255, 155, 50); color: rgb(255, 225, 175); }\n"
			"QPushButton:pressed { background-color: rgba(115, 42, 18, 235); }\n" + chk +
			"QPushButton:disabled { background-color: rgba(18, 20, 26, 170); color: rgb(110, 95, 85); border-color: rgba(110, 50, 35, 65); }")

class ChatWinModern(QWidget):
	def __init__(self):
		super().__init__(); self.setObjectName("ChatWinModern"); self.setWindowTitle("Chat")
		self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
		self.setAcceptDrops(True)
		self._scale_factor, self._dark_bg, self.pinned, self._drawer_open = 1.0, True, 1, True
		self._drag_offset, self._anim_dir, self._anim_step = None, 0, 0
		self._anim_timer = QTimer(self); self._anim_timer.timeout.connect(self._step_drawer_anim)
		self._fmt_in, self._pid, self._vol_ctl = False, os.getpid(), None
		self._status_text, self._status_kind, self._mic_raw = "READY", "ready", "⭕"
		self._base_w, self._base_h = 408, 412
		# Top drawer card (Log + Header)
		self.drawer_frame = QtWidgets.QFrame(self)
		self.drawer_hdr = QtWidgets.QFrame(self.drawer_frame)
		self.status_dot = QtWidgets.QLabel(self.drawer_hdr)
		self.title_lbl = QtWidgets.QLabel("SOMALYVIA", self.drawer_hdr)
		self.status_pill = QtWidgets.QLabel("READY", self.drawer_hdr); self.status_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
		self.pin_btn = QtWidgets.QPushButton("PIN", self.drawer_hdr); self.pin_btn.setCheckable(True); self.pin_btn.setChecked(True); self.pin_btn.setToolTip("Keep panel open after sending"); self.pin_btn.toggled.connect(self._on_pin_toggled)
		self.top_btn = QtWidgets.QPushButton("TOP", self.drawer_hdr); self.top_btn.setCheckable(True); self.top_btn.setChecked(True); self.top_btn.setToolTip("Always on top"); self.top_btn.toggled.connect(self._toggle_topmost)
		self.clear_btn = QtWidgets.QPushButton("CLR", self.drawer_hdr); self.clear_btn.setToolTip("Clear conversation memory"); self.clear_btn.clicked.connect(self._on_clear_btn)
		self.cfg_btn = QtWidgets.QPushButton("CFG", self.drawer_hdr); self.cfg_btn.setToolTip("Open Control Center"); self.cfg_btn.clicked.connect(self._toggle_cfg)
		self.exit_btn = QtWidgets.QPushButton("✕", self.drawer_hdr); self.exit_btn.setToolTip("Exit Somalyvia"); self.exit_btn.clicked.connect(shutdown)
		self.log_box = QtWidgets.QTextBrowser(self.drawer_frame)
		self.log_box.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
		self.log_box.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
		self.log_box.setTabStopDistance(28.0)
		# Bottom command dock card (Grip + Volume + Composer + Action Buttons)
		self.dock_frame = QtWidgets.QFrame(self)
		self.dock_hdr = QtWidgets.QFrame(self.dock_frame)
		self.emblem_lbl = QtWidgets.QLabel(self.dock_hdr); self.emblem_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
		self._emblem_pix = QPixmap("Data/IMG/8.png") if os.path.exists("Data/IMG/8.png") else QPixmap()
		self.drawer_btn = QtWidgets.QPushButton("▾ LOG", self.dock_hdr); self.drawer_btn.setToolTip("Expand / collapse chat log"); self.drawer_btn.clicked.connect(self._toggle_drawer)
		self.vol_btn = QtWidgets.QPushButton("🔊", self.dock_hdr); self.vol_btn.setToolTip("Mute / unmute voice"); self.vol_btn.clicked.connect(self._on_vol_mute_click)
		self.vol_sl = QtWidgets.QSlider(Qt.Orientation.Horizontal, self.dock_hdr); self.vol_sl.setRange(0, 100); self.vol_sl.setValue(100); self.vol_sl.setToolTip("Somalyvia volume")
		self.vol_sl.valueChanged.connect(self._set_app_volume)
		self.hide_btn = QtWidgets.QPushButton("—", self.dock_hdr); self.hide_btn.setToolTip("Hide chat dock (right-click cursor orb to reopen)"); self.hide_btn.clicked.connect(self.hide)
		self.in_box = QtWidgets.QTextEdit(self.dock_frame); self.in_box.setAcceptRichText(False)
		self.in_box.setPlaceholderText("Message Somalyvia... (Enter to send, Shift+Enter newline)")
		self.in_box.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
		self.in_box.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
		self.in_box.setTabStopDistance(28.0)
		self.live_btn = QtWidgets.QPushButton("● LIVE", self.dock_frame); self.live_btn.setCheckable(True); self.live_btn.setToolTip(f"Toggle {LIVE_CAPTURE_FPS} FPS live screen + audio commentary feed (no disk files)"); self.live_btn.clicked.connect(self._on_live_btn)
		self.snap_btn = QtWidgets.QPushButton("SNAP", self.dock_frame); self.snap_btn.setToolTip("Capture high-res screen snapshot (/screen)"); self.snap_btn.clicked.connect(self._on_snap_btn)
		self.mic_btn = QtWidgets.QPushButton("MIC", self.dock_frame); self.mic_btn.setToolTip("Voice push-to-talk (Vosk)"); self.mic_btn.clicked.connect(stt_toggle)
		self.file_btn = QtWidgets.QPushButton("FILE", self.dock_frame); self.file_btn.setToolTip("Attach image, audio, video, or document"); self.file_btn.clicked.connect(self._pick_file)
		self.send_btn = QtWidgets.QPushButton("SEND", self.dock_frame); self.send_btn.setToolTip("Send message / Stop generation"); self.send_btn.clicked.connect(self._on_send_btn)
		for b in (self.pin_btn, self.top_btn, self.clear_btn, self.cfg_btn, self.exit_btn, self.drawer_btn, self.vol_btn, self.hide_btn, self.live_btn, self.snap_btn, self.mic_btn, self.file_btn, self.send_btn):
			b.setCursor(Qt.CursorShape.PointingHandCursor)
		self.drawer_hdr.installEventFilter(self); self.dock_hdr.installEventFilter(self); self.in_box.installEventFilter(self)
		self.in_box.textChanged.connect(functools.partial(self._fmt_in_box, True))
		self.in_box.currentCharFormatChanged.connect(functools.partial(self._fmt_in_box, False))
		self.dock_frame.raise_()
		self._relayout(1.0); self._apply_styles(1.0); self._fmt_in_box(True); self.log_box.clear()
		self.log_box.append = types.MethodType(append_log, self.log_box)
		QtCore.QTimer.singleShot(500, self._sync_initial_volume)
	def _relayout(self, f):
		def S(v): return max(1, int(round(v * f)))
		W, H = S(self._base_w), S(self._base_h)
		self.setFixedSize(W, H)
		drw_h, dock_h, gap = S(248), S(156), S(8)
		self._drw_open_y, self._drw_closed_y = 0, drw_h + gap
		cur_drw_y = self._drw_open_y if self._drawer_open else self._drw_closed_y
		self.drawer_frame.setGeometry(0, cur_drw_y, W, drw_h)
		self.drawer_hdr.setGeometry(1, 1, W - 2, S(32))
		self.status_dot.setGeometry(S(10), S(11), S(9), S(9))
		self.title_lbl.setGeometry(S(24), 0, S(76), S(32))
		self.status_pill.setGeometry(S(102), S(6), S(104), S(20))
		bx = W - S(8)
		for b, bw in ((self.exit_btn, 26), (self.cfg_btn, 36), (self.clear_btn, 36), (self.top_btn, 36), (self.pin_btn, 36)):
			sw = S(bw); bx -= sw
			b.setGeometry(bx, S(4), sw, S(24))
			bx -= S(4)
		self.log_box.setGeometry(S(8), S(36), W - S(16), drw_h - S(44))
		self.dock_frame.setGeometry(0, drw_h + gap, W, dock_h)
		self.dock_hdr.setGeometry(1, 1, W - 2, S(30))
		if not self._emblem_pix.isNull():
			self.emblem_lbl.setGeometry(S(8), S(5), S(20), S(20))
			self.emblem_lbl.setPixmap(self._emblem_pix.scaled(S(20), S(20), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
		else:
			self.emblem_lbl.setGeometry(S(8), S(5), S(18), S(20)); self.emblem_lbl.setText("◆")
		self.drawer_btn.setGeometry(S(32), S(4), S(62), S(22))
		self.hide_btn.setGeometry(W - S(32), S(4), S(24), S(22))
		self.vol_sl.setGeometry(W - S(116), S(6), S(78), S(18))
		self.vol_btn.setGeometry(W - S(146), S(4), S(26), S(22))
		self.in_box.setGeometry(S(8), S(36), W - S(16), S(72))
		ay, ah = S(114), S(32)
		self.live_btn.setGeometry(S(8), ay, S(82), ah)
		self.snap_btn.setGeometry(S(96), ay, S(64), ah)
		self.mic_btn.setGeometry(S(166), ay, S(64), ah)
		self.file_btn.setGeometry(S(236), ay, S(64), ah)
		self.send_btn.setGeometry(S(306), ay, W - S(314), ah)
		self.dock_frame.raise_()
	def _apply_styles(self, factor):
		def S(v): return max(1, int(round(v * factor)))
		rad = max(5, S(10)); sm_rad = max(3, S(6))
		btn_pt = max(6, int(round(8 * factor)))
		in_pt = max(7, int(round(9.5 * factor)))
		dark = getattr(self, "_dark_bg", True)
		card_bg = "rgba(13, 15, 21, 236)" if dark else "rgba(24, 27, 36, 178)"
		hdr_bg = "rgba(24, 20, 26, 238)" if dark else "rgba(32, 34, 44, 195)"
		well_bg = "rgba(8, 10, 15, 224)" if dark else "rgba(18, 20, 28, 165)"
		border_c = "rgba(255, 115, 35, 145)" if dark else "rgba(255, 155, 65, 165)"
		self.drawer_frame.setStyleSheet(f'QFrame {{ background-color: {card_bg}; border: 1px solid {border_c}; border-radius: {rad}px; }}')
		self.dock_frame.setStyleSheet(f'QFrame {{ background-color: {card_bg}; border: 1px solid {border_c}; border-radius: {rad}px; }}')
		self.drawer_hdr.setStyleSheet(f'background-color: {hdr_bg}; border: none; border-top-left-radius: {rad}px; border-top-right-radius: {rad}px; border-bottom: 1px solid rgba(255, 115, 35, 90);')
		self.dock_hdr.setStyleSheet(f'background-color: {hdr_bg}; border: none; border-top-left-radius: {rad}px; border-top-right-radius: {rad}px; border-bottom: 1px solid rgba(255, 115, 35, 90);')
		self.title_lbl.setStyleSheet(f'background: transparent; border: none; color: rgb(255, 185, 85); font: 700 {max(6, int(round(8.5 * factor)))}pt "Consolas";')
		self.emblem_lbl.setStyleSheet(f'background: transparent; border: none; color: rgb(255, 140, 45); font: 700 {btn_pt}pt "Consolas";')
		sb_w = max(4, S(6))
		self.log_box.setStyleSheet(
			f'QTextBrowser {{ background-color: {well_bg}; font: {in_pt}pt "Segoe UI"; color: rgb(232, 236, 244); border: 1px solid rgba(255, 115, 35, 65); padding: {S(6)}px; border-radius: {sm_rad}px; }}\n'
			f'QTextBrowser QScrollBar:vertical {{ background: rgba(12, 14, 20, 140); width: {sb_w}px; margin: 2px 0; border-radius: {sb_w // 2}px; }}\n'
			f'QTextBrowser QScrollBar::handle:vertical {{ background: rgba(255, 130, 45, 180); min-height: {S(20)}px; border-radius: {sb_w // 2}px; }}\n'
			'QTextBrowser QScrollBar::add-line:vertical, QTextBrowser QScrollBar::sub-line:vertical { height: 0px; width: 0px; background: none; border: none; }'
		)
		self.in_box.setStyleSheet(
			f'QTextEdit {{ background-color: {well_bg}; font: 600 {in_pt}pt "Consolas"; color: rgb(92, 235, 138); border: 1px solid rgba(255, 115, 35, 85); padding: {S(6)}px; border-radius: {sm_rad}px; }}\n'
			f'QTextEdit QScrollBar:vertical {{ background: transparent; width: {sb_w}px; }}\n'
			f'QTextEdit QScrollBar::handle:vertical {{ background: rgba(92, 235, 138, 130); border-radius: {sb_w // 2}px; }}\n'
			'QTextEdit QScrollBar::add-line:vertical, QTextEdit QScrollBar::sub-line:vertical { height: 0px; width: 0px; }'
		)
		self.vol_sl.setStyleSheet(
			f'QSlider::groove:horizontal {{ height: {max(3, S(4))}px; background: rgba(45, 48, 60, 220); border-radius: {max(1, S(2))}px; }}\n'
			f'QSlider::sub-page:horizontal {{ background: rgb(255, 135, 40); border-radius: {max(1, S(2))}px; }}\n'
			f'QSlider::handle:horizontal {{ background: rgb(255, 200, 100); border: 1px solid rgb(200, 75, 20); width: {S(11)}px; height: {S(11)}px; margin: -{S(4)}px 0; border-radius: {S(5)}px; }}'
		)
		nb = _hud_btn_css(btn_pt, sm_rad, "neutral")
		cb = _hud_btn_css(btn_pt, sm_rad, "neutral", checkable=True)
		self.pin_btn.setStyleSheet(cb); self.top_btn.setStyleSheet(cb)
		for b in (self.clear_btn, self.cfg_btn, self.drawer_btn, self.vol_btn, self.hide_btn, self.snap_btn, self.file_btn): b.setStyleSheet(nb)
		self.exit_btn.setStyleSheet(_hud_btn_css(btn_pt, sm_rad, "danger"))
		self.live_btn.setStyleSheet(_hud_btn_css(btn_pt, sm_rad, "live"))
		self.set_send_visual(is_busy)
		self.set_mic_visual(self._mic_raw, self.mic_btn.isEnabled())
		self.set_status(self._status_text, self._status_kind)
	def set_status(self, text, kind="ready"):
		self._status_text, self._status_kind = str(text), str(kind)
		f = self._scale_factor
		pt = max(6, int(round(7 * f)))
		rad = max(3, int(round(5 * f)))
		colors = {
			"ready": ("rgb(74, 222, 128)", "rgba(22, 75, 44, 180)", "rgba(74, 222, 128, 120)"),
			"live": ("rgb(248, 113, 113)", "rgba(120, 24, 30, 210)", "rgba(248, 113, 113, 165)"),
			"thinking": ("rgb(255, 195, 75)", "rgba(95, 58, 16, 210)", "rgba(255, 175, 55, 155)"),
			"speaking": ("rgb(255, 145, 55)", "rgba(110, 42, 14, 215)", "rgba(255, 130, 45, 165)"),
			"mic": ("rgb(250, 95, 95)", "rgba(115, 22, 22, 220)", "rgba(250, 95, 95, 180)"),
		}
		fg, bg, bd = colors.get(kind, colors["ready"])
		self.status_dot.setStyleSheet(f'background-color: {fg}; border: none; border-radius: {max(2, self.status_dot.width() // 2)}px;')
		self.status_pill.setText(self._status_text)
		self.status_pill.setStyleSheet(f'background-color: {bg}; color: {fg}; border: 1px solid {bd}; border-radius: {rad}px; font: 700 {pt}pt "Consolas"; padding: 0 4px;')
		if "cr_win" in globals(): cr_win.update()
	def set_send_visual(self, busy):
		sm_rad = max(3, int(round(6 * self._scale_factor)))
		btn_pt = max(6, int(round(8 * self._scale_factor)))
		if busy:
			self.send_btn.setText("■ STOP"); self.send_btn.setStyleSheet(_hud_btn_css(btn_pt, sm_rad, "danger"))
		else:
			self.send_btn.setText("SEND"); self.send_btn.setStyleSheet(_hud_btn_css(btn_pt, sm_rad, "primary"))
	def set_mic_visual(self, raw_state, enabled):
		self._mic_raw = raw_state
		sm_rad = max(3, int(round(6 * self._scale_factor)))
		btn_pt = max(6, int(round(8 * self._scale_factor)))
		self.mic_btn.setEnabled(enabled)
		if raw_state == "🔴":
			self.mic_btn.setText("● REC"); self.mic_btn.setStyleSheet(_hud_btn_css(btn_pt, sm_rad, "mic_on"))
		elif raw_state == "🟢":
			self.mic_btn.setText("STT.."); self.mic_btn.setStyleSheet(_hud_btn_css(btn_pt, sm_rad, "mic_stt"))
		else:
			self.mic_btn.setText("MIC"); self.mic_btn.setStyleSheet(_hud_btn_css(btn_pt, sm_rad, "neutral"))
		if "cr_win" in globals(): cr_win.update()
	def set_live_visual(self, active):
		self.live_btn.setChecked(bool(active))
		self.live_btn.setText("■ LIVE" if active else "● LIVE")
		if "cr_win" in globals(): cr_win.update()
	def _on_pin_toggled(self, checked):
		self.pinned = 1 if checked else 0
	def _get_vol_ctl(self): return _get_session_vol_ctl(self)
	def _set_app_volume(self, vx): _set_session_app_volume(self, vx)
	def _sync_initial_volume(self): _sync_session_initial_volume(self, move_btn=False)
	def _on_vol_mute_click(self): _toggle_session_mute(self)
	def _fmt_in_box(self, format_doc=True, *_):
		if self._fmt_in: return
		self._fmt_in = True
		try:
			fmt = QTextCharFormat(); fmt.setForeground(QColor(92, 235, 138))
			qf = QFont("Consolas", max(7, int(round(9.5 * self._scale_factor)))); qf.setBold(True); fmt.setFont(qf)
			doc = self.in_box.document()
			if format_doc and not doc.isEmpty():
				cur = QTextCursor(doc); cur.beginEditBlock(); cur.select(QTextCursor.SelectionType.Document); cur.mergeCharFormat(fmt); cur.endEditBlock()
			self.in_box.setCurrentCharFormat(fmt)
		finally: self._fmt_in = False
	def set_scale(self, factor):
		self._scale_factor = float(factor)
		if self._anim_timer.isActive():
			self._anim_timer.stop(); self._anim_step = 0
			if self._anim_dir < 0: self.drawer_frame.hide(); self._drawer_open = False
			elif self._anim_dir > 0: self.drawer_frame.show(); self._drawer_open = True
			self._anim_dir = 0
		self._relayout(self._scale_factor); self._apply_styles(self._scale_factor); self._fmt_in_box(True); _clamp_win_to_screen(self)
	def _toggle_drawer(self):
		if self._anim_timer.isActive(): return
		if self._drawer_open:
			self._anim_dir = -1; self.drawer_btn.setText("▴ LOG")
		else:
			self.drawer_frame.show(); self._anim_dir = 1; self.drawer_btn.setText("▾ LOG")
		self._anim_step = 0; self._anim_timer.start(16)
	def _step_drawer_anim(self):
		self._anim_step += 1; steps = 16; done = self._anim_step >= steps
		t = (1.0 if done else self._anim_step / float(steps)) if self._anim_dir > 0 else (0.0 if done else 1.0 - self._anim_step / float(steps))
		ease = 1.0 - (1.0 - t) ** 3
		y = int(round(self._drw_closed_y + (self._drw_open_y - self._drw_closed_y) * ease))
		self.drawer_frame.move(0, y)
		if done:
			self._anim_timer.stop(); self._anim_step = 0
			if self._anim_dir < 0:
				self.drawer_frame.hide(); self._drawer_open = False
			else:
				self._drawer_open = True
			self._anim_dir = 0
	def eventFilter(self, obj, event):
		if obj == self.in_box and event.type() == QEvent.Type.KeyPress:
			if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
				txt = self.in_box.toPlainText()
				if txt.strip() and not is_busy:
					send_msg(txt); self.in_box.clear()
					if self.pinned == 0: self.hide()
				return True
			if event.key() == Qt.Key.Key_Escape: self.hide(); return True
		elif obj in (self.drawer_hdr, self.dock_hdr):
			et = event.type()
			if et == QEvent.Type.MouseButtonPress:
				b = event.button()
				if b == Qt.MouseButton.LeftButton:
					self._drag_offset = event.globalPosition().toPoint() - self.pos(); return True
				elif b == Qt.MouseButton.RightButton:
					self.hide(); return True
				elif b == Qt.MouseButton.MiddleButton:
					self._toggle_drawer(); return True
			elif et == QEvent.Type.MouseMove and self._drag_offset is not None:
				self.move(event.globalPosition().toPoint() - self._drag_offset); return True
			elif et == QEvent.Type.MouseButtonRelease:
				had_drag = self._drag_offset is not None
				self._drag_offset = None
				if had_drag: _clamp_win_to_screen(self)
				return True
		return super().eventFilter(obj, event)
	def dragEnterEvent(self, event):
		if event.mimeData().hasUrls(): event.acceptProposedAction()
		else: super().dragEnterEvent(event)
	def dropEvent(self, event):
		if event.mimeData().hasUrls():
			for url in event.mimeData().urls():
				lp = url.toLocalFile()
				if lp: self._on_file_picked(lp)
			event.acceptProposedAction()
		else: super().dropEvent(event)
	def _toggle_topmost(self, checked):
		flags = self.windowFlags()
		self.setWindowFlags((flags | Qt.WindowType.WindowStaysOnTopHint) if checked else (flags & ~Qt.WindowType.WindowStaysOnTopHint)); self.show()
	def _toggle_cfg(self): _cfg_toggle_cfg_popup(self)
	def _on_file_picked(self, file_name): _handle_picked_media_file(self, file_name)
	def _pick_file(self): _pick_media_file_dialog(self)
	def _on_clear_btn(self, *_):
		if not is_busy: send_msg("/clear")
	def _on_live_btn(self, *_):
		live_feed_toggle()
	def _on_snap_btn(self):
		if is_busy: return
		txt = self.in_box.toPlainText().strip()
		cmd = f"/screen {txt}" if txt else "/screen"
		self.in_box.clear(); send_msg(cmd)
		if self.pinned == 0: self.hide()
	def _on_send_btn(self):
		if is_busy: toggle_stop(); return
		txt = self.in_box.toPlainText()
		if txt.strip():
			send_msg(txt); self.in_box.clear()
			if self.pinned == 0: self.hide()

def switch_gui(target_style="modern"):
	global chat_win, cfg_win, CURRENT_GUI_STYLE, chat_win_modern, cfg_win_modern, chat_win_classic, cfg_win_classic
	target_style = str(target_style).lower().strip()
	if target_style not in ("modern", "classic"): target_style = "modern"
	if target_style == CURRENT_GUI_STYLE and chat_win is not None: return
	old_chat = chat_win
	old_cfg = cfg_win
	was_chat_visible = old_chat.isVisible() if old_chat is not None else False
	was_cfg_visible = old_cfg.isVisible() if old_cfg is not None else False
	old_pos_chat = old_chat.pos() if old_chat is not None else None
	old_pos_cfg = old_cfg.pos() if old_cfg is not None else None
	old_text = old_chat.in_box.toPlainText() if old_chat is not None else ""

	new_chat = chat_win_classic if target_style == "classic" else chat_win_modern
	new_cfg = cfg_win_classic if target_style == "classic" else cfg_win_modern

	if old_chat is not None and old_chat is not new_chat: old_chat.hide()
	if old_cfg is not None and old_cfg is not new_cfg: old_cfg.hide()

	log_doc.setParent(new_chat)
	new_chat.log_box.setDocument(log_doc)
	new_chat.log_box.append = types.MethodType(append_log, new_chat.log_box)
	if old_text: new_chat.in_box.setPlainText(old_text)
	new_chat.set_live_visual(live_feed_active)
	new_chat.set_send_visual(is_busy)

	if old_cfg is not None:
		new_cfg.cur_mdl = old_cfg.cur_mdl; new_cfg.sel_mdl = old_cfg.sel_mdl
		new_cfg.cur_vrm = old_cfg.cur_vrm; new_cfg.sel_vrm = old_cfg.sel_vrm
		new_cfg.sel_mode = old_cfg.sel_mode
		new_cfg.cur_sid = old_cfg.cur_sid; new_cfg._events = list(old_cfg._events)
		if hasattr(new_cfg, "model_btns"):
			for i, b in enumerate(new_cfg.model_btns, 1): b.setChecked(i == new_cfg.sel_mdl)
		if hasattr(new_cfg, "vrm_btns"):
			for i, b in enumerate(new_cfg.vrm_btns, 1): b.setChecked(i == new_cfg.sel_vrm)
		if hasattr(new_cfg, "mode_btn"):
			new_cfg.mode_btn.setText(f"MODE: {new_cfg.sel_mode.upper()}")
		if hasattr(new_cfg, "m_cmb") and hasattr(old_cfg, "m_cmb"):
			new_cfg.m_cmb.setCurrentIndex(old_cfg.m_cmb.currentIndex())
		for vi in range(new_cfg.v_cmb.count()):
			vdata = new_cfg.v_cmb.itemData(vi)
			if vdata and int(vdata[0]) == new_cfg.cur_sid:
				new_cfg.v_cmb.setCurrentIndex(vi); break
	for w in (new_cfg.v_cmb, new_cfg.v_test_btn, new_cfg.m_cmb, new_cfg.apply_btn, new_cfg.mode_btn, *new_cfg.model_btns, *new_cfg.vrm_btns):
		w.setEnabled(not is_busy)

	if old_pos_chat is not None: new_chat.move(old_pos_chat)
	if old_pos_cfg is not None: new_cfg.move(old_pos_cfg)
	_clamp_win_to_screen(new_chat); _clamp_win_to_screen(new_cfg)

	chat_win = new_chat
	cfg_win = new_cfg
	CURRENT_GUI_STYLE = target_style
	_cfg_sync_all_toggles()

	if was_chat_visible:
		chat_win.show(); chat_win.raise_()
	if was_cfg_visible:
		cfg_win.show(); cfg_win.raise_()
	if "cr_win" in globals() and cr_win is not None: cr_win.update()
	print(f"Active GUI switched to: {CURRENT_GUI_STYLE.upper()}")

#### CURSOR FOLLOWER WIDGET (CRWin / cr_win) ####

class CRWin(QWidget):
	def __init__(self):
		super().__init__(); self.setWindowTitle("Cursor Orb"); self.setMouseTracking(True); pix0 = QPixmap("Data/IMG/CR.png")
		self._has_img = not pix0.isNull()
		if self._has_img:
			pix = pix0.scaled(max(1, pix0.width() // 4), max(1, pix0.height() // 4), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
			self._orb_pix = pix
			self._classic_pix = pix
		else:
			pix = QPixmap(34, 34); pix.fill(Qt.GlobalColor.transparent)
			p = QtGui.QPainter(pix); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
			p.setBrush(QColor(22, 24, 32, 220)); p.setPen(QtGui.QPen(QColor(255, 140, 45, 220), 2.0))
			p.drawEllipse(3, 3, 28, 28); p.end()
			self._orb_pix = pix
			cpix = QPixmap(32, 32); cpix.fill(QColor(0, 170, 255, 180))
			self._classic_pix = cpix
		self.resize(self._orb_pix.size())
		self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
		self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
		self.pause_until, self.follow_timer = 0.0, QTimer(self)
		self.follow_timer.timeout.connect(self.follow_cursor); self.follow_timer.start(16)
	def paintEvent(self, event):
		p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
		classic = _is_classic_gui()
		p.drawPixmap(0, 0, self._classic_pix if classic else self._orb_pix)
		if not classic and (live_feed_active or mic_state != 0):
			col = QColor(248, 70, 70, 220) if (mic_state == 1 or live_feed_active) else QColor(74, 222, 128, 220)
			p.setPen(QtGui.QPen(col, 2.0)); p.setBrush(Qt.BrushStyle.NoBrush)
			p.drawEllipse(1, 1, max(2, self.width() - 3), max(2, self.height() - 3))
	def _open_chat_at(self, dx):
		p = self.pos(); x, y = int(p.x() + dx), int(p.y()); scr = QGuiApplication.screenAt(p) or QGuiApplication.primaryScreen()
		if scr is not None:
			av_g = scr.availableGeometry()
			x, y = max(av_g.left(), min(x, av_g.right() - chat_win.width() + 1)), max(av_g.top(), min(y, av_g.bottom() - chat_win.height() + 1))
		chat_win.move(x, y)
		if not chat_win.isVisible(): chat_win.show()
		chat_win.raise_(); chat_win.activateWindow()
	def mouseDoubleClickEvent(self, event):
		if event.button() == Qt.MouseButton.RightButton: self._open_chat_at(-chat_win.width() + 20)
	def mousePressEvent(self, event):
		global orb_mode
		b = event.button()
		if b == Qt.MouseButton.LeftButton: stt_toggle()
		elif b == Qt.MouseButton.RightButton: self._open_chat_at(30)
		elif b == Qt.MouseButton.MiddleButton: orb_mode = {0: 3, 3: 2, 2: 0}.get(orb_mode, 0)
	def follow_cursor(self):
		global orb_mode
		now = time.monotonic()
		if orb_mode == 1:
			orb_mode = 0; tgt = QCursor.pos() - QPoint(30, 30)
			if tgt != self.pos(): self.move(tgt)
			self.pause_until = now + 1.5; return
		if now < self.pause_until or orb_mode == 2: return
		if orb_mode in (0, 3):
			tgt = QCursor.pos() + (QPoint(5, 5) if orb_mode == 0 else QPoint(-30, -30))
			if tgt != self.pos(): self.move(tgt)

#### HOTKEY, [ATI] TIMER, SIGNAL WIRING & LAUNCH ####
def _on_hotkey_snap():
	global orb_mode
	orb_mode = 1
hotkey_listener = keyboard.GlobalHotKeys({"<ctrl>+<shift>+c": _on_hotkey_snap}); hotkey_listener.daemon = True; hotkey_listener.start()
cr_win = CRWin()
chat_win_modern = ChatWinModern()
cfg_win_modern = CfgWinModern()
chat_win_classic = ChatWinClassic()
cfg_win_classic = CfgWinClassic()

for _w in (chat_win_modern, chat_win_classic, cfg_win_modern, cfg_win_classic):
	_center_win_on_screen(_w)

chat_win = None
cfg_win = None
CURRENT_GUI_STYLE = ""

switch_gui(SELECTED_GUI_STYLE)

if os.path.exists("Data/IMG/I1.png"):
	app_icon = QIcon("Data/IMG/I1.png")
	for win in (cfg_win_modern, cfg_win_classic, cr_win, chat_win_modern, chat_win_classic):
		win.setWindowIcon(app_icon)
ati_timer = QTimer(); ati_timer.setSingleShot(True)
def _fire_ati():
	global _ati_streak
	if closing or live_feed_active: _ati_streak = 0; return
	tts_busy = tts_generating or (not tts_gen_queue.empty()) or (not tts_play_queue.empty()) or _audio_out_active or (time.monotonic() < _audio_out_until)
	if tts_busy or is_busy or llm_lock.locked():
		ati_timer.start(1000); return
	if _ati_streak >= ATI_MAX_CHAIN:
		_ati_streak = 0; return
	_ati_streak += 1
	dispatch_user_message("[ATI]", is_silent=True)
ati_timer.timeout.connect(_fire_ati)
def _on_ati_sched():
	if not closing and not live_feed_active and _ati_streak < ATI_MAX_CHAIN:
		ati_timer.start(ATI_DELAY_MS)
def _on_ati_stop():
	if ati_timer.isActive(): ati_timer.stop()
def _on_log(text, color_idx=0):
	if not closing and chat_win is not None:
		chat_win.log_box.append(text, color_idx)
		sb = chat_win.log_box.verticalScrollBar()
		sb.setValue(sb.maximum())
def _on_send_ui(txt):
	if not closing:
		ready = (txt == "✅")
		if chat_win is not None: chat_win.set_send_visual(not ready)
		if cfg_win is not None:
			for w in (cfg_win.v_cmb, cfg_win.v_test_btn, cfg_win.m_cmb, cfg_win.apply_btn, cfg_win.mode_btn, *cfg_win.model_btns, *cfg_win.vrm_btns):
				w.setEnabled(ready)
def _on_mic_ui(txt, enabled):
	if not closing and chat_win is not None: chat_win.set_mic_visual(txt, enabled)
def _on_live_ui(active):
	if not closing:
		if chat_win is not None: chat_win.set_live_visual(active)
		for cw in (cfg_win_modern, cfg_win_classic):
			if cw is not None and hasattr(cw, "set_live_visual"): cw.set_live_visual(active)
def _on_status_ui(text, kind):
	if not closing and chat_win is not None: chat_win.set_status(text, kind)
def _on_in_ui(text):
	if not closing and chat_win is not None: chat_win.in_box.append(text)
for sig, fn in ((ui_bridge.log_sig, _on_log), (ui_bridge.in_sig, _on_in_ui), (ui_bridge.send_sig, _on_send_ui),
				(ui_bridge.mic_sig, _on_mic_ui), (ui_bridge.live_sig, _on_live_ui), (ui_bridge.status_sig, _on_status_ui),
				(ui_bridge.ati_sched_sig, _on_ati_sched), (ui_bridge.ati_stop_sig, _on_ati_stop), (ui_bridge.gui_sig, switch_gui)):
	sig.connect(fn)
inited = True; chat_win.show(); cr_win.show()
print(f"TIME TO STARTUP (s): {time.perf_counter() - T0:.3f}")
l2d_timer = QTimer(); l2d_timer.setTimerType(Qt.TimerType.PreciseTimer)
def _l2d_tick():
	global render_mode, requested_render_mode, l2d_win, vrm_win, active_win
	if requested_render_mode != render_mode:
		_drain_queue(live2d_cmd_queue)
		saved_pos = _try(glfw.get_window_pos, active_win.window) if (active_win is not None and getattr(active_win, "window", None)) else None
		if requested_render_mode == "3d":
			if l2d_win is not None and getattr(l2d_win, "window", None):
				l2d_win.is_moving_window = l2d_win.is_moving_model = False; l2d_win._reset_mouth_state()
				if l2d_win.model is not None: _try(l2d_win.model.StopAllMotions)
				_try(glfw.make_context_current, None); _try(glfw.hide_window, l2d_win.window)
			try:
				target_vrm = cfg_win.get_selected_vrm_path()
				if vrm_win is None or vrm_win.terminated or not vrm_win.window:
					vrm_win = VRMWIN(vrm_path=target_vrm, cmd_queue=live2d_cmd_queue).init_window()
				else:
					glfw.make_context_current(vrm_win.window)
					if vrm_win.current_model_path != target_vrm: vrm_win._apply_model_switch(target_vrm)
					glfw.show_window(vrm_win.window)
					if getattr(vrm_win, "_keep_no_taskbar", None) is not None: _try(vrm_win._keep_no_taskbar, vrm_win.window, 0)
				if saved_pos is not None: _try(glfw.set_window_pos, vrm_win.window, saved_pos[0], saved_pos[1] - 70)
				vrm_win.state["moving_win"] = vrm_win.state["rotating"] = vrm_win.state["moving_model"] = vrm_win._speaking_mouth_active = vrm_win.auto_cycle = False
				vrm_win._mouth_target = vrm_win.mouth_weight = vrm_win.blend_time = vrm_win.clip_elapsed = 0.0
				vrm_win.anim_enabled, vrm_win.prev_pose = True, None; vrm_win.play_clip_by_name("SitGreet.vrma") or vrm_win.play_clip_by_name("Idle.vrma")
				vrm_win.clip_elapsed = 0.0; vrm_win.prev_time = time.time()
				active_win, render_mode, cfg_win.cur_vrm = vrm_win, "3d", cfg_win.sel_vrm
				cfg_win.notify_mode_switch(is_3d=True)
			except Exception as e:
				print("Failed to switch to 3D VRM:", e); ui_bridge.log_sig.emit(f"3D VRM Error: {e}", 1)
				requested_render_mode = "2d"; cfg_win.sel_mode = "2d"; cfg_win.mode_btn.setText("MODE: 2D"); cfg_win._pending_voice_update = None
				if vrm_win is not None: _try(vrm_win.cleanup, terminate_glfw=False); vrm_win = None
				if l2d_win is None or l2d_win.terminated or not l2d_win.window: l2d_win = L2DWin(MDL_PATHS[cfg_win.cur_mdl - 1])
				else: glfw.make_context_current(l2d_win.window); glfw.show_window(l2d_win.window)
				active_win, render_mode = l2d_win, "2d"
		else:
			if vrm_win is not None and getattr(vrm_win, "window", None):
				vrm_win.state["moving_win"] = vrm_win.state["rotating"] = vrm_win.state["moving_model"] = vrm_win._speaking_mouth_active = False
				vrm_win._mouth_target = vrm_win.mouth_weight = 0.0
				_try(glfw.make_context_current, None); _try(glfw.hide_window, vrm_win.window)
			target_mdl = MDL_PATHS[cfg_win.sel_mdl - 1]
			if l2d_win is None or l2d_win.terminated or not l2d_win.window: l2d_win = L2DWin(target_mdl)
			else:
				glfw.make_context_current(l2d_win.window)
				if l2d_win.current_model_path != target_mdl: l2d_win._apply_model_switch(target_mdl)
				else:
					l2d_win._reset_mouth_state()
					if l2d_win.model is not None: _try(l2d_win.model.StartMotion, "idle", 0, 1)
				glfw.show_window(l2d_win.window)
				if getattr(l2d_win, "_keep_no_taskbar", None) is not None: _try(l2d_win._keep_no_taskbar, l2d_win.window, 0)
			if saved_pos is not None: _try(glfw.set_window_pos, l2d_win.window, saved_pos[0], saved_pos[1] + 70)
			l2d_win.is_moving_window = l2d_win.is_moving_model = False
			active_win, render_mode, cfg_win.cur_mdl = l2d_win, "2d", cfg_win.sel_mdl
			cfg_win.notify_mode_switch(is_3d=False)
	if active_win is None or not active_win.step(): l2d_timer.stop(); shutdown()
l2d_timer.timeout.connect(_l2d_tick); l2d_timer.start(16)
QTimer.singleShot(300, functools.partial(send_msg, initial_prompt(), is_silent=True, show_ai_header=True))
sys.exit(app.exec())