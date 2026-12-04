# DDO Russian UI — русификатор интерфейса Dragon's Dogma Online

Source code of the installer published on Nexus Mods: https://www.nexusmods.com/dragonsdogmaonline/mods/47

Русификатор **только интерфейса** (меню, окна, подсказки, магазины, крафт, пешки, кланы, настройки, обучение).
Предметы, оружие, враги, имена NPC, локации, квесты, навыки и достижения остаются на английском.
**Статус:** сейчас переведён только интерфейс (UI). Полный перевод (предметы, оружие, навыки, враги, NPC, локации, квесты) в работе.  
**Status:** UI only for now; the full translation (items, weapons, skills, enemies, NPCs, locations, quests) is in progress.

Перевод сделан с помощью Claude (ИИ), затем вычитан и поправлен вручную.  
Made with the help of Claude (AI), then proofread and corrected by hand.

Вики сообщества: https://dogmarising.fandom.com/ru/wiki/Dogma_Rising_%D0%92%D0%B8%D0%BA%D0%B8

## What it does / Что делает
`ddo_ru_ui.py` patches the player's **own** game archives (`nativePC/rom/**/*.arc`) locally. No Capcom files are distributed.
1. Backs up every archive it touches as `<name>.arc.orig` (first run only).
2. Replaces English strings in the archives' `.gmd` text entries with Russian ones from `translations.json.gz`
   (`{ archive: { gmd entry: { English: Russian } } }`, exact string match, so nothing else is changed).
3. Adds Cyrillic glyphs to the game's UI font atlas (`ddo_font_jpn`, `ddo_font_jpn_win`) rendered from the system **Segoe UI** font (`patchfont.py`).
4. Stops the six orb labels on the profile "Status" tab from auto-squeezing (one `.gui` parameter).
5. "Uninstall" copies the `.orig` backups back and removes the manifest `ddo_ru_ui_manifest.json`.

Files: `arc.py` (ARC/ARCC archive read/repack; the Blowfish key is the one used by the open-source Arrowgene.Ddon client),
`gmd.py` (GMD text container), `dxt.py` + `patchfont.py` (DXT5 font atlas + GFD metrics), `fontarcs.json` (archives that contain the font).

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
which runs: `pyinstaller --noconfirm --onefile --windowed --name DDO_Russian_UI --add-data "translations.json.gz;data" --add-data "fontarcs.json;data" ddo_ru_ui.py`

## Notes
* Windows 10/11 with Segoe UI font. Close the game and launcher before installing.
* Unofficial fan project. Dragon's Dogma Online is a property of Capcom; the English keys in the translation table are fragments of its UI text.
* Code: MIT. Translations: free to reuse with credit.
