# <img width="128" height="128" alt="8c" src="https://github.com/user-attachments/assets/0531431d-e84e-4a4f-930f-9c0c5fb57b44" /> Somalyvia

A local AI desktop companion powered by embedded `.gguf` language models, featuring an interactive cursor follower, voice input, multimodal attachments, and customizable 2D/3D character models.

<img width="377" height="666" alt="A1" src="https://github.com/user-attachments/assets/653aead2-3377-4110-8b58-f39174693c20" /><img width="196" height="581" alt="F1" src="https://github.com/user-attachments/assets/ee467b03-446b-47f7-95e3-bd72773b1c2d" /><img width="292" height="311" alt="E1" src="https://github.com/user-attachments/assets/3eb19a09-0310-4d57-bc91-d5c79bfa1f5d" />
<img width="508" height="422" alt="UI2" src="https://github.com/user-attachments/assets/2c03b99b-4901-4e71-8b94-84efd9bcaa98" />

---

## System Requirements

* **OS:** Windows 10 or Windows 11 (64-bit)
* **Storage:** ~6 GB free disk space (for installer files and installed application)
* **RAM:** 8 GB minimum (16 GB+ recommended depending on model size)
* **VRAM:**  4 GB minimum (8GB+ recommended)
* **Permissions:** Administrator privileges required once during installation

---

## Installation Instructions

> **Important:** Because Somalyvia packages a large local AI model (>4 GB), the installer is split across multiple files. **Keep all installer files in the exact same folder** before running setup.

1. **Download & Extract:**
   * If you downloaded a `.zip` archive, extract **all** contents into a single folder.
   * Verify that the following files are together in that folder:
     * `Somalyvia.exe`
     * `Somalyvia-1.bin`
     * `Somalyvia-2.bin`
     * `Somalyvia-3.bin`
2. **Run the Installer:**
   * Double-click `Somalyvia.exe`.
   * If Windows SmartScreen displays an *"Unknown Publisher"* prompt, click **More info** → **Run anyway**.
   * Click **Yes** when prompted by User Account Control (UAC) to allow installation.
3. **Complete Setup:**
   * Choose your preferred installation directory (defaults to `C:\Program Files\Somalyvia`).
   * Follow the on-screen wizard prompts and click **Install**.
   * Once finished, leave **Launch Somalyvia** checked and click **Finish** (or launch it anytime from your Desktop or Start Menu).
4. **Building/Cloning from Source**
   * Be sure to unzip model.zip.001 Data\AUD\kokoro-multi-lang-v1_0 to unpack the model.onnx file needed

---

## Usage
<img width="535" height="644" alt="UI1" src="https://github.com/user-attachments/assets/f70f2604-11ca-41d3-9864-a880bb8309d1" />

### Getting Started
* **Launch:** Open **Somalyvia** from your **Desktop shortcut** or **Start Menu > Somalyvia** (no administrator privileges required after installation).
* **First Startup:** Allow a few moments on initial launch while the local `.gguf` model loads into memory.

---

### <img width="128" height="128" alt="I256" src="https://github.com/user-attachments/assets/fd5ca7c9-ba8d-46ef-86bd-050a492ce17a" /> Controls Cursor Follower 
* **`Ctrl + Shift + C`:** Toggle cursor movement lock (freeze/unfreeze the follower).
* **Left-Click:** Start recording from your microphone; once finished, audio is automatically transcribed and sent to your desktop companion.
* **Middle-Click:** Cycle through following modes:
  * **Bottom-Right of Cursor** → **Middle of Cursor** → **Stationary** → *(repeats)*
* **Right-Click:** Spawn and move the **Main Window** to talk with your companion and view responses.
* **Double-Click:** Spawn and move the **Main Window** further to the left side of the screen.

---

### Main Window & Chat Controls
* **Move Window:** Click and drag the **green/orange orb** on the middle-left edge of the window.
* **Expand / Collapse Response History:** **Middle-click** the green/orange orb to toggle expanding or retracting the top section of the window where full conversation responses are displayed.
* **Hide Window:** **Right-click** the green orb on  the window to hide it.
* **Hide Window:** **Press Escape * with window clicked to hide it.
* **Always on Top:** Click the button in the **top-right corner** to toggle keeping the window pinned above other applications.

