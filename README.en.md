# Keshin2D Unlimited

> ⚠️ **WORK IN PROGRESS — UNFINISHED**
>
> This repo is still a work in progress, especially the `qfull` full-body model (v1). Known defects: yaw ±30 slices the face into horizontal bands with white gaps; white layer lines at the front (hair, forehead, jaw, neck, chest); blink and smile don't animate yet; mouth open doesn't work (it renders misplaced under the chin); the default view is bust framing, not full-body. The bust `q` model is in better shape but is also still being refined. Expect rough edges until the face rig is fixed.

<p align="center"><a href="README.md">日本語</a> | <strong>English</strong></p>

<p align="center"><strong>A 2D avatar that runs in your browser, with tools to build your own model from one character picture.</strong></p>

<p align="center">
  <a href="https://github.com/sa2kiryo/Keshin2D-Unlimited/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/sa2kiryo/Keshin2D-Unlimited/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue">
  <img alt="Runs in the browser: WebGL2" src="https://img.shields.io/badge/Browser-WebGL2-0078D6">
  <img alt="Runs offline" src="https://img.shields.io/badge/Runs-offline-brightgreen">
  <a href="https://x.com/kakowara24"><img alt="X: @kakowara24" src="https://img.shields.io/badge/X-%40kakowara24-000000?logo=x&logoColor=white"></a>
</p>

<p align="center">
  <img src="docs/images/keyvisual.jpg" width="800" alt="Keshin2D Unlimited ver1 with the bundled akuma and usagi">
</p>

Keshin2D Unlimited ("keshin", 化身, is the Japanese word for avatar) deforms a character's layered artwork with WebGL2 meshes every frame: head turn, gaze, blinks, expressions, mouth shapes, and hair and accessory physics. No dedicated modeling software is needed. All you need to run it is Python and a browser.

