# DDO Russian UI — русификатор интерфейса Dragon's Dogma Online

Source code of the installer published on Nexus Mods: https://www.nexusmods.com/dragonsdogmaonline/mods/47

Русификатор **только интерфейса** (меню, окна, подсказки, магазины, крафт, пешки, кланы, настройки, обучение).
Предметы, оружие, враги, имена NPC, локации, квесты, навыки и достижения остаются на английском.
**Статус:** сейчас переведён только интерфейс (UI). Полный перевод (предметы, оружие, навыки, враги, NPC, локации, квесты) в работе.  
**Status:** UI only for now; the full translation (items, weapons, skills, enemies, NPCs, locations, quests) is in progress.

Перевод сделан с помощью ИИ (Claude и DeepSeek), затем вычитан и поправлен вручную.  
Made with the help of AI (Claude and DeepSeek), then proofread and corrected by hand.

Вики сообщества: https://dogmarising.fandom.com/ru/wiki/Dogma_Rising_%D0%92%D0%B8%D0%BA%D0%B8

## What it does / Что делает
`ddo_ru_ui.py` patches the player's **own** game archives (`nativePC/rom/**/*.arc`) locally. No Capcom files are distributed.
1. Backs up every archive it touches as `<name>.arc.orig` (first run only).
2. Replaces English strings in the archives' `.gmd` text entries with Russian ones from `translations.json.gz`
   (`{ archive: { gmd entry: { English: Russian } } }`, exact string match, so nothing else is changed).
3. Adds Cyrillic glyphs to the game's UI font atlas (`ddo_font_jpn`, `ddo_font_jpn_win`) rendered from the system **Segoe UI** font (`patchfont.py`).
4. Redraws the **picture-text words** in Russian (title menu Game Start / Opening Movie / Config / Exit,
   HUD and result banners: Clear!, LEVEL UP, AREA RANK UP, CRAFT, JOB CHANGE, SKILL GET, ABILITY GET, RETRY...)
   from `word_specs.json` with `wordtex.py`, into the game's own `word*_ID_jpn` texture sheets.
5. Stops the six orb labels on the profile "Status" tab from auto-squeezing (one `.gui` parameter).
6. "Uninstall" copies the `.orig` backups back and removes the manifest `ddo_ru_ui_manifest.json`.

Files: `arc.py` (ARC/ARCC archive read/repack; the Blowfish key is the one used by the open-source Arrowgene.Ddon client),
`gmd.py` (GMD text container), `dxt.py` + `patchfont.py` (DXT5 font atlas + GFD metrics), `fontarcs.json` (archives that contain the font),
`wordtex.py` + `word_specs.json` (picture-text sheets redrawn: font fitting, gradient/bevel, DXT5 re-encoding).

## Run from source
```
pip install -r requirements.txt
python ddo_ru_ui.py                                   # GUI
python ddo_ru_ui.py --path "D:\Games\DDO" --install   # or --uninstall
```

## Build the exe (as published on Nexus)
```
pip install -r requirements.txt
build_exe.bat
```
which runs: `pyinstaller --noconfirm --onefile --windowed --name DDO_Russian_UI --add-data "translations.json.gz;data" --add-data "fontarcs.json;data" --add-data "word_specs.json;data" ddo_ru_ui.py`

## Changelog
* **v1.1 (2026-12-12)** — picture-text sheets redrawn again (title menu, result/HUD banners, RETRY); UI table refreshed.
* v1.0.1 (2026-12-06) — picture-text words added, shop list width fix, font/string updates (not published on Nexus).
* v1.0 (2026-12-04) — first public UI-only release.

## Notes
* Windows 10/11 with Segoe UI font. Close the game and launcher before installing.
* Unofficial fan project. Dragon's Dogma Online is a property of Capcom; the English keys in the translation table are fragments of its UI text.
* Code: MIT. Translations: free to reuse with credit.
