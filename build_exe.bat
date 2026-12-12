@echo off
rem Builds DDO_Russian_UI.exe (needs Python 3.10+ and: pip install -r requirements.txt)
pyinstaller --noconfirm --onefile --windowed --name DDO_Russian_UI --add-data "translations.json.gz;data" --add-data "fontarcs.json;data" --add-data "word_specs.json;data" ddo_ru_ui.py
echo Result: dist\DDO_Russian_UI.exe
