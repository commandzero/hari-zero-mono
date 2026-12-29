# Hari Zero Mono

An independent derivative of [Hari Mono](https://github.com/zorinto/hari-mono)
for terminals and the web. The digit zero has a centered diagonal stroke.
The original advance widths and outer contour are preserved.

The typeface is licensed under the [SIL Open Font License 1.1](LICENSE).

## Downloads

| Edition | Contents |
| --- | --- |
| [Desktop 1.104](dist/HariZeroMono-Desktop-1.104.zip) | Eight unhinted TrueType faces with built-in Powerline symbols |
| [Web 1.104](dist/HariZeroMono-Web-1.104.zip) | Eight WOFF2 faces, CSS and an editable specimen, without the Nerd Fonts patch |

The family includes regular, medium, semibold and bold weights, each with
an italic. Both editions share all 7,758 character mappings, including
box drawing, braille and Powerline. Neither edition embeds the Nerd Fonts
patch. See the [distribution review](REVIEW.md) and [checksums](SHA256SUMS).

**Redistribution.** Keep the included LICENSE and copyright notices with
the fonts, including when bundling selected faces with an application.
Use the 1.104 archives for public distribution. The older 1.103 desktop
archive includes separately licensed icons and is outside this review.

## Use in pxvt

Install the regular, bold, italic and bold italic faces, restart pxvt
and select **Hari Zero Mono** under TrueType. Alternatively, use these
settings in `pxvt.yaml`.

```yaml
font_type: truetype
font: Hari Zero Mono
font_size: 14pt
```

For additional prompt and file icons on macOS, install **Symbols Nerd Font
Mono** or **Terminess Nerd Font Mono** from [Nerd Fonts](https://www.nerdfonts.com/font-downloads)
separately. Restart pxvt and keep Hari Zero Mono selected. Other terminals
may require a fallback font in their settings.

## Use on the web

Serve the WOFF2 files, LICENSE and `hari-zero-mono.css` together. Link that
stylesheet and set `font-family: "Hari Zero Mono", ui-monospace, monospace`
on your code elements. Open `specimen.html` in the web package to
experiment with sizes and weights.

## Build and verify

Use Python 3.10+ and the Google WOFF2 tools (`woff2_decompress` and
`woff2_compress`). On macOS, the Homebrew package is `woff2`. Download the
original, unmodified [desktop](https://github.com/zorinto/hari-mono/releases/download/v1.1.0/HariMono.zip)
and [web](https://github.com/zorinto/hari-mono/releases/download/v1.1.0/HariMono-Web.zip)
archives into `inputs/`. The builder checks their SHA-256 digests. No
commercial font files or system font installation are required.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build_hari_zero.py inputs/HariMono.zip inputs/HariMono-Web.zip
.venv/bin/python verify.py
```

To verify the committed downloads without rebuilding, run
`shasum -a 256 -c SHA256SUMS`. Compression tool versions can affect the
archive bytes. The verifier checks actual mappings, outlines and notices.

The build script adjusts the two inner contours of the slashed zero and
maps U+0030 to that glyph. It sets the new family names and keeps the
other outlines and advance widths. The upright regular slash is 57.21°
from horizontal. Intermediate weights interpolate between regular and
bold angles.

The upstream work is by Vimal Hari, Ahmed Hatem and Renzhi Li. Command
Zero maintains this independent derivative. No endorsement is implied.
