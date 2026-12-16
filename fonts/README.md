# Fonts

The contract PDFs use only the fonts in this folder. `contracts/render.py` passes
`ignore_system_fonts=True`, so a render looks the same on every machine and on Vercel.

- **Font:** Noto Serif, v2.015 (Regular, Bold, Italic, Bold Italic)
- **Source:** the `NotoSerif` release zip at https://github.com/notofonts/latin-greek-cyrillic/releases
- **License:** SIL Open Font License 1.1, in `OFL.txt`. It has no Reserved Font Name, so the subset files may keep the name.

The files are subset to Latin only (buyer names are Latin script, accents allowed), which keeps each
file near 150 KB. To rebuild them from the original release files:

```sh
pyftsubset NotoSerif-Regular.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+0300-036F,U+1E00-1EFF,U+2000-206F,U+20A0-20C0,U+2100-2122,U+2190-2193,U+2212,U+FB00-FB06" \
  --layout-features='*' \
  --output-file=fonts/NotoSerif-Regular.ttf
```

Repeat for Bold, Italic and BoldItalic. `render.check_characters` refuses any name with a character
these files don't cover, so a missing glyph never prints as an empty box.