Keshin2D Unlimited is based on [Keshin2D](https://github.com/rotejin/Keshin2D) by rotejin (MIT License), with full-body models, soft bouncy motion and face finishing made the standard. The bundled models, usagi and akuma, are full-body models, each built from one of the author's own pictures with the tools and the workflow in this repository.

The control panel and the character-building documents are in Japanese. This page explains what the controls do.

## What you need

- **Python 3.8 or later** (standard library only, nothing to install; tested with 3.10 and 3.12)
- **A browser with WebGL2** (tested with Google Chrome and Microsoft Edge; Firefox and Safari are not tested)
- **Operating system**: made and tested by hand on Windows. **On macOS and Linux it is checked on GitHub Actions machines (headless Chrome, no GPU): starting with `start.sh`, rendering and the control checks pass there.** It has not yet been tried by a person on a real Mac or Linux desktop

To build your own character you also need the following (details in [partsgen/README.md](partsgen/README.md), Japanese):

- Python 3.10 or later (`numpy`, `opencv-python`, `pillow`) and Node.js 22 or later
- **A Codex CLI that can generate images** (OpenAI; needs an OpenAI plan. Tested with the one that comes with the Codex app for Windows)
- Real-ESRGAN for upscaling (needs a Vulkan-capable GPU; not bundled, but one setup command fetches it from its publisher. See [partsgen/UPSCALER.md](partsgen/UPSCALER.md))
- An AI coding agent such as Claude Code, which carries out the work

## Try a bundled model first

Get the files with **Code → Download ZIP** on this page and extract them, or `git clone` the repository. Then start it from that folder:

| OS | How to start |
|---|---|
| Windows | Double-click `start.bat` |
| macOS, Linux | Run `./start.sh` in a terminal (or `sh start.sh` if it is not executable; a ZIP download can drop the permission) |
| Any | `python tools/serve.py` (`python3` on some systems) |

A browser opens and shows usagi. Google Chrome is used if it is installed, otherwise your default browser.
The window that opened (the black console) is a small local server. To stop it, press Ctrl+C in that window or close it.

- **Switching models**: pick one of the bundled models (usagi, akuma) or any model you made with the selector at the top of the panel. To open a specific model first, run `start.bat --model <name>` (`./start.sh --model <name>`).
- Port 8770 is used. If it is taken, the next free port is used (up to 20 ports higher). You can also pass `--port N`.
- Opening `index.html` by double-clicking it does not work, because browsers block loading from local files. Always start it as described above.

![The everyday screen](docs/images/viewer.jpg)

## What it does

- **Three ways to drive it**: the mouse (the character looks at the pointer), a webcam (follows your face) and a scripted idle act
- **Expressions** (22 in the engine; each character picks the ones it uses, usagi has 12) and microphone lip sync (the mouth shape follows the vowel you say)
- **Full-body, soft bouncy motion**: the body bounces up and down, hips and legs follow, the body twists; hair, bunny ears, the skirt and petticoat, arms and ribbons (on akuma: the wings, the tail and the hoodie strings) swing, with adjustable strength
- A transparent output for an **OBS** browser source
- **A new character from one picture**, using image generation and the bundled tools ([Make your own character](#make-your-own-character))
- Webcam frames and microphone audio are processed inside the browser only. Nothing is uploaded
- The webcam picture itself is never shown on screen, so your face cannot end up in a stream by accident. The small check window at the bottom right draws only the tracked points and lines (face in blue, body in green, hands in red). Close it with ✕, and turn it back on with カメラの確認を右下に出す (show the camera check at the bottom right) in the panel
- Each kind of camera tracking (face, body, hands) can be switched on and off under トラッキング (tracking) in the panel. Each time you press カメラ (camera), only the face is switched on. Body and hand tracking are only drawn in the check window for now and do not move the avatar yet. Each one you turn on adds load (the "読み取り ○ ms" figure in the check window is the time spent tracking per frame)

## Bundled models

**usagi (うさぎ)** — a full-body model. The bunny ears, the skirt and white petticoat, the arms (shoulders and elbows) and the chest and sleeve ribbons swing, and the body bounces softly. The bunnies on the hair clips look around and blink now and then.

- Model: `models/usagi/`
- Settings (`char.json`), prompts for the image generator (`prompts/`) and the original picture (`src.png`): `partsgen/chars/usagi/` (the example to follow when building a new character)
- The usagi artwork is under its own terms, separate from the MIT License of the code ([License](#license)).

**akuma (あくま)** — a full-body model. The wings, the tail and the hoodie strings swing, and a small fang shows when the mouth opens. The eye height, the closed-eye position, the mouth size and the double-eyelid line are matched to the original picture automatically at export (`"auto_calib": true` in `char.json`).

<p align="center">
  <img src="docs/images/akuma.jpg" width="640" alt="Expressions and head turns of the bundled model akuma">
</p>

- Model: `models/akuma/`
- Settings, prompts and the original picture: `partsgen/chars/akuma/` (an example of a full-body character with drawn-in legs, and of `auto_calib`)
- The akuma artwork is also Kakko's work, under the same terms as the usagi artwork (separate from the MIT License of the code; [License](#license)).

## Q models (q and qfull)

This repository also ships two models of the character Q, a kawaii catgirl with black hair, cat ears and a tail, and golden eyes. They are not part of the upstream Keshin2D Unlimited release; they were built in this fork.

**q** — a bust (upper-body) model, 35 layers. It was built from Q's default avatar picture.

- Model: `models/q/`
- Settings (`char.json`) and the builder script: `partsgen/chars/q/`

**qfull** — a full-body model, 45 layers. It was built from a full-body picture of Q (black lace top, black skirt, thigh-high stockings, boots). The legs are split at the hip and knee with `legIK`, and the skirt, tail and arms swing with the physics presets.

- Model: `models/qfull/`
- Settings (`char.json`) and the builder script: `partsgen/chars/qfull/`

### How to run them

```sh
python3 tools/serve.py --model q
python3 tools/serve.py --model qfull
```

Then open `http://127.0.0.1:8770/index.html?model=q` (or `?model=qfull`) in a browser. The model selector at the top of the panel also switches between `usagi`, `akuma`, `q` and `qfull`.

### How they were built

Unlike the bundled models, `q` and `qfull` were not made with the Codex image generator and `pipeline.py`. Both were segmented from a single source picture with local tools (Python/OpenCV) by the builder scripts `partsgen/chars/q/build_q.py` and `partsgen/chars/qfull/build_qfull.py` (run them with the virtual-environment Python; they write `models/q/` and `models/qfull/`). The eyes use the same approach as the bust model's sleepy-eye fix: the lid lines are opened, the sclera is rebuilt inside the eye opening only, and the iris is sized to the measured real iris. Layer alpha is kept clean (no inpaint bleed, no alpha floor) so layer bounding boxes do not show as white rectangles.

## Controls

The panel on the left has three levels. For everyday use you only need the top one.

**The everyday screen**

| Control (label in the panel) | What it does |
|---|---|
| Model selector (top) | Switches models: the bundled usagi and akuma and any you made (with only one model, its name is shown instead) |
| 動かし方 (drive mode) | マウス = follow the mouse, カメラ = follow your face with a webcam, おまかせ = repeat a scripted act of about 14 seconds. Pressing マウス also resets the expression |
| マイクで口パク (mic lip sync) | Moves the mouth with your voice; the shape follows the vowel. The bar on the right shows the volume |
| 口パクデモ (lip sync demo) | Shows a talking mouth without sound |
| 表情 (expressions) | 22 including neutral. The 8 most used are on top and on the number keys 1–8; the rest are under ほかの表情 |
| 背景 (background) | Light, dark, white, green (chroma key) or transparent |
| Placement | Drag to move, scroll to resize, double-click to reset |
| 隠す (hide) | Hides the panel (the H key toggles it). Move the mouse to get the ☰ button at the top left back |

**好みに合わせる (tune to taste)**, opened by clicking it

| Item | What it does |
|---|---|
| 動きの好み (motion) | Hair and accessory sway, body motion (breathing and sway) and the eye bounce, as a percentage of the model's default. おちついた / ふつう / 元気 (calm / normal / lively) set all three at once. Changing a value makes the head shake once to show the result |
| 飾りごとに決める (per accessory) | Sets each accessory of the model (ribbons, chains, earrings and so on) separately. The list depends on the model |
| 向きの上限 (turn limits) | The nine direction buttons hold the head at the limit in that direction, so you can adjust the left/right, up, down and tilt limits while looking at it |
| マイクの口パク (mic lip sync) | Mouth size, noise gate and voice pitch. If the mouth shapes do not match your voice, use 声を覚えさせる (teach your voice), which walks you through the five vowels |
| 母音の口の大きさ (vowel shapes) | Pressing a vowel holds that mouth shape, so you can set its opening, width and height |

**キャラを作る人向け (for model authors)** holds the detailed values used to set a model's defaults. You do not need to open it for everyday use.

Tuning values and the placement are saved in the browser (per model; a different port number is a separate store). 好みを全部もとに戻す (reset all) restores the model's defaults.

### Using it with OBS

Press **OBS 用の URL をコピー** (copy URL for OBS) at the bottom of the panel to get a URL that carries the current placement, drive mode and tuning values. Paste it into the URL of an OBS Browser source, and keep the server running.
Tuning values live only in your browser, and OBS has its own storage, so they are passed in this URL. Copy and paste it again after you change the tuning.

The shortest URL you can write by hand is (`model=` is the model name):

```text
http://127.0.0.1:8770/index.html?model=usagi&ui=0&bg=transparent
```

`ui=0` hides the panel and `bg=transparent` makes the background transparent. Set the width and height to suit your scene.

**It has not been tested inside OBS yet**, including whether mouse following, the webcam and the microphone work inside an OBS browser source.
If it does not work, you can open it in a normal browser with `bg=green`, capture that window and key out the green.

### URL parameters

Add them after `index.html?`, joined with `&`.

| Parameter | Example | Meaning |
|---|---|---|
| `model` | `model=usagi` | The model to open (a folder name under `models/`; `usagi` if omitted) |
| `hair` | `hair=0` | Hide the hair (for checking the face; shown by default) |
| `ui` | `ui=0` | Hide the control panel |
| `bg` | `bg=transparent` | Background (`room`, `dark`, `white`, `green`, `transparent`) |
| `mode` | `mode=demo` | Drive mode (`mouse`, `camera`, `demo` = the scripted act) |
| `exp` | `exp=笑顔` | An expression, by its Japanese name; the model is held in it |
| `yaw`, `pitch`, `roll` | `yaw=20` | Head turn, nod and tilt in degrees; the model is held there |
| `cx`, `cy`, `zoom` | `zoom=2&cy=800` | View centre and size (the saved placement is then ignored) |

The sliders under キャラを作る人向け can also be set by name (for example `yawMax=25`; the names are in `PARAMS` and `TUNE` in `js/presets.js`). `set=`, which carries all tuning values, is produced by the OBS URL button.

## Make your own character

From one character picture, an image generator (Codex CLI) redraws the parts, and the bundled tools cut them out, place them and export a model.

1. **Set up**
   Follow "準備" (setup) in [partsgen/README.md](partsgen/README.md) to prepare the Python environment, Real-ESRGAN and Codex CLI. One command checks that everything is ready.
2. **Give the agent the picture and a name**
   Open an AI coding agent (such as Claude Code) in this folder. Paste the prompt in [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) and change **only two lines: the path of the picture and the name you want (letters and digits)**.
3. **Decide at the stops**
   The agent stops for you at three points: whether the base picture looks like your character, which hair design to use, and how it feels when it moves. It does the rest.

The finished model goes to `models/<name>/` and opens from the selector at the top of the panel or with `start.bat --model <name>`.

- **It is not yet confirmed that one prompt always gives the same quality.** Every character so far was built while the tools and the workflow were still being fixed. What went wrong and how it was fixed is written into the workflow, but no new character has been run from scratch with the fixed workflow alone (what has been checked is listed at the top of `partsgen/MASTER_PROMPT.md`).
- Generated pictures differ every time, so results vary. The agent can only check still frames, so judge the motion by moving the model yourself. Telling the agent what feels wrong in your own words is enough.
- The character tools in `partsgen/` were made and tested on Windows. They are not tested on macOS or Linux (for just running the viewer, see "What you need" above).
- The prompt, the workflow and the notes are in Japanese. An agent that reads Japanese can follow them as they are.
- Use a picture you are allowed to use.
- A new character's settings (`partsgen/chars/<name>/char.json`) use the Unlimited format (`"format": 2`). Anything left out gets the defaults for full-body, soft bouncy motion and face finishing (see "Unlimited の書き方" in `partsgen/WORKFLOW.md`). Settings in the original Keshin2D format (without `"format"`) are not read.

The settings and prompts of the bundled usagi (`partsgen/chars/usagi/`) and akuma (`partsgen/chars/akuma/`) are the examples for building a full-body character. akuma has legs drawn in that the original picture did not have, and uses `auto_calib`.

## Documentation

Everything below except this page is in Japanese.

| Purpose | Read |
| --- | --- |
| Building your own character (requirements, setup, flow) | [partsgen/README.md](partsgen/README.md) |
| The prompt to give the agent | [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) |
| The whole workflow, in four parts: setup, stages 0–8, how each part is made, settings and checks (Japanese) | [partsgen/WORKFLOW.md](partsgen/WORKFLOW.md) |
| Quality bar, how to check, failures and fixes | [partsgen/KNOWHOW.md](partsgen/KNOWHOW.md) |
| Rules for coding agents | [AGENTS.md](AGENTS.md) |
| Change history | [CHANGELOG.md](CHANGELOG.md) |
| Contributing | [CONTRIBUTING.md](.github/CONTRIBUTING.md) |
| Third-party notices | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

Folder layout:

| Path | Contents |
|---|---|
| `index.html`, `js/avatar.js` | The viewer and the engine (loading, assembly, main loop) |
| `js/presets.js`, `js/gl.js`, `js/rig.js`, `js/rig_leg.js` | Parameter tables, WebGL, head and body pose, leg bending |
| `js/eyes.js`, `js/mouth.js`, `js/sway.js`, `js/hair.js`, `js/physics.js`, `js/pin_eyes.js`, `js/parts.js` | Eyes and brows, mouth position, hair sway, hair clumps, physics, ornament eyes, per-layer deformers |
| `js/render.js`, `js/input.js`, `js/ui.js` | Rendering, input (mouse, camera, mic, demo), control panel |
| `js/keyshape.js` | Drives the eyes and the mouth by deforming drawn key shapes |
| `js/lipsync.js` | Microphone lip sync (volume and vowels) |
| `models/<name>/` | A model (`model.json` and `parts/*.png`). `usagi` and `akuma` are bundled |
| `models/index.json` | The list for the model selector (`tools/serve.py` adds your own models automatically) |
| `tools/serve.py` | The local server used by `start.bat` and `start.sh` |
| `tools/check_repo.py` | Checks that the repository is complete and consistent |
| `tools/release_check.py` | Runs the pre-release checks in order and sums them up in one table (`--quick` takes seconds; the full run needs the characters' work folders) |
| `vendor/mediapipe/` | Webcam face, body and hand tracking (MediaPipe Tasks Vision 0.10.14 and the Face, Pose (lite) and Hand Landmarker models, with checksums in `SHASUMS256.txt`) |
| `partsgen/` | Tools and documents for building a new character; `partsgen/chars/` holds the template (`_template`) and the settings, prompts and original pictures of usagi and akuma |
| `docs/images/` | Pictures used on this page |

It also runs from static hosting such as GitHub Pages, without the server. In that case the selector shows the models listed in `models/index.json`.

## Updating

**If you used git**: stop the server (the black console), run `git pull`, then open `start.bat`.

**If you used the ZIP**: extract the new ZIP into another folder and copy the models you made (`models/<name>/`) and their settings (`partsgen/chars/<name>/`) from the old folder to the same places.

Tuning values are stored in the browser and keep working. Nothing is installed, so to remove it, delete the folder (tuning values go away when you clear the site data in the browser).

## Questions and bug reports

Open an [issue](https://github.com/sa2kiryo/Keshin2D-Unlimited/issues/new/choose) and pick a template. [SUPPORT.md](.github/SUPPORT.md) has fixes for common problems and lists what to include. Do not report vulnerabilities in public issues; follow [SECURITY.md](.github/SECURITY.md).

For anything else, contact the author at <https://unlimited.prompton.io/> or on X: [@kakowara24](https://x.com/kakowara24).

The original Keshin2D is by rotejin ([rotejin/Keshin2D](https://github.com/rotejin/Keshin2D)). Please send questions about Keshin2D Unlimited here, not to rotejin.

## About the name

化身 (keshin) is the Japanese word that the English "avatar" originally translates. The name comes from the original Keshin2D. Keshin2D Unlimited is not a product of Live2D Inc., and it cannot load Live2D models (a model here is a `model.json` in this repository's own format plus PNG parts). It is not an official tool of OpenAI, Anthropic or Google either.

## License

- The code (`js/`, `tools/`, `partsgen/` and the rest) is under the [MIT License](LICENSE) (the copyright notice of the original Keshin2D, rotejin, is kept, and Kakko's is added). Two parts are under the Apache License 2.0: the MediaPipe files bundled in `vendor/mediapipe/`, and the code rewritten from PuruPuru PNGTuber's formulas and constants (the iris bounce in `js/sway.js` and the blink timing in `js/input.js`).
- **The usagi and akuma artwork** (the images in `models/usagi/` and `models/akuma/`, `partsgen/chars/usagi/src.png` and `partsgen/chars/akuma/src.png`, and the pictures in `docs/images/`) is Kakko's work and is under its own terms, separate from the MIT License (the same terms for both; see [Terms for the usagi and akuma artwork](#terms-for-the-usagi-and-akuma-artwork) below).
- Third-party notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

### Terms for the usagi and akuma artwork

The bundled usagi and akuma (the artwork and the models built from it) may be used under these terms.

**You may**

- run the two characters in Keshin2D Unlimited
- use the two characters in your own personal streams (monetized streams, with ads, tips or members-only content, are fine too)
- touch them up inside Keshin2D Unlimited, such as adding expressions or improving the models (for your personal use only)

**You may not**

- extract the artwork and redistribute it on its own
- modify the characters (except the personal touch-ups above)
- use them commercially (monetizing your personal streams, as above, is not counted)

**When you publish videos or screenshots**

If you upload videos or screenshots showing the two characters to YouTube, X or elsewhere, you must credit "Keshin2D-Unlimited". A link to the GitHub repository (https://github.com/sa2kiryo/Keshin2D-Unlimited ) would be appreciated.

A character you build from your own picture is yours (subject to the rights in your source picture and the terms of the image generator you used).

## Q model (included in this repo)

This repo includes a third model, **q** — a bust-style avatar of Q, a kawaii catgirl
(black hair, cat ears, golden eyes), built from a single portrait with
`partsgen/chars/q/build_q.py` (Python/OpenCV segmentation; see that folder).

Run it:

```
python3 tools/serve.py --model q
```

then open http://127.0.0.1:8770/index.html?model=q — it follows the mouse,
blinks, changes expressions, and lip-syncs with the microphone. Use
`?model=q&ui=0&bg=transparent` for a clean OBS browser source.

Credit: based on Keshin2D-Unlimited by sa2kiryo (MIT), itself based on
rotejin/Keshin2D. The `q` character art is the owner's own avatar.