#### Input, Media & Audio Buttons
* **Attachments (Lightning:** Buttons to upload and send **Documents, Audio, Images, and Video** files.
* **Screen Capture:** Type `/screen` in the chat input to take and send a screenshot.
* **Text Input & Send:** Type a message and click the **Send** button to chat.
* **Microphone (Red Ring) Button:** Record voice input directly from the main window.
* **Volume / Text Slider:** Adjust playback volume using the slider; **right-click** the slider to toggle between the **Volume Slider** and **Text Speed/Size Slider**.

---
<img width="490" height="578" alt="UI2b" src="https://github.com/user-attachments/assets/2847e454-4ca2-4a58-b728-010f381ea2b1" />

---
### Settings & Companion Models (2D & 3D)
Click the **Settings** button to customize:
* **Scale:** Resize your desktop companion.
* **Voice Type:** Select your companion's text-to-speech voice.
* **Model Type:** Switch between available AI models.
* **Render Mode:** Switch between **2D** and **3D** character models.
------------------------------------------------------------------------
## Settings Window Detailed (`Settings`) 
Open the Settings panel by clicking the **⚙️** button in the expanded Chat window.
* **Move Settings Window:** Left-click and drag the **red top title bar**.
* **Close Settings Window:** Click **`X`** in the top-right corner.
* **Lockout While Busy:** Model, voice, and mode controls temporarily disable while Somalyvia is generating or switching responses (`🛑`) and re-enable once ready (`✅`).
---
### Character Model Selection (2D & 3D)
* **2D Live2D Models (Left & Top-Right Grid):**
  * **Groz-A:** `1` Normal / `2` Destroyed
  * **Groz-B:** `1` Normal / `2` Destroyed
  * **Groz-C:** `1` Normal / `2` Destroyed
  * **Groz-D:** `1` Normal / `2` Destroyed
  * **Senko:** `1`
* **3D VRM Models (Bottom-Left `3D VRM` Group + `Custom` Dropdown):**
  * **`1`:** Default `Somalyvia.vrm` avatar.
  * **`2`:** Custom `.vrm` avatar selected from the **`Custom`** dropdown (lists all other `.vrm` files in `./Data/MOD/VRM/`).
* Clicking **`APPLY`** switches to the selected 2D model (when in `2D` mode) or selected 3D VRM model (when in `3D` mode) and updates Somalyvia's appearance context.
### Render Mode (`MODE: 2D` / `MODE: 3D`)
* Click the **`MODE`** toggle button to switch between **2D Live2D** and **3D VRM** rendering.
* Switching modes preserves approximate screen placement, resets motion/mouth states to idle, and updates Somalyvia's system prompt. (If a 3D VRM fails to load, it automatically falls back to 2D.)
#### 2D Model Window Controls
* **Left-Click + Drag:** Move the character window anywhere on screen.
* **Middle-Click (on character):** Lock or unlock model positioning/zoom.
* **Right-Click + Drag *(unlocked)*:** Reposition the character inside its frame.
* **Mouse Wheel *(unlocked)*:** Scale the character size up or down.
* **`Esc` *(focused)*:** Reset character offset/scale and re-lock.
#### 3D VRM Window Controls
* **Left-Click + Drag:** Move the character window anywhere on screen.
* **Right-Click + Drag:** Rotate the 3D avatar (yaw).
* **Middle-Click + Drag:** Pan the 3D avatar inside its frame.
* **Mouse Wheel:** Zoom in or out (`0.4`–`4.0`).
* **`Esc` *(focused)*:** Reset camera zoom, rotation, and pan to default.
### UI Scale (`SCALE`)
* Choose **`0.75x`**, **`1.00x`** *(default)*, **`1.25x`**, **`1.50x`**, **`1.75x`**, or **`2.00x`** (orange square buttons).
* Immediately resizes both the **Settings** window and the **Chat** window (including fonts, buttons, and slider handles).
### Voice & Theme
* **`VOICE` Dropdown:** Choose from 16 Kokoro TTS voices:
  * **British (`en-gb`):** Alice, Emma *(Default)*, Isabella, Lily
  * **American (`en-us`):** Alloy, Aoede, Bella, Heart, Jessica, Kore, Nicole, Nova, River, Sarah, Sky, Adam *(male)*
* **`TEST VOICE`:** Plays the selected voice's audio sample (`SID*.ogg` / `.wav`) with live mouth animation without sending a chat message.
* **`APPLY`:** Commits any pending **Model** and/or **Voice** changes and notifies Somalyvia of her updated appearance/voice.
* **`BOX: LIGHT` / `THEME : DARK` / `THEME : LIGHT`:** Toggles the Chat input and response log background between translucent light gray and translucent dark black.
------------------------------------------------------------------------

## Troubleshooting & Logs

* If the application encounters an unexpected error, diagnostic details are automatically recorded in `crash.log` inside your installation folder (`C:\Program Files\Somalyvia\crash.log`).

---

## Credits & Licenses

### Engine, SDK & UI Notices
* **Live2D Cubism SDK / Core:** Powered by Live2D Cubism (`live2d-py` wrapper). Live2D Cubism Core is proprietary software copyright © Live2D Inc. Used in accordance with the Live2D Proprietary Software License Agreement.
* **PyQt6 & Qt 6:** Copyright © Riverbank Computing Limited / The Qt Company Ltd. Licensed under the GNU General Public License v3.0 (GPLv3).
* **eSpeak NG (`espeakng-loader`):** Licensed under the GNU General Public License v3.0 (GPLv3).
* **Gemma 4 (`gemma-4-E2B-it`):** Built with Gemma. Copyright © Google LLC. Provided under and subject to the Gemma Terms of Use.

### Character & Avatar Models
* **OTs-14 ("Groza") Live2D Models (`Groz-A`–`D`):** Original character copyright © MICA Team / Sunborn Network (*Girls' Frontline* / *Dolls' Frontline*); community Live2D assets.
* **Senko Live2D Model (`Senko`):** Original character copyright © Rimukoro / Doga Kobo (*The Helpful Fox Senko-san*); community Live2D asset.
* **3D VRM & VRMA Assets:** VRM / VRMA format specification © VRM Consortium.

### Open-Source Libraries & Speech Models
* **AI & Inference:** `llama-cpp-python` (MIT), `sherpa-onnx` (Apache-2.0), `kokoro-multi-lang-v1_0` (Apache-2.0), `vosk` (Apache-2.0)
* **Audio, Vision & System:** `numpy`, `Pillow`, `opencv-python`, `PyAV`, `sounddevice`, `soundfile`, `misaki`, `phonemizer`, `pvrecorder`, `pycaw`, `pynput`, `glfw`, `PyOpenGL`, `pywin32`, `markitdown` (MIT / BSD / Apache-2.0 / LGPL per respective authors)
