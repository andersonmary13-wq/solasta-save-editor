# Solasta Save Editor v1.0.0

[Open the web editor](https://andersonmary13-wq.github.io/solasta-save-editor/) · [Download the source](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/tags/v1.0.0.zip) · [See the test results](https://github.com/andersonmary13-wq/solasta-save-editor/actions)

You can now edit a Solasta campaign save in your browser. Open the file, choose a character and download a copy with a new name. Your save stays on your device. The Windows app is still available below and creates a backup when you export.

## What changed since 0.5.5

- Choose from 11 spellcasting profiles and 32 additional subclass lists. Add individual spells, cantrips or whole lists. Remove a repertoire added by the editor without losing a native one.
- Pick individual feats, skills, languages and racial traits. Armor proficiency grants now work with the game’s equipment checks.
- Set XP targets through level 16 when your campaign supports them. The game still handles level-up.
- Switch between English and Brazilian Portuguese. The editor warns you about changes that can affect later levels, quest progress or the spells you see in Cast Spell.

## Which file should I download?

**Windows x64** — Download `SolastaSaveEditor-v1.0.0-Windows-x64.zip`, extract it and open `SolastaSaveEditor.exe`. The executable is unsigned. To check your download, compare the output of `Get-FileHash .\SolastaSaveEditor.exe -Algorithm SHA256` with `SHA256SUMS.txt`.

**Source code** — Use the source ZIP or tarball below. The [build guide](https://github.com/andersonmary13-wq/solasta-save-editor/blob/v1.0.0/docs/BUILD.md) explains how to run either version.

**Keep the original.** In our four-repertoire test, the character sheet showed 36 spells and cantrips, while Cast Spell showed 15. Quest edits may affect events much later. Read the [in-game findings](https://github.com/andersonmary13-wq/solasta-save-editor/blob/v1.0.0/docs/VALIDATION.md) before editing a long campaign.

## Português do Brasil

[Abra o editor web](https://andersonmary13-wq.github.io/solasta-save-editor/) e escolha **PT-BR**. O arquivo fica no seu computador. Depois de editar, clique em **Baixar cópia** e mova o novo save para a pasta do jogo.

Para usar no Windows, baixe o ZIP para x64, extraia os arquivos e abra `SolastaSaveEditor.exe`. A versão de computador também cria um backup. O código-fonte está disponível nos arquivos **Source code**.

A versão 1.0.0 inclui os 11 repertórios, corrige as proficiências de armadura e mostra as opções de XP até o nível 16 em campanhas compatíveis. Guarde o save original. Misturar repertórios pode ocultar magias no menu de conjuração.

[Earlier versions / Versões anteriores](https://github.com/andersonmary13-wq/solasta-save-editor/releases)
