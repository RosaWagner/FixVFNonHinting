# Fix VF Non-Hinting.glyphsPlugin

This is a plugin for [Glyphs 3](https://glyphsapp.com/), the font editor by Georg Seifert.
It prepares unhinted TrueType variable fonts for good rasterization on all platforms, the same way [gftools](https://github.com/googlefonts/gftools) `fix-nonhinting` does: on every variable font export, it writes a `gasp` table that asks for smoothing at all sizes, and a minimal `prep` table that switches on dropout control. After installation, it will add the menu item *Edit > Set Up VF Non-Hinting…*

### Glyphs 4

You don't need this plugin in Glyphs 4.2 (4209) or later. There, both tables can be set directly with custom parameters on the Variable Font Setting in *File > Font Info > Exports*, and Glyphs writes them into the TTF and WOFF2 itself:

	Property: gasp Table
	Value: 65535 = 15;

	Property: prep Table Assembly
	Value:
	PUSHW[ ]	/* 1 value pushed */
	511
	SCANCTRL[ ]	/* ScanConversionControl */
	PUSHB[ ]	/* 1 value pushed */
	4
	SCANTYPE[ ]	/* ScanType */

The script [Set VF Non-Hinting](https://github.com/RosaWagner/Glyphs-Scripts/blob/main/Hinting/Set%20VF%20Non-Hinting.py) sets both parameters on all Variable Font Settings of the frontmost font in one go.

### Installation

1. Download the complete ZIP file and unpack it, or clone the repository.
2. Double click the .glyphsPlugin file. Confirm the dialog that appears in Glyphs.
3. Restart Glyphs.

The plugin depends on the *FontTools* module. Please install it via *Window > Plugin Manager > Modules.*

### Usage Instructions

1. Open your font and choose *Edit > Set Up VF Non-Hinting…*
2. Save the file and export your variable fonts (*File > Export > Variable Fonts*).

The menu item adds two custom parameters to every Variable Font Setting in *File > Font Info > Exports:*

	Property: gasp Table
	Value: 65535 = 15;

	Property: Add prep table for non-hinting
	Value: ☑︎

After each variable font export with *Add prep table for non-hinting* switched on, the plugin patches the exported file:

* `gasp`: version 1, one range `{65535: 15}`, i.e., gridfit, grayscale, symmetric gridfit and symmetric smoothing at all sizes.
* `prep`: dropout control, identical to gftools:

	```
	PUSHW[ ] 511
	SCANCTRL[ ]
	PUSHB[ ] 4
	SCANTYPE[ ]
	```

* `maxp.maxStackElements` is raised to at least 1, as the `prep` program needs it.

Only unhinted TrueType fonts are touched. CFF-based exports and fonts that contain TrueType hinting (an `fpgm` table) are left alone. WOFF and WOFF2 files built in the same export are patched as well. Messages appear in *Window > Macro Panel.*

### Why?

Glyphs 3 writes no `prep` table for unhinted TrueType fonts. Without dropout control, thin parts of glyphs can disappear at small sizes in the Windows rasterizer (GDI) and in black-and-white rendering. The `gasp` value `15` asks Windows to smooth in both directions, at all sizes. macOS and FreeType mostly ignore `gasp`, so the table does no harm there.

### Switching It Off

Set the *Add prep table for non-hinting* parameter to `0`, untick it, or delete it. (In Glyphs 4, the parameter shows a checkbox instead of `1`.)

### Requirements

The plugin needs Glyphs 3 and the *FontTools* module, and *Brotli* for patching WOFF2 files. It was tested in Glyphs 3.5. It also runs in Glyphs 4.2, but there the [script](https://github.com/RosaWagner/Glyphs-Scripts/blob/main/Hinting/Set%20VF%20Non-Hinting.py) and the built-in parameters do the job without a plugin. It may not work in versions before Glyphs 3.5.

### License

Copyright 2026 Rosalie Wagner.
Built on the General Plugin template of the [Glyphs SDK](https://github.com/schriftgestalt/GlyphsSDK) by Georg Seifert (@schriftgestalt).
Developed and tested with [Glyphs MCP](https://github.com/thierryc/Glyphs-mcp) by Thierry Charbonnel.
The `gasp` and `prep` values follow `fix_unhinted_font` in [gftools](https://github.com/googlefonts/gftools) by Google Fonts.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

See the License file included in this repository for further details.
