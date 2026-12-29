"""
Project Manager Extension for TouchDesigner
Author: Arnaud Cassone / CraftKontrol
It manages project setup, library paths, and dependencies.
It also sets the Windows process priority and power plan (page Performance,
see SetPerformance).
"""

import json
from threading import local
from TDStoreTools import StorageManager
import TDFunctions as TDF
import os
import pip
import subprocess
import socket 
import datetime
import json
import urllib.request
import os
import sys
import re
import shutil
import traceback
import ctypes
import platform

# Windows power plans. HIGH_COPY is our copy of High performance, for the Windows installs that hide it
PLAN_HIGH = '8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'
PLAN_HIGH_COPY = 'c4c4c4c4-0000-4000-8000-000000000001'
PLAN_BALANCED = '381b4222-f694-41f0-9685-ff5bb260df2e'

# Lines of config.json to fill for each installation, never saved in the .tox
CONFIG_SECRETS = {
	"CKServer": {"TokenLog": ""}, # needed by the Logger to send the logs to CKServer
	"WebLogger": {"Password": ""}, # empty = no password, and no remote control
}


class ProjectManagerExt:
	"""
	ProjectManagerExt description
	"""
	def __init__(self, ownerComp):
		# The component to which this extension is attached
		self.ownerComp = ownerComp
		# properties
		TDF.createProperty(self, 'State', value='Startup', dependable=True,readOnly=False)
		TDF.createProperty(self, 'PythonPath', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'VenvStatus', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'VenvPath', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'VenvPythonExe', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'Logger', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'IpAddresses', value=[], dependable=True,readOnly=False)
		TDF.createProperty(self, 'CKUI', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'CKTDLibrary', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'GGEN', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'TerrainTools', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'CKUIColor', value=(0,0.5,1), dependable=True,readOnly=False)
		TDF.createProperty(self, 'PriorityStatus', value='Unknown', dependable=True,readOnly=False)
		TDF.createProperty(self, 'PowerPlanStatus', value='Unknown', dependable=True,readOnly=False)
		# attributes:
		self.a = 0 # attribute
		self.B = 1 # promoted attribute

		# stored items (persistent across saves and re-initialization):
		storedItems = [
			# Only 'name' is required...
			{'name': 'StoredProperty', 'default': None, 'readOnly': False,
			 						'property': True, 'dependable': True},
		]
		# Uncomment the line below to store StoredProperty. To clear stored
		# 	items, use the Storage section of the Component Editor
		
		# self.stored = StorageManager(self, ownerComp, storedItems)

	def myFunction(self, v):
		debug(v)
		


	def OnCreate(self):
		self.OnStart()

	def OnStart(self):
		
		# check if venv is active
		venvFolder = parent().par.Venvfolder.eval()
		
		# Convert to absolute path if relative
		if venvFolder and not os.path.isabs(venvFolder):
			venvFolder = os.path.abspath(os.path.join(project.folder, venvFolder))
			
		if venvFolder and os.path.exists(venvFolder):
			
			op.Logger.Info(me,"Virtual environment folder found at: {}".format(venvFolder))
			try:
				# Try Scripts subfolder first (Windows venv), then root (embedded Python)
				venvPythonExe = os.path.join(venvFolder, 'Scripts', 'python.exe')
				if not os.path.exists(venvPythonExe):
					venvPythonExe = os.path.join(venvFolder, 'python.exe')
					
				if os.path.exists(venvPythonExe):
					result = subprocess.run([venvPythonExe, '--version'], capture_output=True, text=True, check=True)
					venvPythonVersion = result.stdout.strip()
					op.Logger.Info(me, f"Virtual environment Python version: {venvPythonVersion}")
					self.VenvPythonExe = venvPythonExe
				else:
					op.Logger.Warning(me, f"Python executable not found in venv: {venvFolder}")
					venvPythonVersion = 'Not Found'
					self.VenvPythonExe = 'Unknown'
			except Exception as e:
				op.Logger.Info(me, f"Failed to get Python version from venv: {e}")
				venvPythonVersion = 'Unknown'
				self.VenvPythonExe = 'Unknown'
		
			self.VenvStatus = venvPythonVersion  + " in " + venvFolder
		else:
			op.Logger.Info(me,"Virtual environment not found at: {}".format(venvFolder))
			self.VenvStatus = 'not Found'
			self.VenvPythonExe = 'Unknown'

		# set main project name to the Overall CKUI System name
		if op('/project1') is not None:
			op('/project1').name = 'MainProject'
			op('/perform').par.winop = '/MainProject'
		
		# open a popup window to choose a project folder and name
		if 'NewProject' in project.name:
			self.OpensaveDialog()  
		else:
			self.Setup()

	def OpensaveDialog(self):
		# open the save dialog
		op('Dialogs/ProjectSaveDialog').par.Open.pulse()

	def SavePropject(self):
		# save the current project
		project.save()
 
	def UpdateVersion(self):
		"""
		Version of CKUI, called before each save of the project. 2026.12.46 = breaking change . new feature . save of Startup.toe
		Only the Startup.toe of the library changes it: the last number goes up, here and in TOX/UI/README.md.
		The first two are changed by hand in this README. A project copied from Startup.toe keeps its version.
		"""
		folder, name = os.path.split(project.folder)
		readmePath = folder + '/README.md'
		if name != 'StartupFile' or not project.name.startswith('Startup') or not os.path.exists(readmePath):
			return
		try:
			with open(readmePath, encoding='utf-8-sig', newline='') as f:
				readme = f.read()
			version = re.search(r'(?m)^## Version (\d+\.\d+)\.(\d+)', readme)
			if not version:
				op.Logger.Warning(me,"CKUI version not changed, no line \"## Version 2026.12.46\" in {}".format(readmePath))
				return
			number = '{}.{}'.format(version.group(1), int(version.group(2)) + 1)
			with open(readmePath, 'w', encoding='utf-8-sig', newline='') as f:
				f.write(readme.replace(version.group(0), '## Version ' + number, 1))
		except OSError as e: # the project must be saved in any case
			op.Logger.Warning(me,"CKUI version not changed: {}".format(e))
			return
		self.ownerComp.par.Ckuiversion = number
		op.Logger.Info(me,"CKUI version {}".format(number))

	def Setup(self):
		version = self.ownerComp.par['Ckuiversion'] # None: ProjectManager.tox older than 1.051
		op.Logger.Info(me,"Setup Project Manager, CKUI {}...".format(version if version is not None else ''))
		self.State = 'Setup'
		errors = 0
		# A step that fails is written in the Logger and does not stop the next ones
		for step in [self.InitializeLogger, self.SetPerformance, self.CheckConfig, self.CheckGitignore,
					self.UpdateLibraries, self.CheckDependencies, self.GetSystemInfo, self.SetColors]:
			try:
				step()
			except Exception:
				errors += 1
				op.Logger.Error(me,"Setup: {} failed\n{}".format(step.__name__, traceback.format_exc()))
		self.State = 'Ready' if errors == 0 else '{} error(s), see Logger'.format(errors)
		op.Logger.Info(me,"Project Manager: " + self.State)
		op('DelayedStartup').run(delayFrames=1)
		run('args[0].CheckUpdates()', self, delayMilliSeconds=10000, delayRef=op.TDResources)
		pass
	
	def SetPerformance(self, powercfg=None):
		"""
		Apply the Performance page: process priority, power plan, screen always on (Windows only).
		Windows needs about 3 seconds to change the power plan, so it is done in the background:
		the function then calls itself with the powercfg process to write the result in the Logger.
		"""
		if platform.system() != 'Windows':
			return
		# On when the parameters do not exist (older ProjectManager.tox)
		highPriority = bool(getattr(self.ownerComp.par, 'Highpriority', True))
		highPower = bool(getattr(self.ownerComp.par, 'Highperformancepower', True))

		if powercfg:
			if powercfg.poll() is None: # not finished yet
				run('args[0].SetPerformance(args[1])', self, powercfg, delayMilliSeconds=1000, delayRef=op.TDResources)
				return
			output = powercfg.stdout.read().strip()
			activePlan = output.split('\n')[-1] # GUID: xxxx-xxxx (Plan name)
			self.PowerPlanStatus = activePlan.split('(')[-1].split(')')[0]
			expectedPlans = [PLAN_HIGH, PLAN_HIGH_COPY] if highPower else [PLAN_BALANCED]
			if any(plan in activePlan for plan in expectedPlans):
				op.Logger.Info(me,"Power plan: {}, screen always on: {}".format(self.PowerPlanStatus, highPower))
			else:
				op.Logger.Warning(me,"Power plan not changed, powercfg says: {}".format(output))
			return

		# Process priority (-1 = this process)
		kernel32 = ctypes.windll.kernel32
		kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x80 if highPriority else 0x20)
		self.PriorityStatus = 'High' if kernel32.GetPriorityClass(ctypes.c_void_p(-1)) == 0x80 else 'Normal'
		op.Logger.Info(me,"Process priority: {}".format(self.PriorityStatus))

		# Screen: keep it on while TD runs, no screen saver
		kernel32.SetThreadExecutionState(0x80000003 if highPower else 0x80000000)
		if highPower:
			ctypes.windll.user32.SystemParametersInfoW(0x0011, 0, None, 1)

		# Power plan, then screen / sleep / hibernate timeouts = never and no screen saver at the next logon
		command = 'powercfg /setactive ' + PLAN_BALANCED
		if highPower:
			command = ('powercfg /setactive {0} || (powercfg /duplicatescheme {0} {1} & powercfg /setactive {1})'
				' & (for %t in (monitor standby hibernate) do @(powercfg /change %t-timeout-ac 0 & powercfg /change %t-timeout-dc 0))'
				' & reg add "HKCU\\Control Panel\\Desktop" /v ScreenSaveActive /t REG_SZ /d 0 /f >nul').format(PLAN_HIGH, PLAN_HIGH_COPY)
		powercfg = subprocess.Popen(command + ' & powercfg /getactivescheme', shell=True, text=True, errors='replace',
			stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
		run('args[0].SetPerformance(args[1])', self, powercfg, delayMilliSeconds=3000, delayRef=op.TDResources)

	def GetLocalIP(self):
		hostname = socket.gethostname()    
		IPAddr4 = socket.gethostbyname_ex(hostname)  
		Addresses = []
		for addr in IPAddr4[2]:
			if '.' in addr:
				Addresses.append(addr)
		return Addresses
	
	def GetSystemInfo(self):
		Addresses = self.GetLocalIP()
		# Check if parameters exists then delete them
		for par in parent().pars():
			if par.name.startswith('Ipaddress'):
				par.destroy()

		self.IpAddresses = []
		# Store IP addresses in the list
		for i, addr in enumerate(Addresses):
			self.IpAddresses.append(addr)

		# Create parameters for each IP address
		for i in range(len(self.IpAddresses)): 
			ipPar = parent().customPages[0].appendStr('Ipaddress'+ str(i+1))
			ipPar.default = self.IpAddresses[i]
			ipPar.reset() 
			ipPar.readOnly = True 
			ipPar.order = 4

		op.Logger.Info(me,"System IP Addresses: {}".format(Addresses)) 

	def CheckConfig(self):
		"""Create config.json if it is missing, or add the lines that an older one does not have"""
		configFilePath = project.folder + '/config.json'
		if not os.path.exists(configFilePath):
			self.SaveConfig()
			return
		with open(configFilePath) as configFile:
			config = json.load(configFile)
		missing = [name for name in CONFIG_SECRETS if name not in config]
		if missing:
			# written before the long parts of the file, Modules and Properties
			config = {**{name: config[name] for name in config if name not in ('Modules', 'Properties')},
				**{name: CONFIG_SECRETS[name] for name in missing},
				**{name: config[name] for name in ('Modules', 'Properties') if name in config}}
			with open(configFilePath, 'w') as configFile:
				json.dump(config, configFile, indent=4)
			op.Logger.Info(me,"Config file completed: {}".format(', '.join(missing)))
		op.Logger.Info(me,"Config file found: {}".format(configFilePath))

	def SaveConfig(self):
		# Save the current configuration to a json file
		ProjConfig = self.ownerComp
		config = {
			"Project": project.name.split('.')[0].strip(),
			"ToolsPath": ProjConfig.par.Libraries.eval(),
			"LogPath": op.Logger.par.Logfolder.eval(),
			"TouchDesignerVersion": app.build,
			**CONFIG_SECRETS,
			"Modules": {},
			"Properties": {}
			
		}
		configFilePath = project.folder + '/config.json'
		try:
			with open(configFilePath, 'w') as configFile:
				json.dump(config, configFile, indent=4)
		except Exception as e:
			op.Logger.Error(me,"Failed to save config file: {}".format(e))
			return
		op.Logger.Info(me,"Config file saved: {}".format(configFilePath))

	def CheckGitignore(self):
		# Check if .gitignore file exists in the project folder
		# ignore iterations (projectname.4.toe) to projectname.toe
		
		gitignorePath = os.path.join(project.folder, '.gitignore') 
		projectName = project.name.split('.')[0].strip()


		if not os.path.exists(gitignorePath):
			# create a .gitignore file
			with open(gitignorePath, 'w') as f:
				f.write('*.toe\n')
				f.write('!' + projectName + '.toe\n')
				f.write('Logs/\n')
				f.write('log/\n')
				f.write('Backup/*\n')
				f.write('config.json\n')
				f.write('custom_operators.tox\n')
				f.write('*.bak\n')
				f.write('*.dmp\n')
				f.write('*.pyc\n')
				
			op.Logger.Info(me,".gitignore file created")
		else:
			op.Logger.Info(me,"Project .gitignore exists")
		pass
	
	def InitializeLogger(self):
		
		# Check if WebLogger is present
		if hasattr(op, 'WebLogger'): 
			pass
		
		self.find_all_python_executables()

		# Initialize the logger
		op.Logger.par.Logfolder.expr = "project.folder + '/Logs' "
		op.Logger.par.Active = True 
		op.Logger.par.Logtofile = True
		op.Logger.allowCooking = True
		
		parent().par.Logger = "Ready"
		op.Logger.Info(me,"Logger Initialized.")
		pass
	
	def UpdateLibraries(self):
		# Update the project library path
		self.ProjectLibPath = parent().par.Libraries.eval()

		# Check for the libraries in the project library path
		self.CKUI = 'Not Found'
		self.CKTDLibrary = 'Not Found'
		self.GGEN = 'Not Found'
		self.TerrainTools = 'Not Found'

		if not os.path.isdir(self.ProjectLibPath):
			op.Logger.Warning(me,"Libraries folder not found: {} (normal on an exhibition computer)".format(self.ProjectLibPath))
			return

		for folder in os.listdir(self.ProjectLibPath):
			folderPath = os.path.join(self.ProjectLibPath, folder)
			if os.path.isdir(folderPath):
				if folder.lower().find('ckui') != -1:
					self.CKUI = "Ready"
				elif folder.lower().find('td-library') != -1:
					self.CKTDLibrary = 'Ready'
				elif folder.lower().find('groundgen') != -1:
					self.GGEN = "Ready"
				elif folder.lower().find('terrain-tools') != -1:
					self.TerrainTools = "Ready"
		
		op.Logger.Info(me,"Libraries Checked")
		pass

	def CheckDependencies(self):
		# get global python path
		for path in sys.path:
			if 'Lib/site-packages' in path:
				self.PythonPath = path
				# op.Logger.Info(me,"Python site-packages path: {}".format(self.PythonPath))
				break

			
		if self.PythonPath != 'Unknown':
			
			# check if git is installed
			git = False
			try:
				import git
				# op.Logger.Info(me,"Git is already installed.")
				git = True
			except ImportError:
				op.Logger.Info(me,"Git not found, installing...")
				try:
					subprocess.run(['python', '-m', 'pip', 'install', 'GitPython'], check=True)
					git = True
					pass
				except Exception as e:
					op.Logger.Info(me,"Failed to install Git: {}".format(e))
					return
				
		op.Logger.Info(me,"All dependencies are met.")
		
	def CheckUpdates(self, always=False):
		"""
		Compare the version of each module (Header) with the library (README.md next to its .tox).
		The dialog opens once for each new version, always=True (Check Updates button) opens it again.
		No library on this computer: nothing happens.
		"""
		def readVersion(text): # "My Module  Version 1.040" gives 1.04, 0 if there is no version
			version = re.search(r'(?m)Version +(\d+\.\d+)\s*$', text)
			return float(version.group(1)) if version else 0

		dialog = op('Dialogs/UpdateDialog')
		if dialog is None: # ProjectManager.tox older than 1.044
			op.Logger.Warning(me,"No updates: replace this Project Manager by the one of the library, only once")
			return
		dialog.destroyCustomPars()
		page = dialog.appendCustomPage('Updates')
		self.updates = {} # {toggle of the dialog: (module, version of the library)}
		for module in [self.ownerComp] + op('/MainProject').findChildren(type=COMP, maxDepth=3):
			if module.par['Header'] is None:
				continue
			readmePath = os.path.dirname(tdu.expandPath(str(module.par.externaltox))) + '/README.md'
			if not os.path.exists(readmePath):
				continue
			with open(readmePath, encoding='utf-8-sig') as f:
				library = readVersion(f.read())
			current = readVersion(module.par.Header.label)
			if library == current:
				continue
			toggle = page.appendToggle('Module{}'.format(len(page.pars)), label='{}   {} > {:.3f}'.format(module.name, '{:.3f}'.format(current) if current else '?', library))[0]
			if library > current:
				toggle.val = True
				self.updates[toggle.name] = (module, library)
			else: # newer in the project: shown, never replaced
				toggle.label = '{}   {:.3f}, newer than the library {:.3f}'.format(module.name, current, library)
				toggle.enable = False

		names = ', '.join(toggle.label for toggle in page.pars if toggle.name in self.updates)
		if not always:
			with open(project.folder + '/config.json') as f:
				proposed = json.load(f).get('Updates', {})
			if all(library <= proposed.get(module.name, 0) for module, library in self.updates.values()):
				return
			op.Logger.Info(me,"Updates available: {}".format(names))
			if hasattr(op, 'Output') and any(window.isOpen for window in op.Output.findChildren(type=windowCOMP)):
				op.Logger.Info(me,"An output is open: the update dialog stays closed, use Check Updates")
				return
			dialog.op('AutoClose').run(delayMilliSeconds=30000)
		dialog.op('Title').par.text = 'Choose the modules to update' if names else 'All the modules are up to date'
		dialog.op('Window').par.winopen.pulse()

	def AnswerUpdates(self, update):
		"""Buttons of the update dialog: update the checked modules, or Later. The same versions are not proposed again"""
		dialog = op('Dialogs/UpdateDialog')
		dialog.op('Window').par.winclose.pulse()
		configPath = project.folder + '/config.json'
		with open(configPath) as f:
			config = json.load(f)
		for module, library in self.updates.values():
			config.setdefault('Updates', {})[module.name] = library
		with open(configPath, 'w') as f:
			json.dump(config, f, indent=4)

		modules = [module for name, (module, library) in self.updates.items() if update and dialog.par[name]]
		if not modules:
			return
		# copy of the project, as it was saved the last time
		os.makedirs(project.folder + '/Backup', exist_ok=True)
		if os.path.exists(project.folder + '/' + project.name):
			shutil.copyfile(project.folder + '/' + project.name, project.folder + '/Backup/BeforeUpdate_' + project.name)
		modules.sort(key=lambda module: module == self.ownerComp) # the Project Manager is the last one
		names, failed = [module.name for module in modules], []
		for module, name in zip(modules, names):
			try:
				self.UpdateModule(module)
			except Exception:
				failed.append(name)
				op.Logger.Error(me,"Update of {} failed, the old module is in the Backup folder\n{}".format(name, traceback.format_exc()))
		# wires and columns of the image effects, when the new extensions are ready
		run("if hasattr(op, 'Rendering') and hasattr(op.Rendering, 'UpdateFx'): op.Rendering.UpdateFx()", delayFrames=10, delayRef=op.TDResources)
		text = 'Updated: {}\n\nSave the project and restart it. The old modules are in the Backup folder.'.format(', '.join(name for name in names if name not in failed))
		if failed:
			text += '\n\nFAILED: {}. Read the Logger.'.format(', '.join(failed))
		op.TDResources.op('popDialog').OpenDefault(title='CKUI updates', buttons=['OK'], text=text)

	def UpdateModule(self, module):
		"""
		Update a module with the one of the library, the old one is saved in the Backup folder.
		The module stays in place, only its content is replaced. What belongs to the project is not touched:
		settings, scenes, sensors, audio engines, image effects, and every component with the tag CKProtected. (A copied scene would be loaded again from Template.tox, and lost.)
		"""
		def isProjectPart(child):
			return (child.name == 'Scenes' or bool({'CKSensor', 'CKAudio', 'CKProtected'} & set(child.tags))
				or child.name == 'Fx' and bool(child.findChildren(depth=1, tags=['CKFx']))) # effects of Rendering

		def restoreSettings(settings):
			for path, parName, mode, value, expression in settings:
				par = op(path).par[parName] if op(path) else None
				if par is None: # it does not exist any more
					continue
				if mode == ParMode.EXPRESSION:
					par.expr = expression
				elif mode == ParMode.CONSTANT:
					par.val = value

		name = module.name
		toxPath, oldVersion = tdu.expandPath(str(module.par.externaltox)), module.par.Header.label.split(' ')[-1]
		module.save('{}/Backup/{}_{}.tox'.format(project.folder, name, oldVersion))

		# settings of the module, and of its components that have a global shortcut or a version (State Machine, effects...)
		parts = tuple(child.path + '/' for child in module.children if isProjectPart(child))
		components = [module] + [child for child in module.findChildren(type=COMP) if not (child.path + '/').startswith(parts or '-')
			and (child.par.opshortcut.eval() or child.par['Header'] is not None)]
		settings = [(component.path, par.name, par.mode, par.val, par.expr) for component in components for par in component.customPars
			if par.page.name != 'External' and not par.readOnly and par.style not in ('Pulse', 'Header', 'Sequence')]
		blocks = {par.name: module.seq[par.name].numBlocks for par in module.customPars if par.style == 'Sequence'}

		# wires between the parts of the project and the rest of the module
		opposite = {'inputConnectors': 'outputConnectors', 'outputConnectors': 'inputConnectors'}
		wires = [(child, side, connector.index, wire.owner.name, wire.index) for child in module.children if child.isCOMP and isProjectPart(child)
			for side in opposite for connector in getattr(child, side) for wire in connector.connections]

		storage = op('/').create(baseCOMP, 'UpdateStorage')
		storage.allowCooking = False
		library = storage.loadTox(toxPath)

		# content
		for child in module.children:
			if child.valid and not isProjectPart(child): # valid: a docked operator is destroyed with its owner
				child.destroy()
		module.copyOPs([child for child in library.children if not isProjectPart(child)
			or child.name == 'Fx' and module.op('Fx') is None]) # Rendering older than 1.015: its Fx is replaced

		for part, side, index, other, otherIndex in wires:
			if module.op(other):
				getattr(part, side)[index].connect(getattr(module.op(other), opposite[side])[otherIndex])

		# parameters of the library, then the settings of the project
		module.copyParameters(library, custom=True, builtin=True)
		module.par.externaltox, module.par.enableexternaltox = toxPath, False
		for parName in blocks:
			if module.par[parName] is not None:
				module.seq[parName].numBlocks = blocks[parName]
		run('args[0](args[1])', restoreSettings, settings, delayFrames=5, delayRef=op.TDResources) # when the menus are ready
		module.par.reinitextensions.pulse()
		storage.destroy()
		op.Logger.Info(me,"Module updated: {} {} > {}".format(name, oldVersion, module.par.Header.label.split(' ')[-1]))

	def DownloadLibrary(self, libName):
		# Download the specified library from Github
		import git
		if libName == 'CKUI':
			repoName = 'CKUI'
			repoURL = 'https://github.com/CraftKontrol/CKUI.git'
			op.Logger.Info(me,"Cloning repository {} from {}".format(repoName, repoURL))
			try:
				subprocess.run(['git', 'clone', repoURL, os.path.join(self.ProjectLibPath, repoName)], check=True)
				op.Logger.Info(me,"Repository {} cloned successfully.".format(repoName))
				self.CKUI = 'Ready'
			except Exception as e:
				op.Logger.Info(me,"Failed to clone repository {}: {}".format(repoName, e))

		elif libName == 'GGEN':
			repoName = 'GroundGen-for-Touchdesigner'
			repoURL = 'https://github.com/CraftKontrol/GroundGen-for-Touchdesigner.git'
			op.Logger.Info(me,"Cloning repository {} from {}".format(repoName, repoURL))
			try:
				subprocess.run(['git', 'clone', repoURL, os.path.join(self.ProjectLibPath, repoName)], check=True)
				op.Logger.Info(me,"Repository {} cloned successfully.".format(repoName))
				self.GGEN = 'Ready'
			except Exception as e:
				op.Logger.Info(me,"Failed to clone repository {}: {}".format(repoName, e))
			
		elif libName == 'TerrainTools':
			repoName = 'Terrain-Tools-for-Touchdesigner'
			repoURL = 'https://github.com/CraftKontrol/Terrain-Tools-for-Touchdesigner.git'
			op.Logger.Info(me,"Cloning repository {} from {}".format(repoName, repoURL))
			try:
				subprocess.run(['git', 'clone', repoURL, os.path.join(self.ProjectLibPath, repoName)], check=True)
				op.Logger.Info(me,"Repository {} cloned successfully.".format(repoName))
				self.TerrainTools = 'Ready'
			except Exception as e:
				op.Logger.Info(me,"Failed to clone repository {}: {}".format(repoName, e))
			pass
		elif libName == 'CKTDLibrary':

			repoName = 'TD-Library'
			repoURL = 'https://github.com/CraftKontrol/TD-Library.git'
			op.Logger.Info(me,"Cloning repository {} from {}".format(repoName, repoURL))
			try:
				
				subprocess.run(['git', 'clone', repoURL, os.path.join(self.ProjectLibPath, repoName)], check=True)
			
				op.Logger.Info(me,"Repository {} cloned successfully.".format(repoName))
				self.CKTDLibrary = 'Ready'
			except Exception as e:
				op.Logger.Info(me,"Failed to clone repository {}: {}".format(repoName, e))
			pass

		
		pass
	
	def LogMessage(self, info):
		"""Send the log message to all the browsers connected to the WebLogger"""
		if not hasattr(op, 'WebLogger'):
			return
		message = info['logItemDict']['message']
		path = ''
		if 'path:' in message: # op.Logger.Info(me, "text") gives "type:textDAT path:/... - text"
			source, separator, message = message.partition(' - ')
			path = source.split('path:')[1]
		data = json.dumps({"type": "error", "errorType": info['logItemDict']['level'], "errorMsg": message,
			"errorSrc": path.split('/')[-1], "traceback": path, "date": datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')})
		for row in op.WebLogger.op('table_clients').rows()[1:]:
			op.WebLogger.op('webserver1').webSocketSendText(row[0].val, data)

	def DownloadInstallPython(self, version):
		# Download and install the specified Python version
		if version == "":
			return
		

		#check if thsis version is already installed in LOCALAPPDATA or in PROGRAMFILES
		local = os.path.join(os.getenv('LOCALAPPDATA'), 'Programs', 'Python', 'Python' + str(version).replace('.', '')[:-1])
		programs = os.path.join(os.getenv('PROGRAMFILES'), 'Python' + str(version).replace('.', '')[:-1])

		localExists = os.path.exists(local)
		programsExists = os.path.exists(programs)

		# check if is on PATH
		sysPath = os.environ['PATH']

		if not localExists and not programsExists:
			op.Logger.Info(me,f"Python {version} is not installed, Downloading and Installing...")
			
			# Determine the download URL based on win 64bit
			downloadURL = f"https://www.python.org/ftp/python/{sys.version}/python-{sys.version}-amd64.exe"
			installerPath = os.path.join(os.getenv('TEMP'), f'python-{sys.version}-amd64.exe')
			try:
				# Download the installer
				urllib.request.urlretrieve(downloadURL, installerPath)
				op.Logger.Info(me,f"Downloaded Python {version} installer.")
				
				# Run the installer silently
				subprocess.run([installerPath, 'InstallAllUsers=1', 'PrependPath=1'], check=True)
				op.Logger.Info(me,f"Python {version} installed successfully.")

				
			except Exception as e:
				op.Logger.Error(me,f"Failed to download or install Python {version}: {e}")

		else:
			op.Logger.Info(me,f"Python {version} is already installed.")
		# check add to PATH
		if localExists:
			if local in sysPath:
				op.Logger.Info(me,f"Python {version} is already on PATH.")
			else:
				op.Logger.Info(me,f"Python {version} is not on PATH, Adding...")
				# add it to PATH
				os.environ['PATH'] += ';' + local
		if programsExists:
			if programs in sysPath:
				op.Logger.Info(me,f"Python {version} is already on PATH.")
			else:
				op.Logger.Info(me,f"Python {version} is not on PATH, Adding...")
				# add it to PATH
				os.environ['PATH'] += ';' + programs

		self.find_all_python_executables()
		
		pass

	def find_all_python_executables(self):
		
		possible_paths = [
			f"C:/Python{sys.version_info.major}{sys.version_info.minor}/python.exe",
			f"C:/Program Files/Python{sys.version_info.major}{sys.version_info.minor}/python.exe",
			f"C:/Program Files (x86)/Python{sys.version_info.major}{sys.version_info.minor}/python.exe",
			f"C:/Users/{os.getlogin()}/AppData/Local/Programs/Python/Python{sys.version_info.major}{sys.version_info.minor}/python.exe",
		]

		path_env = os.environ.get('PATH', '')

		for path in path_env.split(os.pathsep):
			python_exe_path = os.path.join(path, 'python.exe')
			if os.path.isfile(python_exe_path):
				possible_paths.append(python_exe_path)

			python_executables = [path for path in possible_paths if os.path.exists(path)]
			self.ownerComp.par.Version.menuNames = python_executables

			python_labels = []
		for path in python_executables:
			if 'Python' in path:
				python_labels.append('Python' + path.split('Python')[-1].split('/')[0])
			else:
				python_labels.append(os.path.basename(path))
			self.ownerComp.par.Version.menuLabels = python_labels

	def CreateVenv(self):
		
		version = parent().par.Version.eval() # ex python39/python.exe
		#check if thsis version is already installed in LOCALAPPDATA or in PROGRAMFILES
		possible_paths = [
			f"C:/Program Files/",
			f"C:/Users/{os.getlogin()}/AppData/Local/Programs/Python/",
		]

		#check if version is on possible paths
		pythonExe = 'Unknown'
		for basePath in possible_paths:
			pythonPath = os.path.join(basePath, version)
			
			if os.path.exists(pythonPath):
				pythonExe = pythonPath
				break

		if pythonExe == 'Unknown':
			op.Logger.Warning(me,"Desired Python version not found: {}".format(version))
			self.VenvStatus = 'Failed'
			return
		
		# create the venv

		venvFolder = parent().par.Venvfolder.eval()
		if venvFolder == '':
			op.Logger.Warning(me,"Venv folder name is empty.")
			return
		venvPath = os.path.join(project.folder, venvFolder)
		if not os.path.exists(venvPath):
			op.Logger.Info(me,"Creating virtual environment at: {}".format(venvPath))
			try:
				subprocess.run([pythonPath, '-m', 'venv', venvPath], check=True)
				op.Logger.Info(me,"Virtual environment created successfully.")
				self.VenvStatus = 'Ready'
			except Exception as e:
				op.Logger.Error(me,"Failed to create virtual environment: {}".format(e))
		else:
			op.Logger.Info(me,"Virtual environment already exists at: {}".format(venvPath))
			self.VenvStatus = 'Ready'

		self.VenvPythonExe = os.path.join(venvFolder, 'Scripts', 'python.exe')


			# add it to PATH
		if venvPath not in os.environ['PATH']:
			os.environ['PATH'] += ';' + venvPath
			op.Logger.Info(me,"Virtual environment added to PATH.")
			#add scripts folder too
			os.environ['PATH'] += ';' + os.path.join(venvPath, 'Scripts')
		try:
			venvPythonExe = os.path.join(venvFolder, 'Scripts', 'python.exe')
			result = subprocess.run([venvPythonExe, '--version'], capture_output=True, text=True, check=True)
			venvPythonVersion = result.stdout.strip()
			op.Logger.Info(me, f"Virtual environment Python version: {venvPythonVersion}")
			self.VenvStatus = venvPythonVersion + " in /" + venvFolder
		except Exception as e:
			op.Logger.Warning(me, f"Failed to get Python version from venv: {e}")
			venvPythonVersion = 'Unknown'

		
		#Install pip in the venv
		try:
			subprocess.run([self.VenvPythonExe, '-m', 'ensurepip'], check=True)
			op.Logger.Info(me,"pip installed in virtual environment.")
		except Exception as e:
			op.Logger.Error(me,"Failed to install pip in virtual environment: {}".format(e))

	def PipInstallPackage(self, packageName):
		# Install the specified package in the virtual environment
		packageName = str(packageName)
		
		venvFolder = parent().par.Venvfolder.eval()
		
		# Convert to absolute path if relative
		if not os.path.isabs(venvFolder):
			venvFolder = os.path.abspath(os.path.join(project.folder, venvFolder))
		
		# Try both possible locations for python.exe (venv root and Scripts subfolder)
		pythonExe = os.path.join(venvFolder, 'Scripts', 'python.exe')
		if not os.path.exists(pythonExe):
			pythonExe = os.path.join(venvFolder, 'python.exe')
		
		if not os.path.exists(pythonExe):
			op.Logger.Warning(me,"Python executable not found in venv at: {}".format(venvFolder))
			return
			
		try:
			subprocess.run([pythonExe, '-m', 'pip', 'install', packageName], check=True)
			op.Logger.Info(me,"Package {} installed successfully in virtual environment.".format(packageName))
		except Exception as e:
			op.Logger.Error(me,"Failed to install package {}: {}".format(packageName, e))

	def PipInstallRequirements(self):
		# Install packages from Assets/Python/requirements.txt
		venvFolder = parent().par.Venvfolder.eval()
		
		# Convert to absolute path if relative
		if not os.path.isabs(venvFolder):
			venvFolder = os.path.abspath(os.path.join(project.folder, venvFolder))
		
		# Try both possible locations for python.exe (venv root and Scripts subfolder)
		pythonExe = os.path.join(venvFolder, 'Scripts', 'python.exe')
		if not os.path.exists(pythonExe):
			pythonExe = os.path.join(venvFolder, 'python.exe')
		
		if not os.path.exists(pythonExe):
			op.Logger.Warning(me,"Python executable not found in venv at: {}".format(venvFolder))
			return
			
		requirementsPath = os.path.join(project.folder, 'Assets', 'Python', 'requirements.txt')
		if not os.path.exists(requirementsPath):
			op.Logger.Warning(me,"requirements.txt file not found at: {}".format(requirementsPath))
			return
		
		op.Logger.Info(me,"Installing from: {}".format(requirementsPath))
		op.Logger.Info(me,"Using Python: {}".format(pythonExe))
		
		try:
			subprocess.run([pythonExe, '-m', 'pip', 'install', '-r', requirementsPath], check=True)
			op.Logger.Info(me,"Packages from requirements.txt installed successfully in virtual environment.")
		except Exception as e:
			op.Logger.Error(me,"Failed to install packages from requirements.txt: {}".format(e))

		




	def SetColors(self):
		# Set colors of all nodes in the project to CKUIColor
		# not for nodes inside components named 'Content'
		# not for nodes inside components with tag 'CKLib'
		# recursively exclude those nodes
		ckColor = self.CKUIColor
		for node in op('/MainProject').findChildren():
			exclude = False
			if 'CKLib' in node.tags:
				exclude = True
			parentComp = node.parent()
			try:
				while parentComp is not None:
					if parentComp.name == 'Content' or 'CKLib' in parentComp.tags:
						exclude = True
						break
					parentComp = parentComp.parent()
			except:
				pass
			if not exclude:
				# Set the node color
				node.color = ckColor

				# set Icon color if exists
				if node.name == 'ico':
					node.par.fontcolorr = ckColor[0]
					node.par.fontcolorg = ckColor[1]
					node.par.fontcolorb = ckColor[2]
			
		

