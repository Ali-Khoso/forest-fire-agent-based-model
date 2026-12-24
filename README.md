# Forest Fire Spreading: Agent-Based Model (CS486 PBL)

**National University of Technology, Department of Computer Science**
CS486 Agent-Based Modelling, PBL project. Instructor: Noushin Saba.

| Member | Registration No. |
|---|---|
| Ali Ahmed Khoso | F23605066 |
| Mian Shakar Afzal | F23605073 |
| Muhammad Salman | F23605083 |
| Abdul Mateen Amir | F23605111 |

![FireLab](figures/ui_wind.png)

Trees and firefighters on an 80x80 grid, built with Python and Mesa 3.

## Download the project

**Clone it with Git:**

```bash
git clone https://github.com/Ali-Khoso/forest-fire-agent-based-model.git
cd forest-fire-agent-based-model
```

**Or download it without Git:** click the green **Code** button at the top of this page, choose **Download ZIP**, extract it and open the `forest-fire-agent-based-model-main` folder.

## Run it
Easiest: open this folder in VS Code, choose **Terminal > Run Build Task**.
Or run `python3 start.py`. On the first run it installs the packages (needs internet),
then opens FireLab, our web interface, in your browser.
FireLab has three tabs: Simulation (run control, scenarios, mouse tools, agent inspector),
Experiments (repeated runs, error bars, CSV export) and Model description. Stop it with Ctrl+C.

Needs Python 3.12 or newer. If start.py finds only an older Python, it downloads a private
copy of 3.12 into this folder using uv.

    pip install -r requirements.txt
    python app.py           # interactive window: set sliders, press "New forest", then "Start / Pause"
    python experiments.py   # repeats all 1,350 runs; rewrites results/ and figures/
    python make_gif.py      # rebuilds the animation
    python extras.py        # checks embers, mixed species and firefighter strategy
    python -m pytest        # 11 tests

## Folders
| Path | Content |
|---|---|
| forestfire/ | Model and agents (source code) |
| webui/ | Our web interface (server and page) |
| start.py | One-click setup and start |
| app.py | Older Matplotlib window |
| experiments.py | Parameter experiments and graphs |
| results/ | Raw and summarised results (CSV) |
| figures/ | Graphs, screenshots, demo.gif |
| docs/ | Report (DOCX, PDF), slides (PPTX), viva notes |

## Demo video
[`video/FireLab_Demo.mp4`](video/FireLab_Demo.mp4) shows every feature with captions and a voice-over (1 min 50 s).
It was recorded from the running app with `video/record_demo.py`; `video/add_voice.py` adds the narration
using the Kokoro text-to-speech model (kokoro-onnx, not included here).

## Tools and acknowledgement
Python, Mesa 3, NumPy, pandas, Matplotlib, Pillow, Playwright, OpenCV, ffmpeg and Kokoro.
An AI assistant (Claude) helped draft the code, report, slides and video. References are in the report.
