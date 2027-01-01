# Jakeho

**English** · [한국어](README.ko.md)

## So, what is this?

Jakeho is a family of Korean fonts based on my fountain pen handwriting. **Daily** captures how I write when I’m jotting down notes. **Formal** shows what my handwriting looks like when I slow down and write neatly. **Code** fits Daily’s letterforms to a fixed-width grid to make code easier to read. All three cover the 11,172 modern Hangul syllables.

[Download 0.877](https://github.com/jakeho/jakeho-font/releases/tag/0.877) · [SIL Open Font License 1.1](LICENSE) · [Build from source](#rebuild-and-verify)

![Jakeho Daily and Formal in English and Korean, with handwritten numbers](output/Jakeho%200.877/Screenshots/Letters.png)

## Who did I think would use this font?

In July 2026, I entered Kyobo Mungo’s handwriting competition with a pretty unremarkable sample of my handwriting and came away empty-handed. The first-place winner would have their handwriting turned into a font. I entered because I wanted a font made from my own handwriting.

These days, anyone can turn their handwriting into a font pretty easily. So I used Astra to make Jakeho from the same handwriting that came nowhere near first place.

## Families

| Family | Weights | Spacing |
| --- | --- | --- |
| Jakeho Daily | Thin 100, Regular 400, Bold 700 | Proportional English and numbers, 0.904 em Hangul |
| Jakeho Formal | Thin 100, Regular 400, Bold 700 | Proportional English and numbers, 0.904 em Hangul |
| Jakeho Code | Regular 400, Bold 700 | 0.500 em per column, two columns per Hangul syllable |

Daily and Formal keep the same text widths across weights. Jakeho Code uses the matching Daily drawings for Regular and Bold. Both weights share the D2Coding grid, so switching weights keeps columns aligned. Enable `liga` and `calt` for the 112 coding ligatures. Use `cv01` for a dotted zero.

[Compare Thin, Regular and Bold](output/Jakeho%200.877/Screenshots/Weights.png) · [Read a paragraph](output/Jakeho%200.877/Screenshots/Reading.png)

<details>
<summary>Compare Jakeho Code Regular and Bold, column alignment and ligatures</summary>

![Jakeho Code at 20 px showing the two weights, aligned columns and operator ligatures](output/Jakeho%200.877/Screenshots/Code.png)

</details>

### Downloads and installation

| Package | Contents |
| --- | --- |
| [Static ZIP](https://github.com/jakeho/jakeho-font/releases/download/0.877/Jakeho-0.877-Static.zip) | All eight faces. Choose this for the complete set. |
| [Code ZIP](https://github.com/jakeho/jakeho-font/releases/download/0.877/Jakeho-0.877-Code.zip) | Jakeho Code Regular and Bold. Both are also in the Static ZIP. |
| [Variable ZIP](https://github.com/jakeho/jakeho-font/releases/download/0.877/Jakeho-0.877-Variable.zip) | Daily and Formal with continuous weight adjustment from 100 to 700. Add the Code ZIP if you also want the monospaced family. |

Unzip your download, install the TTF files and reopen your apps. Keep one active copy of each family. For Daily and Formal, choose either static or variable fonts. If an app shows the same weight for every selection, try the static files.

When upgrading on macOS, choose Replace if Font Book finds an older copy. If Font Book still shows the old version, choose **File > Resolve Duplicates**, click **Resolve Manually**, and select the newer copy.

## Build and other details

### Rebuild and verify

Run from the project root with Python 3.12 and the [pinned dependencies](requirements.txt). The build uses the editable drawings and the supporting font in `sources/`. It creates the intermediate masters in memory and writes the fonts and three release ZIPs to `output/`. The build needs no installed fonts or previous releases.

~~~sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m scripts.build
.venv/bin/python -m scripts.check
~~~

The checks cover all 11,172 Hangul syllables, the 112 operator forms, D2Coding advance widths, the difference in stroke weight between Code Regular and Bold, static and variable outlines, font metadata, package contents and license files. To check the ten font binaries against the [approved hashes](scripts/approved-0.877.sha256) on macOS, run the following command.

~~~sh
(cd 'output/Jakeho 0.877' && shasum -a 256 -c ../../scripts/approved-0.877.sha256)
~~~

### Optional checks on macOS

Use Chrome, Node.js and Playwright to regenerate the four specimen images. Add `--installed` to check name-based lookup and compare rendered widths and ink coverage with the installed static files.

~~~sh
npm install --prefix .venv --no-save --package-lock=false playwright@1.62.1
NODE_PATH="$PWD/.venv/node_modules" node scripts/family_screens.js
~~~

Use Apple command line tools to check spacing across weights and the Code grid. The last command checks the installed user fonts against the release without registering files.

~~~sh
xcrun --sdk macosx clang -fobjc-arc -O2 -framework Foundation -framework AppKit -framework CoreText scripts/measure_mac.m -o .venv/measure_mac
.venv/measure_mac 'output/Jakeho 0.877'
xcrun --sdk macosx clang -fobjc-arc -O2 -framework Foundation -framework AppKit -framework CoreText scripts/check_code_mac.m -o .venv/check_code_mac
.venv/check_code_mac 'output/Jakeho 0.877/Static'
xcrun --sdk macosx clang -fobjc-arc -fblocks -O2 -framework Foundation -framework AppKit -framework CoreText scripts/check_installed_mac.m -o .venv/check_installed_mac
.venv/check_installed_mac 'output/Jakeho 0.877/Static'
~~~

### Source files

[Daily](sources/daily.py) and [Formal](sources/formal.py) define the original Hangul spacing and proportions. Formal uses [redrawn Hangul](sources/formal_hangul.py) and [Latin, numerals and punctuation](sources/formal_roman.py). [Upright](scripts/upright.py) builds the 0.870 drawings on the existing text widths, and [Formal weights](scripts/formal_weights.py) applies the new Hangul to the static and variable masters. [Contours](scripts/contours.py) matches curves across weights. [Latin](sources/latin.py) and [Keyboard](sources/keyboard.py) contain the pen paths for letters, symbols and operators. [Lettering](scripts/lettering.py) assembles the drawings and digits. [Geometry](scripts/geometry.py), [axes](scripts/axes.py), [spacing](scripts/spacing.py) and [fitting](scripts/fitting.py) control stroke interpolation and placement. [Fonts](scripts/fonts.py) and [masters](scripts/masters.py) build the common drawings in memory. [Build](scripts/build.py) applies the proportional spacing and code grid and packages the release. [Check](scripts/check.py) verifies all three families, their license metadata and package contents.

## License

The Jakeho Font Software is licensed under the [SIL Open Font License 1.1](LICENSE). It includes the Daily, Formal and Code font files, the editable glyph sources in `sources/`, the font build, test and proof scripts in `scripts/`, the build manifest and the project documentation. External tools and dependencies retain their own licenses.

All three families use supporting glyphs and OpenType layout tables from [NAVER D2 Coding Ligature 1.4.0](sources/D2CodingLigature.ttf). The [upstream license](https://github.com/naver/d2-coding-font/blob/master/OFL.txt) reserves the names D2Coding and D2Coding-Bold. The three Jakeho names are distinct.

You may share and modify the Font Software. When redistributing it, including in a public source repository, keep it under OFL 1.1 and include the [copyright notices and license](LICENSE) provided in each archive. Do not use NAVER’s reserved names as the primary names of modified fonts without written permission or imply endorsement by the original authors. The fonts and their individual components may not be sold on their own. Private modifications do not need to be published. See [SIL’s guidance for modified fonts](https://openfontlicense.org/how-to-modify-ofl-fonts/).

You can use the fonts for personal or commercial projects. The OFL does not apply to the documents or artwork you create with them. See [SIL’s font usage guide](https://openfontlicense.org/how-to-use-ofl-fonts/).
