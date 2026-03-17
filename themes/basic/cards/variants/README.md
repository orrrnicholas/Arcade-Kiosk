# Variant Overrides

Put variant-specific card faces in:
`assets/cards/variants/<variant_name>/`

The renderer checks variant folders first, then falls back to `assets/cards/`.
Use the same filenames listed in `../EXPECTED_FILENAMES.txt`.

Special rule for Deuces Wild:
- You can override 2s with banner art using:
  - `2_<suit>_dw.png`
  - `2_<suit>_deuces_wild.png`
  - `2_<suit>_banner.png`
  - `2_<suit>_deuces_banner.png`
