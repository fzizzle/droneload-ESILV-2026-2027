# Droneload: Real-Time ArUco Marker Detection

**English** | [Français](README.fr.md)

Droneload is the software for our entry in the Droneload 2027 contest, a student competition run by Planète Sciences. Teams build a multirotor that flies missions on its own indoors: it reads ArUco markers, drops light objects on targets and works with a ground robot.

So far, this repository contains the ArUco detection and a first simulator flight. The detection reads a camera or recorded footage, labels each marker, and logs the marker's centre in pixels. It does not use marker distance yet. The `flight` module flies a short demo in the ArduPilot simulator, and refuses to connect to a real drone. It was written for the RubikPi 3 (Qualcomm QCS6490), but runs on any machine with OpenCV.

## Project Structure

```
droneload/
├── flight/                     # MAVLink commands, simulator only
│   └── vehicle.py              # Take-off, move, land and pilot takeover
├── navigation/  payload/  comms/  mission/   # Planned
└── vision/                     # Marker detection
    ├── detect.py               # Detection loop and command-line options
    ├── recording.py            # Bounded live recording and video writer setup
    ├── pose.py                 # Marker position in metres
    ├── camera_opencv.py        # Any source cv2.VideoCapture can open
    ├── camera_rubikpi_csi.py   # RubikPi CSI camera (GStreamer pipeline)
    ├── camera_picamera2.py     # Raspberry Pi camera
    └── tracking/               # Confirms markers across frames
testing/
├── make_test_video.py          # Generates a test video of moving markers
├── benchmark.py                # Scores detection against ground truth
├── vibration_test.py           # Simulates blur, wobble and camera shake, and measures detection
└── sitl_sensors.parm           # Simulated optical flow and rangefinder
tests/                          # Unit and end-to-end tests
analysis/                       # Studies for the project report (notebooks and charts)
scripts/
├── check.sh                    # Runs all checks with short output
├── sim.sh                      # Downloads and runs the ArduPilot simulator
├── setup.sh                    # Installs GStreamer and qtiqmmfsrc on the RubikPi
├── test_camera.sh              # Tests the CSI pipeline without OpenCV
└── build_opencv.sh             # Builds OpenCV with GStreamer and aruco
docs/                           # Architecture, contest rules, mission map, plans and the F450 build guide
logs/                           # Branch logs and decisions
```

`navigation`, `payload`, `comms` and `mission` are planned and hold only a short README. See [`docs/architecture.md`](docs/architecture.md).

## Installation

