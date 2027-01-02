# SentriQ AI

A local campus video review and drill management prototype. Staff can inspect camera footage, review crowd and hazard signals and approve multilingual test alerts. Guests can check active drills for their location.

**For controlled demonstrations only.** Counts and hazard candidates require human review. The core console works without Firebase or a phone.

## Windows laptop demo · Clone മുതൽ crowd video analysis വരെ

**ഫോണോ Firebase-ഓ ആവശ്യമില്ല.** Windows PowerShell, Chrome അല്ലെങ്കിൽ Edge, ഉപയോഗിക്കാൻ അനുമതിയുള്ള ഒരു crowd video എന്നിവ മതി. ആദ്യ setup-ന് ഇന്റർനെറ്റ് വേണം. താഴെയുള്ള commands ക്രമത്തിൽ ഓരോന്നായി റൺ ചെയ്യുക. Error വന്നാൽ അത് പരിഹരിച്ച ശേഷം മാത്രം അടുത്ത ഘട്ടത്തിലേക്ക് പോകുക.

### 1. Check prerequisites

Windows PowerShell തുറക്കുക. WSL ഉപയോഗിക്കേണ്ടതില്ല.

```powershell
git --version
py -3.12 --version
node --version
npm.cmd --version
ffmpeg -version
ffmpeg -hide_banner -encoders 2>&1 | Select-String libvpx
```

Git, Python 3.12, Node.js 22.12+ with npm, FFmpeg with libvpx എന്നിവ വേണം. ഇല്ലാത്തവ മാത്രം WinGet വഴി ഇൻസ്റ്റാൾ ചെയ്യുക.

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Gyan.FFmpeg -e
```

PowerShell അടച്ച് വീണ്ടും തുറന്ന് version checks ആവർത്തിക്കുക.

### 2. Clone the repository

```powershell
Set-Location $HOME
git clone https://github.com/mhd-humraz/SentriQ-AI.git
Set-Location .\SentriQ-AI
Get-ChildItem
```

ഇവിടെ `app.py`, `requirements.txt`, `portal` എന്നിവ കാണണം. Clone നേരത്തേ ചെയ്തിട്ടുണ്ടെങ്കിൽ ആ ഫോൾഡറിൽ നിന്ന് തുടരുക. താഴെയുള്ള എല്ലാ commands-ഉം ഈ project root-ൽ നിന്നാണ്.

### 3. Install Python packages and build the dashboard

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --prefix portal
npm.cmd run build --prefix portal
Test-Path .\portal\dist\index.html
```

അവസാന command `True` കാണിക്കണം. Python നേരിട്ട് virtual environment-ൽ നിന്ന് വിളിക്കുന്നതിനാൽ Activate.ps1 റൺ ചെയ്യുകയോ PowerShell execution policy മാറ്റുകയോ വേണ്ട.

### 4. Set up SQLite and create your login

