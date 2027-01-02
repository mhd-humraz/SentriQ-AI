# SentriQ AI

A local campus video review and drill management prototype. Staff can inspect camera footage, review crowd and hazard signals and approve multilingual test alerts. Guests can check active drills for their location.

**For controlled demonstrations only.** Counts and hazard candidates require human review. The core console works without Firebase or a phone.

## Windows laptop demo from clone to crowd analysis

**No phone or Firebase account is required.** Use Windows PowerShell, Chrome or Edge, and a crowd video you have permission to use. You need internet access for the initial setup. Run each command in order and resolve any errors before continuing.

### 1. Check prerequisites

Open Windows PowerShell. You do not need WSL.

```powershell
git --version
py -3.12 --version
node --version
npm.cmd --version
ffmpeg -version
ffmpeg -hide_banner -encoders 2>&1 | Select-String libvpx
```

You need Git, Python 3.12, Node.js 22.12 or later with npm, and FFmpeg with libvpx. Use WinGet to install only the missing tools.

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Gyan.FFmpeg -e
```

Close and reopen PowerShell, then repeat the version checks.

### 2. Clone the repository

```powershell
Set-Location $HOME
git clone https://github.com/mhd-humraz/SentriQ-AI.git
Set-Location .\SentriQ-AI
Get-ChildItem
```

You should see `app.py`, `requirements.txt` and `portal`. If you already cloned the repository, open that folder instead. Run the remaining setup commands from the project root.

### 3. Install Python packages and build the dashboard

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --prefix portal
npm.cmd run build --prefix portal
Test-Path .\portal\dist\index.html
```

The final command should return `True`. These commands call Python directly from the virtual environment, so you can skip activation and leave your PowerShell execution policy unchanged.

### 4. Set up SQLite and create your login

For a fresh installation, run both commands below. If you have an existing database, stop the server and back up `command.sqlite` before migrating. Skip the second command if you already have an administrator account.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe app.py supervisor --role admin --org Default
```

The new username is **supervisor**. Enter a unique password of at least 12 characters when prompted. PowerShell hides the characters as you type.

### 5. Start the local server

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Leave this terminal open. Once startup finishes, [open SentriQ](http://127.0.0.1:8000/) or run the following command in a **second PowerShell window**.

```powershell
Start-Process "http://127.0.0.1:8000/"
```

### 6. Show a recorded crowd video

1. Enter `supervisor` as the **Username** and use the password you created in step 4. Select **Open console**.
2. Select **Open video** and choose a local clip. For the first demo, use a 30–60 second H.264 MP4 recorded by a stationary camera with people clearly visible. Press Play if playback does not start automatically.
3. Under **Crowd analysis**, open **Region & calibration**. Start with the full frame. Leave the ground area blank unless you measured it. Keep dense mode and fire, smoke and fall review off for the first run.
4. While the video plays, select **Analyze source**. This starts sending sampled frames to the local API. Playback alone does not start analysis.
5. Watch the **Estimate** and the analysis image. At two points in the clip, count the visible people yourself and compare your counts with the estimates. Tell your audience that the footage is recorded and the counts are approximate.
6. Select **Stop analysis**, then **Disconnect**. To stop the server, press Ctrl+C in the first terminal.

If the pose model is unavailable, SentriQ uses OpenCV HOG. It can miss distant people or people hidden behind others. A zero count does not guarantee an empty scene. See the [operator guide](docs/SETUP.md) for optional model licenses, installation and calibration.

### 7. Restart on demo day

After the initial setup, open a new PowerShell window and run these two commands. Then open the [dashboard](http://127.0.0.1:8000/) and repeat step 6.

```powershell
Set-Location "$HOME\SentriQ-AI"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

### Quick fixes

| Problem | What to do |
|---|---|
| Port 8000 already in use | Stop the previous server or use `--port 8001` and open [port 8001](http://127.0.0.1:8001/). |
| [API docs](http://127.0.0.1:8000/docs) open but the dashboard returns 404 | Repeat the npm commands in step 3 and restart the server. |
| Video plays but no estimate appears | Check that you signed in as an administrator. Rewind the clip, press Play and select **Analyze source**. |
| Unsupported video codec | Convert the clip using the commands below and open the new MP4. |

**Optional conversion** — Replace the input path on the first line with your video's actual path. The command creates a new file in your Videos folder and leaves the original unchanged.

```powershell
$inputVideo = "$HOME\Videos\crowd.mp4"
ffmpeg -n -i "$inputVideo" -t 60 -an -c:v libx264 -pix_fmt yuv420p -movflags +faststart "$HOME\Videos\sentriq-demo.mp4"
```

## Explore the project

- [Documentation and first demonstration](docs/README.md)
- [Architecture, code walkthrough and API routes](docs/CODE.md)
- [Setup, cameras and analysis](docs/SETUP.md)
- [Development progress and remaining checks](docs/PROGRESS.md)