Follow the section for your computer. You only do this once. To run the project on a RubikPi, see [RubikPi 3 Installation](#rubikpi-3-installation).

### Mac

**1. Install the tools.** Skip any you already have.

- Python 3: download it from [python.org/downloads](https://www.python.org/downloads/) and run the installer.
- Visual Studio Code: download it from [code.visualstudio.com](https://code.visualstudio.com/) and drag it into Applications.

**2. Open Terminal.** Press Cmd+Space, type `Terminal`, and press Return.

**3. Install Git and download the project.** Run these commands one at a time. If the first says the tools are already installed, carry on. Otherwise, click **Install** in the window that appears and wait for it to finish.

```bash
xcode-select --install
cd ~/Documents
git clone https://github.com/fzizzle/droneload-ESILV-2026-2027.git
```

**4. Go to the project folder.**

```bash
cd droneload-ESILV-2026-2027
```

**5. Open the project in VS Code.** Open VS Code, press Cmd+Shift+P, type `Shell Command: Install 'code' command in PATH`, and press Return. Then go back to Terminal and run:

```bash
code .
```

**6. Set up Python.** In VS Code, choose **Terminal > New Terminal**, then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

The line in the terminal now starts with `(.venv)`. Run the `source` line again each time you open a new terminal.

**7. Test it.** This needs no camera:

```bash
python -m testing.make_test_video
python -m droneload.vision --source test_markers.mp4
```

The last line should say `Detections saved to detections.csv`. The results are in `detections.csv` and `aruco_debug.jpg`.

### Windows

**1. Install the tools.** Skip any you already have.

- Git: download it from [git-scm.com](https://git-scm.com/downloads) and accept the default options.
- Python 3: download it from [python.org/downloads](https://www.python.org/downloads/). On the first screen of the installer, tick **Add python.exe to PATH**.
- Visual Studio Code: download it from [code.visualstudio.com](https://code.visualstudio.com/) and accept the default options.

**2. Open PowerShell.** Press the Windows key, type `PowerShell`, and press Enter. If it was already open, close it and open it again so it finds the new tools.

**3. Download the project.** Run these commands one at a time:

```powershell
cd $HOME\Documents
git clone https://github.com/fzizzle/droneload-ESILV-2026-2027.git
```

**4. Go to the project folder.**

```powershell
cd droneload-ESILV-2026-2027
```

**5. Open the project in VS Code.**

```powershell
code .
```

**6. Set up Python.** In VS Code, choose **Terminal > New Terminal**, then run:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

If the second line says that running scripts is disabled, run this once, then run that line again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

The line in the terminal now starts with `(.venv)`. Run the `Activate.ps1` line again each time you open a new terminal.

**7. Test it.** This needs no camera:

```powershell
python -m testing.make_test_video
python -m droneload.vision --source test_markers.mp4
```

The last line should say `Detections saved to detections.csv`. The results are in `detections.csv` and `aruco_debug.jpg`.

## Status

| Part | State |
|------|-------|
| Detection, labels and logging | Tested on a PC with generated and real footage |
| RubikPi CSI camera | Not tested on a board; the pipeline may need changing |
| Hardware | Assuming the organisers' loan kit, with a Qualcomm companion computer (model unconfirmed); cameras to be bought |
| Project markers (`DICT_4X4_50`) | Not tested on real footage |
| Flight demo | Tested in the ArduPilot 4.7.2 simulator only, on simulated optical flow without GPS, not on a drone |

On the Shadow-ArUco test footage, the detector found 58% of annotated markers, and 4% of its detections did not match the annotations. With tracking, it found 55% and 1% did not match. That footage uses a different dictionary, so these figures may not apply to project markers. Open work is tracked in the [issues](https://github.com/fzizzle/droneload-ESILV-2026-2027/issues).

## Usage

```bash
python -m droneload.vision [--source SOURCE] [--dict DICTIONARY] [--no-track] [--show] [--record FILE]
```

`--source` defaults to `0`, the first webcam. It accepts:

| Value | Source |
|-------|--------|
| `0`, `1`, ... | Webcam or other camera device |
| `video.mp4` | Video file |
| `"frames/%03d.jpg"` | Image sequence |
| GStreamer pipeline | Needs OpenCV built with GStreamer |
| `rubikpi-csi` | RubikPi CSI camera |
| `picamera` | Raspberry Pi camera, needs `picamera2` |

If a live camera stops sending frames, the program reopens it every 2 s until frames return.

`--dict` takes a `cv2.aruco` dictionary name and defaults to `DICT_4X4_50`.

A marker is reported only once it is seen in 3 of the last 5 frames, at the position detected in that frame. `--no-track` reports every detection instead, which a single image needs.

`--show` plays the annotated video in a window. Video files play at their original frame rate. Press `q` to stop. Confirmed markers have green outlines and an ID. Unconfirmed markers have grey outlines. The top-left corner shows detection time, frames per second and both marker counts.

`--record out.mp4` saves the annotated video. File inputs keep every frame and the original frame rate. For live cameras, the recorder targets 30 fps by repeating or skipping frames. If the camera stalls or the encoder falls behind, the recorder drops excess frames so detection can continue. The recording can then be shorter than the elapsed time.

The live recorder queues up to 15 frames and writes at most 10 copies of any one frame. It reports dropped frames on exit and waits up to 5 seconds for the encoder to finish. If the encoder times out, the file may be unreadable.

Run this command to watch tracking on the Shadow-ArUco footage.

```bash
python -m droneload.vision --source "test_footage/shadow-aruco/video_5/%05d.png" --dict DICT_ARUCO_MIP_36h12 --show
```

Video and image sources stop at the last frame. Press Ctrl+C to stop a live source.

### Camera Calibration

Distances in metres need a calibration file for each camera. Print a checkerboard with 10 × 7 squares, measure one square, then run:

```bash
python -m droneload.vision.calibrate --source 0 --square 0.025
```

Move and tilt the board across the whole image until 20 frames are captured. The tool writes `camera.yaml` and prints the RMS error; under 1 px is good. It warns if the error is higher or the board was not tilted enough. Options: `--board 9x6` (inner corners), `--frames 20` and `--output camera.yaml`. Details are in `droneload/vision/README.md`.

### Simulator Flight

The simulator needs Linux x86_64. On Windows, use WSL. Start it in one terminal:

```bash
./scripts/sim.sh
```

Then fly the demo in another: take off to 1 m, move 1 m forward and land.

```bash
python -m droneload.flight
```

If the flight mode changes during the demo, as when a pilot takes over, the program stops sending commands. If the program stops, the simulator lands on its own after 3 s. The simulator has no GPS: it holds position with simulated optical flow and a rangefinder, like the loan kit, and does not simulate beacons yet. It only connects to a simulator on this computer. `DRONELOAD_SITL=1 python -m pytest tests/test_flight_sitl.py` runs the same flight as a test, which CI also runs.

## How It Works

1. Reads a frame from the source.
2. Converts it to greyscale and applies CLAHE contrast enhancement, which improves detection in poor light.
3. Detects markers and discards any with a side under 10 pixels (`MIN_SIDE_PX` in `detect.py`).
4. Maps each ID to a label.
5. Logs each marker ID at most once per second (`WRITE_COOLDOWN_MS`), which keeps the CSV small. For a live camera, this limit and `timestamp_ms` use real time. For a video file, they use the time the run started plus the frame's position in the video, so the same file gives equally spaced rows on any computer.

Markers need a white border to be detected.

### Marker Labels

Labels are defined in `ARUCO_LABELS` in `detect.py`. Other IDs appear as `unknown_N`. They follow the 2027 V1 rules.

| ID | Label |
|----|-------|
| 0 | `zone_de_decollage` |
| 1 | `robot` |
| 2-3 | `align` |
| 4-7 | `fenetre_recto_*` (droite/gauche, haut/bas) |
| 8-9 | `fenetre_verso_*` (haut/bas) |

### Output

**Terminal, every 2 seconds:**
```
[14:32:01] detect=3.2ms
  ID= 0  label=zone_de_decollage                         center=(640.0,360.0)
  ID= 4  label=fenetre_recto_droite_bas                  center=(213.5,180.2)
```

**`detections.csv`:**
```
timestamp_ms,id,label,cx,cy
1710000000000,0,zone_de_decollage,640.0,360.0
```

**`aruco_debug.jpg`:** the latest frame with accepted markers drawn, updated every 2 seconds.

## Test Footage

`testing/make_test_video.py` output is easy to detect, so use real footage to judge detection quality. Footage belongs in `test_footage/` at the repository root, which git ignores.

Neither set below is drone footage or uses `DICT_4X4_50`, so both need `--dict`.

**Download.** On Windows, run this in **Git Bash**:
```bash
mkdir -p test_footage/fdcl-gwu test_footage/shadow-aruco
curl -L -o test_footage/fdcl-gwu/test_video.mp4 \
    https://raw.githubusercontent.com/fdcl-gwu/aruco-markers/master/test_data/test_video.mp4
curl -L https://zenodo.org/api/records/10791293/files/video_5.tar.gz/content \
    | tar -xz -C test_footage/shadow-aruco
```

**Run:**
```bash
python -m droneload.vision --source test_footage/fdcl-gwu/test_video.mp4 --dict DICT_ARUCO_ORIGINAL
python -m droneload.vision --source "test_footage/shadow-aruco/video_5/%05d.png" --dict DICT_ARUCO_MIP_36h12
```

| Set | Content | Source | License |
|-----|---------|--------|---------|
| `fdcl-gwu` | 821 frames at 1080p | [fdcl-gwu/aruco-markers](https://github.com/fdcl-gwu/aruco-markers) | BSD-3-Clause |
| `shadow-aruco` | 1,334 photos at 800×600 in a dark room with moving shadows, with ground truth in `corrected_annotations/` | [Shadow-ArUco Dataset](https://doi.org/10.5281/zenodo.10791293), `video_5` | CC BY 4.0 |

**Shaken footage.** To test methods meant to cope with a poorly stabilised camera, generate shaken copies of both sets at three levels. The shake uses a fixed seed, so it is the same on every run:
```bash
mkdir -p test_footage/shaken
for level in mild moderate severe; do
    python -m testing.vibration_test --source test_footage/fdcl-gwu/test_video.mp4 \
        --write test_footage/shaken/fdcl-gwu-$level.mp4 --level $level
    python -m testing.vibration_test --source "test_footage/shadow-aruco/video_5/%05d.png" \
        --write test_footage/shaken/shadow-aruco-$level.mp4 --level $level
done
```

The vibration test and smoothing study read the footage one frame at a time. Keep the source available for each pass. Memory use still grows with the number of detection results.

Watch one with `python -m droneload.vision --source test_footage/shaken/fdcl-gwu-moderate.mp4 --dict DICT_ARUCO_ORIGINAL --show`. To score a method, run `python -m testing.vibration_test --source test_footage/fdcl-gwu/test_video.mp4 --dict DICT_ARUCO_ORIGINAL`, which applies the same shake and compares it with the clean footage. The baseline is in `droneload/vision/README.md`.

**Studies.** `analysis/smoothing/smoothing_study.ipynb` measures how the tracker's smoothing weight changes position error and jitter on this shaken footage. See [`analysis/README.md`](analysis/README.md).

## Contributing

Contributors and coding agents follow [`AGENTS.md`](AGENTS.md). Work happens on branches, and each branch has a log in `logs/`.

**Agents:** read and use the project's Markdown files, opening only what the task needs:

- [`AGENTS.md`](AGENTS.md): rules for all work in this repository
- [Issues](https://github.com/fzizzle/droneload-ESILV-2026-2027/issues): known problems and open work
- [`docs/architecture.md`](docs/architecture.md): modules and how they depend on each other
- [`logs/DECISIONS.md`](logs/DECISIONS.md): lasting decisions
- [`docs/contest-rules.md`](docs/contest-rules.md): provisional Droneload 2027 rules, for contest questions
- [`docs/research/vibration-and-blur.md`](docs/research/vibration-and-blur.md): research on detecting markers under vibration and motion blur, with a ranked list of things to try
- [`docs/mission-map.md`](docs/mission-map.md): the mission's goals, the functions each needs and their status
- [`docs/plans/2026-11-18-roadmap.md`](docs/plans/2026-11-18-roadmap.md): the order of work up to the final, with one plan per feature
- [`docs/hardware/f450-build-guide.pdf`](docs/hardware/f450-build-guide.pdf): how to assemble, set up and fly the F450 loan kit, from the Hawk's Work quick start book ([French](docs/hardware/f450-build-guide.fr.pdf))
- [`logs/`](logs/): one log per branch, where you record your work
- `README.md`: what the project does and how to run it

Before asking for review, run:

```bash
./scripts/check.sh
```

On Windows, run it in **Git Bash** instead of PowerShell, from the project folder:

```bash
source .venv/Scripts/activate
bash scripts/check.sh
```

## RubikPi 3 Installation

**This procedure has not been confirmed on a board.**

On the RubikPi 3, the CSI camera is only reachable through `qtiqmmfsrc`, a Qualcomm GStreamer plugin, so OpenCV needs GStreamer support to read frames. The packaged versions each lack something:

- `apt install python3-opencv` has GStreamer, but incomplete aruco support.
- `pip install opencv-contrib-python` has aruco, but no GStreamer.

OpenCV therefore has to be compiled from source.

### 1. Clone the repository

```bash
git clone https://github.com/fzizzle/droneload-ESILV-2026-2027.git
cd droneload-ESILV-2026-2027
```

### 2. Install GStreamer and qtiqmmfsrc

```bash
./scripts/setup.sh
```

### 3. Test the camera

```bash
./scripts/test_camera.sh
```

Run this before compiling, which takes 1-2 hours. Press Ctrl+C after a few seconds. The script should print `Pipeline OK`.

If it fails, try `video/x-raw(memory:GBM)` with `qtivtransform` in place of plain `video/x-raw` with `videoconvert`. Make the same change in `droneload/vision/camera_rubikpi_csi.py`, because both files must use the same pipeline.

### 4. Compile OpenCV

```bash
./scripts/build_opencv.sh
```

This builds OpenCV 4.10.0 with GStreamer and the contrib modules. Check that it ends with:

```
OpenCV version: 4.10.0
aruco OK: True
GStreamer: YES
```

### 5. Run

```bash
python3 -m droneload.vision --source rubikpi-csi
```
