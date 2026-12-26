# Solasta Save Editor

[Open the web editor](https://andersonmary13-wq.github.io/solasta-save-editor/) · [Windows x64](https://github.com/andersonmary13-wq/solasta-save-editor/releases/latest) · [Download source](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip) · [Português](#português-do-brasil)

![An enchanted crown above a ruined observatory](web/crown.webp)

Open a campaign save from **Solasta: Crown of the Magister**, choose a party member and edit a copy. You can give a rogue a wizard’s spellbook, add a single feat, adjust an item stack or change your party’s gold. Both versions support English and Brazilian Portuguese.

**Keep the original save.** Load the edited copy in a separate slot and check your next level-up before you continue a long campaign. Some changes can affect later quests or leave you with no spells to choose.

> [!WARNING]
> **Known issue after a long rest.** Avoid giving one character too many different powers that recharge on rest. The recovery list can push **Level Up** and **Prepare Spells** off the bottom of the screen for the whole party. If that happens, reopen the save in the editor, remove some of the powers you added and test a new copy. [Screenshot and steps](docs/VALIDATION.md#long-rest-complete)

## Edit a save in your browser

1. Open [Solasta Save Editor](https://andersonmary13-wq.github.io/solasta-save-editor/). The first file takes a little longer to open while the browser loads the Python runtime.
2. Click **Choose files** or drop a campaign `.sav` onto the page. On Windows, paste this path into File Explorer.

   ```text
   %USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves
   ```

3. Pick a character and apply your changes. Each open file has its own undo history. **Reset** returns to the original.
4. Click **Download copy**, give it a new name and move the downloaded file to the Saves folder. Closing the tab clears the working copies.

The [browser interface](web/app.js) runs the [Python save engine](editor_core.py) in a [Web Worker](web/worker.js) through Pyodide. GitHub Pages serves the site, fonts and runtime. The editor keeps your saves in browser memory. It sends no save data to the server and includes no analytics. The language preference is stored locally.

## Use the Windows version

Download [the latest release](https://github.com/andersonmary13-wq/solasta-save-editor/releases/latest). The ZIP contains `SolastaSaveEditor.exe`, `SHA256SUMS.txt` and the license. Extract it and run the executable. You don’t need Python. The app is unsigned, so Windows may show a SmartScreen warning. See [Build and checksums](docs/BUILD.md) for verification steps.

Choose **Export new save + backup** to create a separate save and an untouched `.original.bak` copy. The desktop editor also offers save comparison. If you prefer to run the source, install Python 3.10 or later with Tk and launch `START_EDITOR.bat` or `python editor.py`.

## What you can change

| Area | Options |
| --- | --- |
| Character | Ability scores up to 30, optional natural limit of 40, healing and XP targets through level 16 where supported |
| Training | Individual or multiple feats, skills, languages, racial traits and weapon or armor proficiencies |
| Spells | 11 casting profiles, 32 subclass lists, individual spells, cantrips, spellbooks, preparation, pact slots and Mystic Arcanum |
| Inventory | Add or remove supported items, edit stack sizes and manage attunement |
| Campaign | Party funds, faction reputation and selected quest states |

The editor targets **save format 12**. The local game checks used Solasta 1.5.46 for Windows. The base campaign and Lost Valley stop at level 12. Palace of Ice supports level 16. Custom adventures can also reach 16. Solasta handles the actual level-up.

**Multiple repertoires.** In one test, the character sheet listed 36 spells and cantrips across four repertoires. Cast Spell showed only 15 of them. Putting all 36 on a single bard list made them visible, but they shared Charisma and the bard’s slots. The editor warns you when you mix lists.

**Campaign changes.** Switching a quest status can skip dialogue or rewards. Some items need a DLC or a specific owner. Modded saves, every catalog entry and full campaign playthroughs remain unverified. See [game checks and limits](docs/VALIDATION.md).

## Português do Brasil

[Editar no navegador](https://andersonmary13-wq.github.io/solasta-save-editor/) · [Baixar para Windows](https://github.com/andersonmary13-wq/solasta-save-editor/releases/latest) · [Código-fonte](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip)

Selecione **PT-BR** e abra o save da campanha. Escolha o personagem e aplique as mudanças. Dá para escolher um talento, marcar várias perícias ou adicionar uma lista de magias. O navegador processa o arquivo no seu computador. Clique em **Baixar cópia**, escolha outro nome e mova o arquivo para a pasta de saves indicada na página.

**Guarde o original.** No Windows, a versão para computador também gera um backup ao exportar. Para rodar pelo código-fonte, use o Python 3.10 ou mais recente com Tk e abra `ABRIR_EDITOR.bat`.

> [!WARNING]
> **Limitação conhecida após o descanso longo.** Evite dar a um só personagem muitas habilidades diferentes que recarregam ao descansar. A lista de recuperação pode empurrar os botões **Level Up** e **Prepare Spells** de todo o grupo para fora da tela. Se isso acontecer, reabra o save no editor, remova algumas das habilidades que você adicionou e teste uma nova cópia. [Ver captura e instruções](docs/VALIDATION.md#long-rest-complete)

Ao misturar repertórios, algumas magias podem aparecer na ficha e ficar sem botão no menu de conjuração. Aprender todas as opções de uma vez pode dificultar a evolução. Alterar missões pode afetar diálogos e recompensas. Confira a cópia no jogo antes de continuar a campanha.

## Source and tests

- [Run the public tests](TESTING.md) or inspect the [GitHub Actions logs](https://github.com/andersonmary13-wq/solasta-save-editor/actions). Automated checks use synthetic inputs. Personal campaign saves stay out of the repository.
- [Build the site or the Windows executable](docs/BUILD.md). The site publishes readable JavaScript, Python and JSON. The [build script](tools/build.mjs) copies the pinned third-party runtime and fonts from npm. See [third-party notices](web/NOTICE.md).
- [Past releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) · [Changelog](CHANGELOG.md) · [FAQ](FAQ.md) · [Report a bug](CONTRIBUTING.md) · [Security](SECURITY.md).

## Credits and license

An independent fan project. Solasta and its trademarks belong to Tactical Adventures. The [MIT license](LICENSE) covers the editor code. The catalogs record game identifiers and mechanics, with references to [Solasta Unfinished Business diagnostics](https://github.com/EnderWiggin/SolastaUnfinishedBusiness/tree/dad98f5b107c66760e8cb6d58ac3d0916a80c6b0/Diagnostics/OfficialBlueprints). The browser workflow was inspired by the [Graveyard Keeper 2 Save Editor](https://github.com/NetroScript/graveyard-keeper-2-savegame-editor). The crown illustration was generated for this project.
