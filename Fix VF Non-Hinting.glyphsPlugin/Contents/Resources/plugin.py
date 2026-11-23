# encoding: utf-8
"""
Fix VF Non-Hinting — Glyphs General Plugin

Reproduces gftools fix_unhinted_font automatically after export.

Edit > Set Up VF Non-Hinting… adds these custom parameters to every Variable Font
Setting of the frontmost font:

	gasp Table                        {65535 = 15;}
	Add prep table for non-hinting    ☑ (checkbox)

The checkbox of "Add prep table for non-hinting" switches the post-export
fix on/off. After that export, the plugin patches the exported file with:
	- gasp: {65535: 15}
	- prep: PUSHW 511, SCANCTRL, PUSHB 4, SCANTYPE (dropout control)
	- maxp.maxStackElements >= 1 (needed by the prep program)

Only unhinted TrueType files (.ttf/.woff/.woff2, glyf and no fpgm) are touched.
Requires the FontTools module (Window > Plugin Manager > Modules).
Messages appear in the Macro panel.
"""

import os
import objc
import GlyphsApp
from GlyphsApp import Glyphs, DOCUMENTEXPORTED, EDIT_MENU
from GlyphsApp.plugins import GeneralPlugin
from AppKit import NSMenuItem

PARAMETER = "Add prep table for non-hinting"
MENU_TITLE = "Set Up VF Non-Hinting\u2026"
GASP_PARAMETER = "gasp Table"
GASP_VALUE = {"65535": 15}  # all sizes: gridfit + grayscale + symmetric gridfit + symmetric smoothing
PREP_ASSEMBLY = ["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"]
SUFFIXES = (".ttf", ".woff", ".woff2")


def _log(message):
	print("Fix VF Non-Hinting: %s" % message)


def _isOn(value):
	if value is None:
		return False
	if isinstance(value, str):
		return value.strip().lower() not in ("0", "false", "no", "off")
	try:
		return bool(value)
	except Exception:
		return True


def parameterIsOn(instance):
	"""True if the instance has the parameter, its checkbox is ticked and its value isn't 0/false."""
	if instance is None:
		return False
	try:
		parameter = instance.customParameterActiveForKey_(PARAMETER)  # None if missing or unticked
		if parameter is None:
			return False
		return _isOn(parameter.value)
	except AttributeError:
		return _isOn(instance.customParameters[PARAMETER])


# Glyphs 3 uses INSTANCETYPEVARIABLE == 1; also accept any variant name Glyphs 4 may use.
VARIABLE_TYPES = {1}
for _name in dir(GlyphsApp):
	if "INSTANCETYPE" in _name.upper() and "VARIABLE" in _name.upper():
		VARIABLE_TYPES.add(getattr(GlyphsApp, _name))


def isVariable(instance):
	t = instance.type
	return t in VARIABLE_TYPES or "variable" in str(t).lower()


def setParameters(font):
	"""Adds gasp Table and the prep switch to all Variable Font Settings. Returns their names."""
	updated = []
	for instance in font.instances:
		if not isVariable(instance):
			continue
		instance.customParameters[GASP_PARAMETER] = GASP_VALUE  # type: ignore
		instance.customParameters[PARAMETER] = True  # type: ignore
		for key in (GASP_PARAMETER, PARAMETER):
			try:
				instance.customParameterForKey_(key).active = True  # make sure the checkbox is ticked
			except Exception:
				pass
		updated.append(instance.name)
		_log("%s: %s = %s, %s = %s" % (
			instance.name,
			GASP_PARAMETER, instance.customParameters[GASP_PARAMETER],
			PARAMETER, instance.customParameters[PARAMETER],
		))
	return updated


def registerCheckboxParameter():
	"""
	Make Font Info show PARAMETER with a checkbox in Variable Font Settings.
	Registered fresh at every launch; nothing is written to disk.
	- addType_ needs the Objective-C class (GSInstance.__class__ is the Python wrapper).
	- addType_ only lists it for static exports, so it is also appended to the
	  list Font Info uses for Variable Font Settings.
	"""
	try:
		import objc
		info = objc.lookUpClass("GSGlyphsInfo")
		instanceClass = objc.lookUpClass("GSInstance")
		info.addType_forParameter_forClass_(True, PARAMETER, instanceClass)
		info.addDescription_forParameter_(
			"After export, adds a prep table with dropout control and gasp {65535: 15} "
			"to unhinted TrueType variable fonts (like gftools fix_unhinted_font).",
			PARAMETER)
		variableParameters = info.customVariableInstanceParameters()
		if PARAMETER not in [str(name) for name in variableParameters]:
			variableParameters.addObject_(PARAMETER)
	except Exception:
		import traceback
		_log("could not register the checkbox parameter:\n%s" % traceback.format_exc())


