# Solasta Save Editor FAQ / Perguntas frequentes

[English](#english) · [Português (Brasil)](#português-brasil)

## English

### Which version should I use?

The [browser editor](https://andersonmary13-wq.github.io/solasta-save-editor/) runs on your device. Your browser loads the app and Pyodide, then a Web Worker processes your save. The editor sends no save data or telemetry. Download the edited copy before closing or reloading the page.

For offline use on Windows x64, get `SolastaSaveEditor.exe` or the Windows ZIP from [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases). You can also [download the source](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip) and run `python editor.py` or `START_EDITOR.bat` with Python 3.10 or newer and Tkinter. The source archive contains code and catalogs. The Windows download includes the executable.

Both versions are free under the MIT license. This independent fan project edits supported format 12 saves from **Solasta: Crown of the Magister** without a game mod. Compatibility with Solasta 2, every DLC and modded campaigns remains unverified.

### Where do I put the edited save?

On Windows, paste this path into File Explorer.

```text
%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves
```

Give the copy a new name. If the browser saved it to Downloads, copy the new `.sav` into the folder above. In Solasta, use **Load Game** and select the new slot. Keep your original and a separate backup outside the game folder.

The desktop editor writes a copy of the source beside the export as `.original.bak`. If either destination already exists, pick another name. To restore a backup, copy it to a new filename ending in `.sav`.

### Why does Windows show an unknown publisher?

The executable is unsigned. Compare the result of `Get-FileHash .\SolastaSaveEditor.exe -Algorithm SHA256` with `SHA256SUMS.txt` from the same release. If they differ, stop and get a fresh copy. See [Security](SECURITY.md) and [Build instructions](docs/BUILD.md).

### Can I edit gold, attributes, equipment and reputation?

Yes. Check the result in Solasta after saving and reloading. An item can still require proficiency, attunement, a minimum ability score or room in the backpack. The catalog lists 700 item definitions. Some rely on inferred templates and have yet to be tried in the game.

Advanced edits let you enter ability scores up to 30. The optional natural cap of 40 leaves room for later increases through play. A feat can still have its own limit.

### Why does the XP selector stop at 12?

The editor reads the limits stored in your save. Crown of the Magister and Lost Valley stop at 12. Palace of Ice supports level 16. Custom adventures can also reach 16 without that expansion, while Dungeon Maker playtests stop at 12. Setting XP leaves level-up choices to the game. Rest and complete the level-up there.

### Why can’t I reach Level Up after a long rest?

One character’s recovery list can push the whole party’s buttons off screen. Use the editor to remove some of the extra powers that recharge on rest. [See the screenshot and instructions](docs/VALIDATION.md#long-rest-complete).

### Why is a spell on my character sheet missing from Cast Spell?

Several repertoires can share the same tab title. The game gives the upper row of **Cast Spell** to the last repertoire. With four repertoires on a level 16 rogue, the menu showed 15 of 36 choices. All 36 appeared in exploration when added to a single Bard repertoire. That option uses Charisma and one shared pool of slots. Combat also separates actions and bonus actions.

Check spell preparation, available slots and components. Wizards need spellbook entries. Warlocks recover pact slots on a short rest and Mystic Arcanum uses on a long rest. See [the test results](docs/VALIDATION.md).

### Can an edit block a later level-up or quest?

Yes. A full spell list can leave too few choices at level-up. A borrowed repertoire can also lose newly chosen spells. Review the warnings, try **Plan next-level choices** when available, and check the result after leveling up. Changing quest status can skip scripts and rewards. Keep your original until you have checked the next relevant event.

## Português (Brasil)

### Qual versão devo usar?

O [editor no navegador](https://andersonmary13-wq.github.io/solasta-save-editor/) carrega o aplicativo e o Pyodide. Um Web Worker processa o save no seu dispositivo. O editor não envia o save nem coleta telemetria. Baixe a cópia editada antes de fechar ou recarregar a página.

Para usar o editor sem internet no Windows x64, baixe `SolastaSaveEditor.exe` ou o ZIP para Windows em [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases). Outra opção é [baixar o código-fonte](https://github.com/andersonmary13-wq/solasta-save-editor/archive/refs/heads/main.zip), instalar Python 3.10 ou superior com Tkinter e executar `ABRIR_EDITOR.bat` ou `python editor.py`. Selecione **Português (Brasil)** no topo da janela.

As duas versões são gratuitas e usam a licença MIT. O projeto é independente e edita saves compatíveis de **Solasta: Crown of the Magister** no formato 12, sem instalar mods. A compatibilidade com Solasta 2, todas as DLCs e campanhas com mods ainda não foi confirmada.

### Onde coloco o save editado?

No Windows, cole este caminho no Explorador de Arquivos.

```text
%USERPROFILE%\AppData\LocalLow\Tactical Adventures\Solasta\Saves
```

Escolha outro nome para a cópia. Se o navegador a salvou em Downloads, copie o novo `.sav` para a pasta acima. No jogo, abra **Load Game** e selecione a cópia. Guarde o original e um backup separado fora da pasta do jogo.

O editor para desktop cria um backup do original com a extensão `.original.bak` ao lado da cópia editada. Se algum desses nomes já existir, escolha outro. Para restaurar o backup, faça uma cópia dele com um nome novo e a extensão `.sav`.

### Por que o Windows mostra um aviso de editor desconhecido?

O executável não tem assinatura digital. Compare o resultado de `Get-FileHash .\SolastaSaveEditor.exe -Algorithm SHA256` com o arquivo `SHA256SUMS.txt` da mesma versão. Se houver diferença, descarte o arquivo e baixe outra cópia. Consulte as [orientações de segurança](SECURITY.md) e as [instruções de compilação](docs/BUILD.md).

### Posso editar ouro, atributos, equipamentos e reputação?

Sim. Salve e recarregue a partida no jogo para conferir o resultado. Um item ainda pode exigir proficiência, sintonização, um atributo mínimo ou espaço na mochila. O catálogo tem 700 definições de itens. Alguns usam modelos inferidos e ainda precisam de teste no jogo.

A edição avançada aceita atributos até 30. O limite natural opcional de 40 permite aumentos posteriores durante o jogo. Cada talento ainda pode ter seu próprio limite.

### Por que o seletor de XP para no nível 12?

O editor lê os limites do save. Crown of the Magister e Lost Valley vão até o nível 12. Palace of Ice vai até o 16. Aventuras personalizadas também podem chegar ao 16 sem essa expansão. O modo de teste do Dungeon Maker vai até o 12. Depois de ajustar o XP, descanse e conclua a evolução no jogo.

### Por que não consigo clicar em Level Up após um descanso longo?

A lista de recuperação de um personagem pode empurrar os botões de todo o grupo para fora da tela. Use o editor para retirar algumas das habilidades extras que recarregam ao descansar. [Veja a captura e as instruções](docs/VALIDATION.md#long-rest-complete).

### Por que a magia aparece na ficha e some em Cast Spell?

Vários repertórios podem ter abas com o mesmo título. O jogo reserva a fileira de cima de **Cast Spell** para o último repertório. Com quatro repertórios em um ladino de nível 16, o menu mostrou 15 das 36 opções. Ao reunir as mesmas magias num único repertório de Bardo, as 36 apareceram durante a exploração. Elas passaram a usar Carisma e a mesma reserva de espaços. Em combate, o jogo também separa as ações principais das ações bônus.

Confira o preparo, os espaços e os componentes. O mago precisa das inscrições no grimório. O bruxo recupera os espaços de pacto no descanso curto e os usos de Arcano Místico no descanso longo. Veja os [resultados dos testes](docs/VALIDATION.md).

### Uma edição pode travar a evolução ou uma missão?

Sim. Uma lista completa pode deixar poucas opções ao subir de nível. Em um repertório concedido pelo editor, o jogo também pode descartar as novas escolhas. Leia os avisos e, quando disponível, use **Antecipar escolhas do próximo nível**. Confira as magias depois de evoluir. Alterar o estado de uma missão pode pular eventos e recompensas. Guarde o original até conferir a próxima etapa.

[Main documentation / Documentação principal](README.md)
