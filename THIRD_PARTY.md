# What comes from other people

| What | Where | Licence |
| --- | --- | --- |
| Bricolage Grotesque, © 2022 The Bricolage Grotesque Project Authors | `src/chartzero/fonts/` | [SIL Open Font License 1.1](src/chartzero/fonts/OFL.txt) |
| Trade numbers of Scotland, 1781 | `examples/scotland_1781.csv` | Measured by us on William Playfair's chart of 1786, which is in the public domain |

**About the font.** The files are the Latin subset at weight 800. The `.ttf` is a converted copy, with a simpler family name and weight setting so that the picture tool can find it, and `widths.json` lists the width of its letters. The original font has no reserved name. These files stay under the Open Font License, and the rest of the project is MIT. The pictures that you make with the library are yours: the font licence does not apply to them.

**No calls to the internet.** The font is inside the package, so the library and its pictures never contact Google Fonts or any other server.

**Packages that you install separately** and that are not copied here: resvg-py (MIT), Pillow (MIT-CMU). ffmpeg is needed only for MP4 files, and you install it yourself.