SIBLING_WINDOW = 120  # seconds: webfonts written by the same export


def webfontSiblings(fontPath):
	"""
	Glyphs may report only the .ttf of an export and build the .woff/.woff2 from
	it before this plugin runs. Return same-name webfonts in the same folder that
	were written by the same export, so they get patched too.
	"""
	stem, suffix = os.path.splitext(fontPath)
	if suffix.lower() != ".ttf":
		return []
	siblings = []
	reference = os.path.getmtime(fontPath)
	for webSuffix in (".woff", ".woff2"):
		candidate = stem + webSuffix
		if os.path.isfile(candidate) and abs(os.path.getmtime(candidate) - reference) <= SIBLING_WINDOW:
			siblings.append(candidate)
	return siblings


def fixNonHinting(fontPath):
	from fontTools.ttLib import TTFont, newTable
	from fontTools.ttLib.tables import ttProgram

	if fontPath.lower().endswith(".woff2"):
		try:
			import brotli  # noqa: F401
		except ImportError:
			message = "skipped %s: WOFF2 needs the Brotli module (Window > Plugin Manager > Modules, or pip install brotli for Glyphs' Python)" % os.path.basename(fontPath)
			_log(message)
			Glyphs.showNotification("Fix VF Non-Hinting", message)
			return False

	font = TTFont(fontPath)
	if "glyf" not in font:
		_log("skipped, not TrueType: %s" % fontPath)
		return False
	if "fpgm" in font:
		_log("skipped, font is hinted (has fpgm): %s" % fontPath)
		return False

	gasp = newTable("gasp")
	gasp.gaspRange = {0xFFFF: 15}
	font["gasp"] = gasp

	program = ttProgram.Program()
	program.fromAssembly(PREP_ASSEMBLY)
	prep = newTable("prep")
	prep.program = program
	font["prep"] = prep

	maxp = font["maxp"]
	if getattr(maxp, "maxStackElements", 0) < 1:
		maxp.maxStackElements = 1

	font.save(fontPath)  # keeps woff/woff2 flavor (woff2 needs brotli)
	_log("gasp {65535: 15} + prep written: %s" % fontPath)
	return True


class FixVFNonHinting(GeneralPlugin):

	@objc.python_method
	def settings(self):
		self.name = "Fix VF Non-Hinting"

	@objc.python_method
	def start(self):
		Glyphs.addCallback(self.exportCallback, DOCUMENTEXPORTED)
		registerCheckboxParameter()
		menuItem = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(MENU_TITLE, self.setNonHintingParameters_, "")
		menuItem.setTarget_(self)
		Glyphs.menu[EDIT_MENU].append(menuItem)

	def setNonHintingParameters_(self, sender):
		font = Glyphs.font
		if font is None:
			Glyphs.showNotification(self.name, "No font open.")
			return
		try:
			updated = setParameters(font)
		except Exception as e:
			import traceback
			_log("error setting parameters: %s" % e)
			print(traceback.format_exc())
			Glyphs.showNotification(self.name, "Error, see Macro panel.")
			return
		if updated:
			message = "Parameters added to: %s. Save the file, then export." % ", ".join(updated)
		else:
			message = "No Variable Font Settings found in Font Info > Exports."
		_log(message)
		Glyphs.showNotification(self.name, message)

	@objc.python_method
	def exportCallback(self, notification):
		fontPath = None
		try:
			info = notification.object()
			fontPath = str(info["fontFilePath"]) if info["fontFilePath"] else None
			instance = info["instance"]
			if not parameterIsOn(instance):
				return
			if not fontPath or not os.path.isfile(fontPath):
				_log("exported file not found: %r" % fontPath)
				return
			_log("export reported: %s" % fontPath)
			if not fontPath.lower().endswith(SUFFIXES):
				return
			for path in [fontPath] + webfontSiblings(fontPath):
				try:
					fixNonHinting(path)
				except Exception as e:
					import traceback
					_log("error on %r: %s" % (path, e))
					print(traceback.format_exc())
		except Exception as e:
			import traceback
			_log("error on %r: %s" % (fontPath, e))
			print(traceback.format_exc())

	@objc.python_method
	def __file__(self):
		"""Please leave this method unchanged"""
		return __file__
