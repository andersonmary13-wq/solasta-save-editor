# Solasta Save Editor FAQ / Perguntas frequentes

## English

### Is there a save editor for Solasta: Crown of the Magister?
Yes. This independent, open-source Python utility edits supported Solasta 1 save files locally. It is an experimental preview, not an official game tool.

### Can I edit gold, character stats and inventory without mods?
Supported currency, ability score and inventory edits are available without installing a game mod. Some item templates and advanced character edits remain experimental. See the [validation table](README.md#features-and-validation-status).

### Where can I download the editor?
[Download the source ZIP](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip), extract it and install Python 3.10+ with Tkinter. Run START_EDITOR.bat on Windows. The source distribution does not include an EXE.

### Where are Solasta save files on Windows?
The usual location is `%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves`. Open a supported .sav file from the editor.

### Is it safe to edit my campaign?
There is no guarantee. Use a separate save slot and keep independent backups. Export a new save instead of replacing your original. Quest, spell, feat and progression edits may cause delayed gameplay problems.

### Does it support Solasta 2 or every DLC?
No such compatibility has been established. The current parser targets save format version 12.

## Português (Brasil)

### Como baixar e usar o editor de saves do Solasta?
[Baixe o código-fonte](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip), extraia os arquivos, instale Python 3.10 ou superior com Tkinter e execute ABRIR_EDITOR.bat. Selecione Português (Brasil).

### Posso editar ouro, atributos e inventário sem mods?
Sim, para os campos e arquivos suportados. Consulte as [funcionalidades e limitações](README.md#features-and-validation-status).

### Onde ficam os saves?
Normalmente em `%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves`.

### Posso perder meu progresso?
Alterações experimentais podem causar problemas posteriores. Mantenha backups independentes, exporte para um novo arquivo e preserve o original.

### Funciona no Solasta 2?
A compatibilidade não foi estabelecida.

[Main documentation / Documentação principal](README.md)