പുതിയ installation-ന് താഴെയുള്ള രണ്ട് commands റൺ ചെയ്യുക. പഴയ database ഉണ്ടെങ്കിൽ server നിർത്തി `command.sqlite` backup എടുത്തശേഷം മാത്രം migration ചെയ്യുക. നിലവിലുള്ള account വീണ്ടും സൃഷ്ടിക്കേണ്ടതില്ല.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe app.py supervisor --role admin --org Default
```

Username **supervisor** ആണ്. Password ചോദിക്കുമ്പോൾ കുറഞ്ഞത് 12 characters ഉള്ള സ്വന്തം password നൽകുക. ടൈപ്പ് ചെയ്യുമ്പോൾ സ്ക്രീനിൽ കാണാത്തത് സാധാരണമാണ്.

### 5. Start the local server

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

ഈ terminal തുറന്നുവയ്ക്കുക. Startup പൂർത്തിയായാൽ [Open SentriQ](http://127.0.0.1:8000/) ക്ലിക്ക് ചെയ്യുക. അല്ലെങ്കിൽ **രണ്ടാമത്തെ PowerShell window** തുറന്ന് താഴെയുള്ള command റൺ ചെയ്യുക.

```powershell
Start-Process "http://127.0.0.1:8000/"
```

### 6. Show a recorded crowd video

1. **Username** ആയി `supervisor` നൽകുക. Step 4-ൽ നൽകിയ password ഉപയോഗിച്ച് **Open console** അമർത്തുക.
2. **Open video** അമർത്തി ലാപ്‌ടോപ്പിലുള്ള വീഡിയോ തിരഞ്ഞെടുക്കുക. ആദ്യ ഡെമോയ്ക്ക് ആളുകൾ വ്യക്തമായി കാണുന്ന, ക്യാമറ സ്ഥിരമായ 30–60 സെക്കൻഡ് H.264 MP4 ഉപയോഗിക്കുക. വീഡിയോ സ്വയം തുടങ്ങുന്നില്ലെങ്കിൽ Play അമർത്തുക.
3. **Crowd analysis** വിഭാഗത്തിൽ **Region & calibration** തുറന്ന് ആദ്യം മുഴുവൻ frame ഉപയോഗിക്കുക. യഥാർത്ഥ ground area അളന്നിട്ടില്ലെങ്കിൽ area ഒഴിവാക്കുക. ആദ്യ റണ്ണിൽ dense mode, fire/smoke/fall review എന്നിവ ഓഫ് ആക്കി വയ്ക്കുക.
4. വീഡിയോ പ്ലേ ചെയ്യുമ്പോൾ **Analyze source** അമർത്തുക. പ്ലേബാക്ക് മാത്രം analysis തുടങ്ങില്ല. തിരഞ്ഞെടുത്ത ഫ്രെയിമുകൾ local API-ലേക്ക് പോകും.
5. **Estimate** മാറുന്നതും analysis ചിത്രം കാണുന്നതും പരിശോധിക്കുക. രണ്ട് വ്യത്യസ്ത സമയങ്ങളിലെ ആളുകളുടെ എണ്ണം നേരിട്ട് എണ്ണി estimate-മായി താരതമ്യം ചെയ്യുക. ഇത് recorded replay ആണെന്നും എണ്ണം ഏകദേശമാണെന്നും ഡെമോയിൽ പറയുക.
6. **Stop analysis** അമർത്തി **Disconnect** ചെയ്യുക. Server നിർത്താൻ ആദ്യ terminal-ൽ Ctrl+C അമർത്തുക.

ആദ്യ റണ്ണിൽ pose model ഇല്ലെങ്കിൽ OpenCV HOG ഉപയോഗിക്കും. ദൂരെയുള്ളതോ പരസ്പരം മറഞ്ഞുനിൽക്കുന്നതോ ആയ ആളുകളെ ഇത് വിട്ടുപോകാം. Zero എന്നത് ആളുകൾ ഇല്ലെന്ന ഉറപ്പല്ല. Optional models-ന്റെ license, installation, calibration എന്നിവയ്ക്ക് [operator guide](docs/SETUP.md) കാണുക.

### 7. Restart on demo day

ആദ്യ setup കഴിഞ്ഞാൽ പുതിയ PowerShell window-ൽ ഈ രണ്ട് commands മതി. അതിനുശേഷം [dashboard](http://127.0.0.1:8000/) തുറന്ന് Step 6 ആവർത്തിക്കുക.

```powershell
Set-Location "$HOME\SentriQ-AI"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

### Quick fixes

| Problem | What to do |
|---|---|
| Port 8000 already in use | പഴയ server നിർത്തുക അല്ലെങ്കിൽ `--port 8001` ഉപയോഗിച്ച് [port 8001](http://127.0.0.1:8001/) തുറക്കുക. |
| [API docs](http://127.0.0.1:8000/docs) തുറക്കുന്നു, dashboard 404 | Step 3-ലെ npm commands വീണ്ടും റൺ ചെയ്ത് server restart ചെയ്യുക. |
| Video plays but no estimate | Admin login ആണെന്ന് ഉറപ്പാക്കുക. വീഡിയോ തുടക്കത്തിലേക്ക് മാറ്റി Play, തുടർന്ന് Analyze source അമർത്തുക. |
| Video codec unsupported | താഴെയുള്ള optional conversion ഉപയോഗിച്ച് പുതിയ MP4 തുറക്കുക. |

**Optional conversion** — സ്വന്തം വീഡിയോയുടെ യഥാർത്ഥ path ആദ്യ വരിയിൽ നൽകുക. Original മാറ്റാതെ Videos ഫോൾഡറിൽ പുതിയ ഫയൽ ഉണ്ടാക്കും.

```powershell
$inputVideo = "$HOME\Videos\crowd.mp4"
ffmpeg -n -i "$inputVideo" -t 60 -an -c:v libx264 -pix_fmt yuv420p -movflags +faststart "$HOME\Videos\sentriq-demo.mp4"
```

## Explore the project

- [Documentation and first demonstration](docs/README.md)
- [Architecture, code walkthrough and API routes](docs/CODE.md)
- [Setup, cameras and analysis](docs/SETUP.md)
- [Development progress and remaining checks](docs/PROGRESS.md)
