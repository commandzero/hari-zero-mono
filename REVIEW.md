# Hari Zero Mono 1.104 distribution review

## What changed

Both packages now start from the [Hari Mono v1.1.0 release](https://github.com/zorinto/hari-mono/releases/tag/v1.1.0)
under the [SIL Open Font License 1.1](LICENSE). The desktop build reads only
the unhinted TTFs in `HariMono.zip`. The web build uses `HariMono-Web.zip`.
Upstream [builds both sets before applying the optional icon patch](https://github.com/zorinto/hari-mono/blob/v1.1.0/build.sh)
and [packages them separately](https://github.com/zorinto/hari-mono/blob/v1.1.0/package.sh).
The builder checks the SHA-256 of each input against those releases and
preserves their matching LICENSE files byte for byte.

The 1.103 desktop package added 10,578 mappings per face via Nerd Fonts
3.5.1. [Pictogrammers](https://pictogrammers.com/docs/general/license/)
excludes brand and logo icons from its general license and identifies
other artwork subject to individual licenses. The [Nerd Fonts sources](https://github.com/ryanoasis/nerd-fonts/tree/v3.5.1/src/glyphs)
also include artwork under several other licenses. Adding attribution alone
does not establish permission to distribute every imported design under
the [OFL's fifth condition](https://openfontlicense.org/open-font-license-official-text/).
The 1.104 packages exclude the entire patch, including its unmapped glyphs.
No permission to relicense that artwork is assumed.

The branch symbol U+E0A0, separators U+E0B0–U+E0B3 and other built-in
symbols already occur in the unpatched sources. An independently installed
fallback can render extra icons such as U+F120 and U+F0001. No fallback
font is included or covered by this review.

## Verification

Run `shasum -a 256 -c SHA256SUMS` on the published files. Run
`python3 verify.py` with the dependencies listed in the [build instructions](README.md)
to check the following properties.

- Each ZIP has exactly eight faces, its README and the original license.
  The web ZIP also includes CSS and the specimen.
- All 16 faces retain the original copyright and OFL metadata, have
  11,646 glyphs each and match the reviewed inventory of 7,758 mappings.
  The inventory digest includes the glyph names and the U+0030 remapping.
- All mapped outlines and horizontal metrics match between editions for
  each style. Compared with 1.103 desktop, every shared outline is unchanged.
  Returning to upstream spacing restores 337 zero-width and 23 double-width
  mappings per style. Printable ASCII stays at 600 units.

## Redistribution checklist

- Distribute version 1.104 with the upstream copyright notices and LICENSE.
  Keep these alongside the files when embedding selected faces in an app or
  serving them on a website. The upstream license declares no Reserved Font
  Names. The derivative uses its own family name.
- Retain the OFL for the fonts, avoid implying upstream endorsement and
  do not sell the fonts by themselves.
- Keep the superseded 1.103 packages and separately installed fallback
  fonts out of public branches, tags and release assets. Use the reviewed
  1.104 archives in `dist/` or build from the pinned unpatched sources.
- Review any new input archive, inventory change or proposed icon bundle
  before updating the pinned digests.
