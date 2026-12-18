# Application icon (SPEC-016 LCH-11)

By Urs Reupke, the author of 3D Butler; published under the GNU GPL version 3 or later, like
the rest of 3D Butler (user, 2026-12-18; see `LICENSE.md`). Planned refinements: SPEC-037.

Supplied by the user on 2026-12-18 as one Windows icon file (`3db.ico`, ten PNG images:
16, 24, 32, 48, 64, 96, 128, 256, 512 and 1024 px). The files here were built from those
images without scaling or other changes to the pictures.

| File | For | Contents |
|------|-----|----------|
| `3dbutler.ico` | Windows (LCH-02) | The eight standard images 16 to 256 px, unchanged. The 512 and 1024 px images of the original are left out: the ICO format records at most 256 px, so they were listed as 256 px too. |
| `3dbutler.icns` | macOS (LCH-01) | The ten images of an iconset, 16 to 512 pt at @1x and @2x (16 to 1024 px), built with `iconutil -c icns 3dbutler.iconset`. |
| `hicolor/<n>x<n>/apps/3dbutler.png` | Linux (LCH-03) | PNG 16, 24, 32, 48, 64, 96, 128, 256 and 512 px for the `hicolor` icon theme. |

To rebuild: extract the PNG images from the original ICO, name them as in an iconset
(`icon_16x16.png`, `icon_16x16@2x.png`, ..., `icon_512x512@2x.png`) and run `iconutil`; copy
the PNGs into the `hicolor` folders.
