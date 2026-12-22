# Solasta Save Editor

**v0.5.4 — experimental public preview** · Python 3.10+ · English / Portuguese (Brazil)

An unofficial, local save editor for **Solasta: Crown of the Magister**. It reads and edits supported GZIP-compressed save files directly, without modifying the game's installation or requiring a mod. A standalone Windows x64 executable is available through the build workflow; see [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) for published packages. No game files are included.

> [!WARNING]
> **Use a separate save slot and keep independent backups.** This is an experimental tool developed through reverse engineering of a limited set of early-campaign saves. Passing a binary round-trip test or seeing a change in the game does **not** establish long-term compatibility. Even when no immediate error appeared in the successful tests, edits to quest logic, spells, skills, feats, proficiencies, attunement, and class-specific features may cause delayed bugs, broken level-up choices, incorrect calculations, unavailable dialogue, missed rewards, or blocked campaign progression. Do not use your only copy of a save.

## What can you edit in Solasta?

Solasta Save Editor is a free, open-source, standalone save game editor for Solasta: Crown of the Magister (Solasta 1). Edit supported `.sav` files offline, without installing a game mod or running a memory trainer.

- **Character stats:** ability scores, HP, experience and supported proficiencies.
- **Inventory:** gold and other recognized currencies, item quantities and supported item creation.
- **Campaign:** faction reputation and experimental quest-state editing.
- **Safety:** export to a new save file and retain a backup of the original.

See the validation table below before using experimental features.

**[Download source ZIP](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip)** · [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) · [Report a bug](https://github.com/andersonmary13-wq/solasta-save-editor/issues)

## Português (Brasil)

Editor de saves gratuito e de código aberto para **Solasta: Crown of the Magister**. Permite editar atributos, dinheiro, inventário, experiência e reputação de facções diretamente em arquivos `.sav`, sem instalar mods no jogo. Magias, talentos e missões possuem limitações experimentais.

Para começar, baixe o código-fonte pelo link acima, instale Python 3.10 ou superior com Tkinter e execute `ABRIR_EDITOR.bat` no Windows. Selecione Português (Brasil) na interface. Exporte sempre para um novo arquivo e mantenha uma cópia independente do save original. O ZIP do código-fonte não inclui executável; consulte Releases para a versão Windows. Não há garantia de compatibilidade com todos os saves, DLCs ou Solasta 2.

## Installation and usage

**Windows executable:** download the Windows ZIP from Releases when published, extract it and run `SolastaSaveEditor.exe`. Python is not required for the executable. The executable is unsigned.

**Source installation:**

1. Download the source ZIP from Releases (when available), or download the repository source and extract it into a new directory.
2. Install [Python 3.10 or newer](https://www.python.org/downloads/) with Tkinter. On Windows, run `START_EDITOR.bat` (or `ABRIR_EDITOR.bat`). Alternatively run `python editor.py` from the source directory.
3. Select **English** or **Português (Brasil)** at the top of the editor. Language switching preserves staged changes. Internal names may appear where a friendly translation is unavailable.
4. Open a `.sav` file. The usual Windows location is `%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves`.
5. Make changes and select **Export new save + backup**. Choose a new name; existing files are not overwritten. The accompanying `.original.bak` is a copy of the source save, not the edited result.
6. Load the new save in Solasta and test it. Keep your independent backups outside the save directory. If a problem occurs, revert to an earlier unmodified save.

## Features and validation status

| Feature | Current evidence / limitation |
|---|---|
| Ability scores, natural limits, all scores to 20/30 | Scores of 32 and successful level-4 ability allocation observed in game with the optional natural cap of 40; interactions with later class progression and magic items not exhaustively tested. Existing higher limits are preserved. |
| Gold, platinum, silver, copper; restore HP | Observed in game. An unidentified currency field remains read-only. |
| Item stack quantities and deletion | Increasing, decreasing and deleting an item observed in game. Deleting equipped or quest items can leave external references. |
| Item creation and catalog | Multiple ordinary/magical items and attribute manuals observed in game. **Partial**: the full discovered catalog includes inferred templates, not a verified database of every game item. Special charges, quest objects and effects may fail. |
| Faction reputation | Visible factions observed at +100 (Living Legend). Other campaign states not exhaustively tested. |
| XP and target level | XP edits and level-up after resting observed in game. Sets XP, not class levels; later choices and progression are not fully verified. |
| Skills and weapon/armor proficiency | Observed in game. **Partial**: only definitions found in the loaded save and imported donor saves; not all 18 skills or combinations are covered. |
| Known/prepared spells | **Partial**: an off-class paladin spell appeared in a wizard repertoire. Casting, effects, later preparation and level-up interactions remain unverified. |
| Feats | **Experimental / incomplete**: can import known definitions or enter real internal names and GUIDs; associated class features/effects are not guaranteed. |
| Attunement | **Experimental**: direct links on recognized eligible equipment; the actual global limit is not changed. More than three effective attunements are not verified. Mundane objects such as food and backpacks are excluded. |
| Quest / campaign state | **High risk**: changes serialized states/outcomes, not the game's scripts, rewards or event execution. Internal-name filtering is heuristic. Real campaign completion is not established. |
| Save comparison | Partial semantic comparison, not a complete binary or quest analysis. |

The tool discovers definitions from the save and can import additional definitions from another save. A definition reference is not proof that a valid item instance can be created. No claim of support for every DLC, game update, modded save or Solasta sequel is made. The current parser targets save format version 12.

## Frequently asked questions / Perguntas frequentes

See the [bilingual FAQ](FAQ.md) for download instructions, save file locations, editing without mods, and compatibility limitations.

## Experimental level-up workaround

If all six ability scores are 30 and level-up requires allocating points, try enabling **Natural cap 40 (experimental; all heroes)** in the Characters tab. It raises serialized natural limits without raising the selected scores above 30 or lowering existing limits. Export a new save before leveling up. A player test on 2026-12-22 confirmed Strength 30 → 32, modifier +11, and completion of level 4. The full cap of 40 and later progression remain unverified. Keep an independent backup.

## Testing and limitations

- Run `python test_i18n.py` for fixture-free language and policy tests.
- `python test_language_gui.py PATH_TO_SAVE` exercises language switching and export using a compatible save with the expected early-campaign definitions. It writes temporary copies only.
- The other `test_*.py` files are retained historical regression scripts. Several require specific private reference fixtures which are intentionally **not distributed**. See [TESTING.md](TESTING.md).
- Automated tests check structural integrity and rereading. They do not run the Solasta engine or prove that later gameplay will remain correct.
- See [CHANGELOG.md](CHANGELOG.md) for the version history and [CONTRIBUTING.md](CONTRIBUTING.md) for bug reports.

## Privacy and affiliation

The editor operates locally. The Python application does not require an account or send telemetry. Do not upload private saves, screenshots containing personal information, or game assets in public issues. The repository contains source code and documentation only, not game assets or personal campaign files.

This is an independent fan utility, not an official Tactical Adventures product. Solasta and related trademarks belong to their respective owners.

## License

The editor source code is licensed under the [MIT License](LICENSE). This license does not apply to Solasta, its trademarks, or any game assets.
