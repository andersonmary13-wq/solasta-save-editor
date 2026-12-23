# Solasta Save Editor FAQ / Perguntas frequentes

## English

### Is there a free save editor for Solasta: Crown of the Magister?
Yes. Solasta Save Editor is an independent, free, open-source (MIT) local utility that edits supported Solasta 1 `.sav` files directly. It is an experimental tool, not an official Tactical Adventures product.

### Where can I download the editor (Windows EXE or Python source)?
- **Windows x64 standalone executable (no Python required):** open [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) and download `SolastaSaveEditor-v0.5.5-Windows-x64.zip` (or download `SolastaSaveEditor.exe`, `SHA256SUMS.txt`, and `LICENSE` directly). Extract if needed and run `SolastaSaveEditor.exe`.
- **Python source code:** download the source archive from [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) or [main.zip](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip), install Python 3.10+ with Tkinter, and run `START_EDITOR.bat` (or `python editor.py`). The source archive does not include the compiled `.exe`.

### Why does Windows SmartScreen show a warning on `SolastaSaveEditor.exe`?
The executable is compiled automatically from this repository's public source code via GitHub Actions (`.github/workflows/build-windows.yml`), but it remains **digitally unsigned** (no paid Authenticode certificate). Because it is unsigned, Windows Defender SmartScreen may display an unknown-publisher prompt. Download binaries only from the official [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) page, verify the SHA-256 hash (`Get-FileHash SolastaSaveEditor.exe -Algorithm SHA256`) against `SHA256SUMS.txt`, or run directly from the Python source code (see [docs/BUILD.md](docs/BUILD.md) and [SECURITY.md](SECURITY.md)).

### Can I edit gold, character stats and inventory without mods?
Yes, supported currency, ability score, XP, faction reputation, and inventory edits work directly on `.sav` files without installing game mods. Not every catalog item, class interaction, or campaign state has been individually validated; see the [validation table](README.md#features-and-validation-status) and [docs/VALIDATION.md](docs/VALIDATION.md).

### Where are Solasta save files on Windows?
The usual location is `%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves`. Open a supported `.sav` file from the editor.

### Is it completely safe to edit my campaign?
Automated static checks (Black, Ruff, Bandit) and safety tests (`test_safety.py`) verify structural rules and prevent overwriting your source file, **not** an absolute guarantee of absence of vulnerabilities or delayed gameplay bugs. Always keep **independent backups** outside the game's save folder, export to a new `.sav` slot, and be cautious with experimental quest, spell, feat, and progression edits.

### Does it support Solasta 2 or every DLC?
No such compatibility has been established. The current parser targets save format version 12.

---

## Português (Brasil)

### O editor de saves do Solasta é gratuito e de código aberto?
Sim. O projeto é totalmente gratuito e distribuído sob a licença MIT, com código-fonte público. Trata-se de um utilitário independente e experimental feito por fã, sem vínculo oficial com a Tactical Adventures.

### Como baixar e usar o executável Windows ou o código-fonte?
- **Executável Windows x64 (não requer Python):** acesse [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) e baixe `SolastaSaveEditor-v0.5.5-Windows-x64.zip` (ou baixe `SolastaSaveEditor.exe`, `SHA256SUMS.txt` e `LICENSE` diretamente). Extraia os arquivos (se usar o ZIP), execute `SolastaSaveEditor.exe` e selecione **Português (Brasil)** no topo da janela.
- **Código-fonte em Python:** baixe o código-fonte nas [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) ou em [main.zip](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip), instale Python 3.10 ou superior com Tkinter e execute `ABRIR_EDITOR.bat` (ou `python editor.py`). O pacote de código-fonte não inclui o `.exe`.

### Por que o Windows SmartScreen pode exibir um aviso ao abrir o executável?
O `SolastaSaveEditor.exe` é produzido automaticamente pelo GitHub Actions a partir do código-fonte público deste repositório, porém **permanece sem assinatura digital** (certificado Authenticode). Por isso, o Windows SmartScreen pode exibir um alerta de editor desconhecido. Baixe o executável exclusivamente da página oficial de [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases), confira o checksum SHA-256 (`Get-FileHash SolastaSaveEditor.exe -Algorithm SHA256`) em relação ao `SHA256SUMS.txt` ou execute o projeto diretamente pelo código-fonte em Python (veja [docs/BUILD.md](docs/BUILD.md) e [SECURITY.md](SECURITY.md)).

### Posso editar ouro, atributos e inventário sem mods?
Sim, para os campos e arquivos `.sav` suportados, sem modificar a instalação do jogo. Nem todos os itens do catálogo, DLCs ou campanhas foram validados individualmente; consulte as [funcionalidades e limitações](README.md#features-and-validation-status) e [docs/VALIDATION.md](docs/VALIDATION.md).

### Onde ficam os saves do Solasta no Windows?
Normalmente em `%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves`.

### As verificações automatizadas garantem ausência total de riscos ou perda de progresso?
Não. As análises automatizadas de segurança e os testes públicos protegem contra sobrescrita do arquivo original e validam invariantes básicos, mas **não constituem garantia absoluta** de ausência de vulnerabilidades nem impedem possíveis erros tardios em missões, magias, talentos ou progressão. **Mantenha sempre backups independentes** dos seus saves fora da pasta do jogo e exporte cada teste para um novo arquivo `.sav`.

### Funciona no Solasta 2 ou em todas as DLCs?
Essa compatibilidade não foi estabelecida. O leitor atual é voltado ao formato de save versão 12 do Solasta 1.

[Main documentation / Documentação principal](README.md)
