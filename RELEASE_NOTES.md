# Solasta Save Editor v0.5.6

Experimental racial feature editing: add, remove and copy racial definitions without changing appearance. The final movement guard prevents accidental immobilization. In-game tests confirmed movement, Perception proficiency, donor import and persistence after reload and level-up. Individual racial effects remain partially tested; cached attribute modifiers and spell repertoires are not edited by this module. Keep independent backups. Windows executable is unsigned.

## Português (Brasil)

Edição racial experimental: adição, remoção e cópia de características raciais sem alterar aparência. A proteção de movimento impede imobilização acidental. Testes no jogo confirmaram movimento, Percepção, importação por doador e persistência após recarregar e subir de nível. Alguns efeitos individuais ainda não foram integralmente testados; o módulo não altera diretamente modificadores em cache nem repertórios de magia. Mantenha backups independentes. Executável Windows sem assinatura digital.

Previous version / Versão anterior: https://github.com/andersonmary13-wq/solasta-save-editor/releases/tag/v0.5.5

## Previous release notes

# Solasta Save Editor v0.5.5

Free, open-source (MIT) offline save editor for **Solasta: Crown of the Magister** (save format v12), with English and Brazilian Portuguese (`Português (Brasil)`) interface support.

## Highlights in v0.5.5

- **Quality & security hardening (preserving approved v0.5.4 functionality):** formatted all 35 Python modules with Black, resolved all 77 Ruff (`E4,E7,E9,F`) findings with independent review of functional equivalence, and confirmed zero Bandit findings in production code (runtime uses only the Python standard library, with no network access or telemetry).
- **Automated save-safety regression suite (`test_safety.py`):** 14 fixture-free public tests (8 localization/policy + 6 input/export safety) verifying GZIP header & corruption handling, the 128 MiB decompression safety limit, invalid save rejection, exclusive `"xb"` export creation, and `.original.bak` backup preservation on write errors.
- **Consolidated CI & reproducible release pipeline:** unified quality/security gating on Pull Requests and `main`, plus automated Windows x64 PyInstaller build, GUI startup smoke test, and SHA-256 verification directly from the `v0.5.5` release tag.
- **Expanded bilingual documentation:** added `SECURITY.md`, `docs/BUILD.md`, and `docs/VALIDATION.md`, and updated `README.md`, `FAQ.md`, and `TESTING.md`.

## Downloads & verification (Windows x64 / Python source)

- **Windows x64 standalone package:** download `SolastaSaveEditor-v0.5.5-Windows-x64.zip` (or download `SolastaSaveEditor.exe`, `SHA256SUMS.txt`, and `LICENSE` directly from the release assets). Python is not required to run `SolastaSaveEditor.exe`.
- **Verify SHA-256 checksum (PowerShell):**
  ```powershell
  Get-FileHash SolastaSaveEditor.exe -Algorithm SHA256
  ```
  Compare the output with `SHA256SUMS.txt`.
- **Unsigned binary / Windows SmartScreen notice:** `SolastaSaveEditor.exe` is built automatically from the public source code in this repository via GitHub Actions, and remains **digitally unsigned**. Windows Defender SmartScreen may show an unknown-publisher warning; verify that you downloaded from the official GitHub Release and check the SHA-256 hash, or run from source (`python editor.py` / `START_EDITOR.bat` / `ABRIR_EDITOR.bat` on Python 3.10+ with Tkinter).

## Important limitations & backups

- **Keep independent save backups** outside `%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves` and always export to a separate save slot.
- Automated static/security checks and startup tests are **not** an absolute guarantee of absence of vulnerabilities or gameplay bugs.
- Not all catalog items (some use experimental inferred templates), spells, feats, proficiencies, attunements, quests, DLCs, or full campaign progressions have been individually validated. See `README.md` and `docs/VALIDATION.md` for feature-by-feature boundaries.

---

## Português (Brasil) — Resumo da v0.5.5

Editor de saves local, **gratuito e de código aberto (MIT)** para **Solasta: Crown of the Magister**, produzido diretamente a partir do código-fonte público deste repositório.

- **Melhorias da v0.5.5:** padronização dos 35 módulos Python com Black, correção integral dos 77 apontamentos do Ruff sem alterar as funcionalidades aprovadas, suíte pública `test_safety.py` (14 testes públicos no total cobrindo localização, políticas, GZIP inválido, limite de descompressão de 128 MiB e preservação exclusiva de `.sav`/`.original.bak`), consolidação dos workflows do GitHub Actions e documentação completa de segurança, compilação e limites de validação.
- **Aviso sobre assinatura digital e SmartScreen:** o executável `SolastaSaveEditor.exe` (Windows x64) **não possui assinatura digital**; o Windows SmartScreen pode apresentar alerta de editor desconhecido. Baixe exclusivamente desta página oficial de Releases e confira o hash SHA-256 em `SHA256SUMS.txt` (ou execute pelo código-fonte com Python 3.10+ via `ABRIR_EDITOR.bat`).
- **Limitações e backups obrigatórios:** análises automatizadas não constituem garantia absoluta contra vulnerabilidades ou bugs tardios, e nem todos os itens do catálogo, DLCs ou campanhas foram validados individualmente. **Mantenha sempre backups independentes** dos seus saves originais fora da pasta do jogo.
