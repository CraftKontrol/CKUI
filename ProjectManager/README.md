# Project Manager
## Version 1.051
### Author: Arnaud Cassone © Artcraft Visuals
It's a TouchDesigner project configurator tool that helps manage project dependencies, configurations, and repositories. 
It provides an easy way to set up and maintain a TouchDesigner projects with the necessary packages and settings.

It does the following:
- Check for saved project location / Open Popup to set project location if not found
- Check for Logger installation paths / Set Logger path if not found
- Check for config.json file / Create config.json file if not found
- Check for gitignore file / Create gitignore file if not found
- Check for the GitPython package / Install it with pip if not found (git itself must already be installed)
- Check for libraries folder
- Clone required libraries on demand
- Show IP addresses for local network access
- Check for WebLogger module installation
- Set the TouchDesigner process priority to High (Windows)
- Switch the Windows power plan to High performance
- Check the versions of the modules and update them

## Performance
Applied at startup (during Setup) and again whenever one of the two toggles on the **Performance** page changes.
Both are **On** by default. An older ProjectManager.tox without these parameters still applies both at startup.

- **High Process Priority**: TouchDesigner runs in the Windows *High* priority class, so it keeps its frame rate when another window has the focus. Off sets it back to *Normal*. *Realtime* is never used, it can freeze Windows.
- **High Performance Power Plan**: switches Windows to the *High performance* power plan, so the CPU is not slowed down by power saving or background throttling. Off switches back to *Balanced*. The plan is machine-wide and **stays active after TouchDesigner closes**. If Windows hides the High performance plan (some Windows 11 installs), it is recreated automatically. Windows needs about 3 seconds for this change: it is done in the background and does not block TouchDesigner.
  It also keeps the screen on, as an installation needs:
  - screen switch-off, sleep and hibernate set to *Never* (mains and battery) on the active plan,
  - screen saver disabled,
  - the display held awake while TouchDesigner runs.

  Off only releases the hold: the timeouts and the screen saver stay as they are, since their previous values are not known.

Every change is written to the Logger. The result is shown in the read-only *Priority* and *Power Plan* fields.

## Logger and CKServer
The main Logger options are also in the System tab, Performance view: level, textport, file, log folder, CKServer.
When *Log to CKServer* is on, each log line is sent to CKServer in a background thread: the HTTP round trip never blocks TouchDesigner (a blocking send froze the frame and the audio for ~150 ms per message). Lines keep the time they were logged. There is no queue: if the server cannot be reached, that line is not sent, and the error is printed with the next message.
The token is read from `config.json`, it is never saved in the .tox. Without a token, only the local log files are written. Restart the project after a change:
```json
"CKServer": { "TokenLog": "..." }
```

## Setup errors
A step of the Setup that fails does not stop the others. *Info* then shows the number of errors, and the Logger gives the name of the step and the Python error. Press *Manual Setup* to try again.
A missing *Libraries* folder is not an error: it is normal on an exhibition computer.

## CKUI version
CKUI has one version for the whole, for example 2026.12.46: breaking change, new feature, then the number of saves of Startup.toe.
- **CKUI Version** shows the version of the Startup.toe your project was made from. It is also in the log at each start. It never changes in a copied project.
- In the library, each save of Startup.toe adds 1 to the last number, here and in `TOX/UI/README.md`. The first two numbers are changed by hand in this README, then the last one goes back to 0.

## Updates
10 seconds after the startup, the Project Manager compares the version of each module with the library, and opens a dialog if there is something new. Choose the modules, then **Update** or **Later**.
- The dialog opens once for each new version. **Check Updates** opens it again.
- It stays closed when an output is open (a show is running), or when the library is not on the computer. The Logger gives the new versions.
- Without an answer, it closes after 30 seconds and nothing changes.
- A module that is newer in the project is shown, but never replaced.

An update keeps the settings, the scenes, the sensors, the audio engines, the image effects and the camera shots of the project. **Other changes made inside a module are replaced**: uncheck the module to keep them.
To protect a part of your own module, put the tag `CKProtected` on this component, directly inside the module: an update never replaces it.
The project file and the old modules are copied in the *Backup* folder. Save the project and restart it after an update.
> note: a project made before version 1.044 cannot update itself. Replace its Project Manager by the one of the library once, then use Check Updates.

## Parameters
| Parameter | Type | Description |
|----------------------|------|---------------------------------|
|Info|Str|display the main status|
|Ckuiversion|Str|Version of the Startup.toe this project was made from. It changes only when the Startup.toe of the library is saved|
|Manualsetup|Pulse|start manual setup|
|Logger|Str|display the Logger status|
|Systeminfos|Header||
|Ipaddress1|Str|display the first IP address|
|Ipaddress2|Str|display the second IP address  etc...|
|Librariesheader|Header||
|Libraries|Folder|set the libraries folder|
|Ckui|Str|Ckui library status|
|Downloadckui|Pulse|start download of Ckui library|
|Ggen|Str|Ggen library status|
|Downloadggen|Pulse|start download of Ggen library|
|Terrain|Str|Terrain library status|
|Downloadterrain|Pulse|start download of Terrain library|
|Checkupdates|Pulse|Compares the modules with the library and opens the update dialog|
|Baseversion|Str|Python page: Python version of TouchDesigner (read only)|
|Installpython|Pulse|Python page: download and install the Python version below|
|Pythonversion|Str|Python page: Python version to install|
|Venv|Header||
|Status|Str|Python page: status of the virtual environment|
|Createvenv|Pulse|Python page: create the virtual environment|
|Version|Menu|Python page: Python used to create the virtual environment|
|Venvfolder|Folder|Python page: folder of the virtual environment, relative to the project|
|Pip|Header||
|Pipinstallpackage|Pulse|Python page: install the package below in the virtual environment|
|Package|Str|Python page: name of the package to install|
|Pipinstallrequirements|Pulse|Python page: install `Assets/Python/requirements.txt`|
|Cktdlibrary|Str|Cktd library status|
|Downloadcktd|Pulse|start download of Cktd library|
|Highpriority|Toggle|Performance page: run TouchDesigner in the Windows High priority class (On by default)|
|Highperformancepower|Toggle|Performance page: switch Windows to the High performance power plan (On by default)|
|Prioritystatus|Str|Performance page: current process priority (read only)|
|Powerplanstatus|Str|Performance page: active Windows power plan (read only)|
