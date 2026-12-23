# Solasta Save Editor

**v0.5.6 — experimental public preview**

Experimental racial features: add, remove or copy racial definitions while preserving appearance. Movement, Perception and persistence after leveling were tested in-game; individual effects remain partially tested. / Edição racial experimental: adicione, remova ou copie características preservando a aparência. Movimento, Percepção e persistência após subir de nível foram testados; alguns efeitos individuais ainda não foram integralmente testados.

[Previous version / Versão anterior v0.5.5](https://github.com/andersonmary13-wq/solasta-save-editor/releases/tag/v0.5.5)

 · Python 3.10+ · English / Portuguese (Brazil) · MIT License

An unofficial, free, open-source local save editor for **Solasta: Crown of the Magister**. It reads and edits supported GZIP-compressed `.sav` files directly, without modifying the game's installation or requiring a mod. A standalone Windows x64 executable (`SolastaSaveEditor.exe`) is built automatically from this repository's public source code via GitHub Actions and published on [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) alongside its `SHA256SUMS.txt` checksum and MIT `LICENSE`. No game files or private saves are included.

> [!WARNING]
> **Use a separate save slot and keep independent backups.** This is an experimental tool developed through reverse engineering of a limited set of early-campaign saves. Passing automated static analysis, binary round-trip checks, or seeing an immediate change in the game does **not** establish long-term campaign compatibility or guarantee the absence of bugs or vulnerabilities. Not all catalog items, DLCs, or campaigns have been individually validated. Edits to quest logic, spells, skills, feats, proficiencies, attunement, and class-specific features may cause delayed bugs, broken level-up choices, incorrect calculations, unavailable dialogue, missed rewards, or blocked campaign progression. Never edit your only copy of a save.

## What can you edit in Solasta?

Solasta Save Editor is a free, open-source, standalone save game editor for Solasta: Crown of the Magister (Solasta 1). Edit supported `.sav` files offline, without installing a game mod or running a memory trainer.

- **Character stats:** ability scores, optional experimental natural cap 40, HP restoration, experience, and supported proficiencies.
- **Inventory:** gold and other recognized currencies, item stack quantities, item deletion, and supported item creation.
- **Campaign:** faction reputation and experimental quest-state editing.
- **Safety:** exclusive export to a new `.sav` file (never overwriting existing files), bounded GZIP decompression, and automatic `.original.bak` copy of the source save.

See the validation table below and [docs/VALIDATION.md](docs/VALIDATION.md) before using experimental features.

**[Releases (Windows x64 EXE & checksums)](https://github.com/andersonmary13-wq/solasta-save-editor/releases)** · [Download source ZIP](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip) · [FAQ](FAQ.md) · [Security](SECURITY.md) · [Report a bug](https://github.com/andersonmary13-wq/solasta-save-editor/issues)

## Português (Brasil)

Editor de saves **gratuito e de código aberto** (licença MIT) para **Solasta: Crown of the Magister**. Permite editar atributos, moedas, inventário, experiência e reputação de facções diretamente em arquivos `.sav` locais, sem instalar mods nem alterar os arquivos do jogo. Magias, talentos, sintonização, itens inferidos do catálogo e missões possuem limitações experimentais — nem todos os itens do catálogo, DLCs ou campanhas foram validados individualmente.

- **Executável Windows x64 (sem precisar instalar Python):** baixe o pacote `SolastaSaveEditor-v0.5.5-Windows-x64.zip` (ou diretamente `SolastaSaveEditor.exe`, `SHA256SUMS.txt` e `LICENSE`) na página oficial de [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases). O executável é gerado automaticamente pelo GitHub Actions a partir do código-fonte público deste repositório. Como o binário **não possui assinatura digital** (Authenticode), o **Windows SmartScreen** pode exibir um aviso de editor desconhecido na primeira execução — baixe exclusivamente das Releases oficiais deste repositório e confira o hash SHA-256 (`Get-FileHash SolastaSaveEditor.exe -Algorithm SHA256`) antes de executar.
- **Execução pelo código-fonte:** baixe o código-fonte, instale Python 3.10 ou superior com Tkinter e execute `ABRIR_EDITOR.bat` (ou `python editor.py`). O ZIP do código-fonte não inclui o `.exe`.
- **Segurança e backups:** selecione **Português (Brasil)** no topo da interface, exporte sempre para um novo arquivo `.sav` em outro slot e **mantenha backups independentes** dos saves originais fora da pasta do jogo. Verificações automatizadas de código e segurança não constituem garantia absoluta de ausência de vulnerabilidades ou de falhas futuras na campanha. Não há garantia de compatibilidade com todos os saves, DLCs, mods ou Solasta 2.

## Installation and usage

**Option 1 — Windows x64 executable (recommended on Windows):**

1. Open [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) and download `SolastaSaveEditor-v0.5.5-Windows-x64.zip` (or download `SolastaSaveEditor.exe`, `SHA256SUMS.txt`, and `LICENSE` directly).
2. Verify the SHA-256 checksum in PowerShell (`Get-FileHash SolastaSaveEditor.exe -Algorithm SHA256`) against `SHA256SUMS.txt`.
3. Run `SolastaSaveEditor.exe` (Python is not required).
   - **Unsigned binary / SmartScreen notice:** The executable is built directly from the public source code via `.github/workflows/build-windows.yml` (see [docs/BUILD.md](docs/BUILD.md)), using only Python's standard library at runtime, and remains **digitally unsigned**. Because it has no paid code-signing certificate, **Windows Defender SmartScreen** may show a warning dialog. Only run binaries obtained from this repository's official Releases after verifying the SHA-256 checksum, or run from source instead.

**Option 2 — Running from Python source:**

1. Download the source archive from Releases (or clone the repository) and extract it into a new dedicated directory.
2. Install [Python 3.10 or newer](https://www.python.org/downloads/) with Tkinter. On Windows, run `START_EDITOR.bat` (or `ABRIR_EDITOR.bat`). Alternatively run `python editor.py` from the source directory.

**Editing a save:**

1. Select **English** or **Português (Brasil)** at the top of the editor. Language switching preserves staged changes. Internal names appear where a friendly translation is unavailable.
2. Open a `.sav` file. The usual Windows location is `%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves`.
3. Make changes and select **Export new save + backup**. Choose a new `.sav` filename; existing files and backups are never overwritten. The accompanying `.original.bak` file is an untouched copy of the source save, not the edited output.
4. Load the new save in Solasta and test it. Keep your own **independent backups** outside the game's save directory so you can revert to an earlier unmodified save if any delayed issue appears.

## Features and validation status

| Feature | Current evidence / limitation |
|---|---|
| Ability scores, natural limits, all scores to 20/30 | Scores of 32 and successful level-4 ability allocation observed in game with the optional natural cap of 40; interactions with later class progression and magic items not exhaustively tested. Existing higher limits are preserved. |
| Gold, platinum, silver, copper; restore HP | Observed in game. An unidentified currency field remains read-only. |
| Item stack quantities and deletion | Increasing, decreasing and deleting an item observed in game. Deleting equipped or quest items can leave external references. |
| Item creation and catalog | Multiple ordinary/magical items and attribute manuals observed in game. **Partial**: the full discovered catalog includes inferred templates, not an individually validated database of every game item. Special charges, quest objects and effects may fail. |
| Faction reputation | Visible factions observed at +100 (Living Legend) and selective reputation edits verified in game. Other campaign states not exhaustively tested. |
| XP and target level | XP edits and level-up after resting observed in game. Sets XP, not class levels; later choices and progression are not fully verified. |
| Skills and weapon/armor proficiency | Observed in game. **Partial**: only definitions found in the loaded save and imported donor saves; not all 18 skills or combinations are covered. |
| Known/prepared spells | **Partial**: an off-class paladin spell appeared in a wizard repertoire. Casting, effects, later preparation and level-up interactions remain unverified. |
| Feats | **Experimental / incomplete**: can import known definitions or enter real internal names and GUIDs; associated class features/effects are not guaranteed. |
| Attunement | **Experimental**: direct links on recognized eligible equipment; the actual global limit is not changed. More than three effective attunements are not verified. Mundane objects such as food and backpacks are excluded. |
| Quest / campaign state | **High risk**: changes serialized states/outcomes, not the game's scripts, rewards or event execution. Internal-name filtering is heuristic. Real campaign completion is not established. |
| Save comparison | Partial semantic comparison, not a complete binary or quest analysis. |

The tool discovers definitions from the save and can import additional definitions from another save. A definition reference is not proof that a valid item instance can be created. No claim of support for every DLC, game update, modded save or Solasta sequel is made. The current parser targets save format version 12.

## Frequently asked questions / Perguntas frequentes

See the [bilingual FAQ](FAQ.md) for Windows executable vs. source download instructions, SmartScreen and checksum details, save file locations, editing without mods, and compatibility limitations.

## Experimental level-up workaround

If all six ability scores are 30 and level-up requires allocating points, try enabling **Natural cap 40 (experimental; all heroes)** in the Characters tab. It raises serialized natural limits without raising the selected scores above 30 or lowering existing limits. Export a new save before leveling up. A player test on 2026-12-22 confirmed Strength 30 → 32, modifier +11, and completion of level 4. The full cap of 40 and later progression remain unverified. Keep an independent backup.

## Testing, security and build documentation

- Run `python test_i18n.py` and `python test_safety.py` for fixture-free localization, policy, GZIP input, decompression-limit, and exclusive-export safety tests (14 public tests).
- `python test_language_gui.py PATH_TO_SAVE` exercises language switching and export using a compatible user-supplied save with expected early-campaign definitions. It writes temporary copies only.
- The other `test_*.py` files are retained historical regression scripts that require private campaign reference fixtures intentionally **not distributed** for privacy. See [TESTING.md](TESTING.md).
- Automated static analysis (Black, Ruff, Bandit) and unit/startup tests verify code hygiene and structural invariants only; they do **not** run the Solasta engine or constitute an absolute guarantee of absence of vulnerabilities or gameplay defects.
- See [SECURITY.md](SECURITY.md) for vulnerability reporting and security boundaries, [docs/BUILD.md](docs/BUILD.md) for reproducible build steps, [docs/VALIDATION.md](docs/VALIDATION.md) for validation evidence and limitations, [CHANGELOG.md](CHANGELOG.md) for version history, and [CONTRIBUTING.md](CONTRIBUTING.md) for bug reports.

## Privacy and affiliation

The editor operates offline and locally. The Python application uses only the Python standard library, requires no account, and sends no network requests or telemetry. Do not upload private saves, screenshots containing personal information, or game assets in public issues.

This is an independent fan utility, not an official Tactical Adventures product. Solasta and related trademarks belong to their respective owners.

## License

The editor source code is free software licensed under the [MIT License](LICENSE). This license does not apply to Solasta, its trademarks, or any game assets.
