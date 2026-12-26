"""Presentation translations; never translate serialized definition names or GUIDs."""

import os
import re

LANG = os.environ.get("SOLASTA_LANG", "en")
if LANG not in ("en", "pt"):
    LANG = "en"


def set_language(lang):
    global LANG
    if lang not in ("en", "pt"):
        raise ValueError("Unsupported language")
    LANG = lang


_CLASS_NAMES_PT = {
    "Barbarian": "Bárbaro",
    "Bard": "Bardo",
    "Cleric": "Clérigo",
    "Druid": "Druida",
    "Fighter": "Guerreiro",
    "Monk": "Monge",
    "Paladin": "Paladino",
    "Ranger": "Patrulheiro",
    "Rogue": "Ladino",
    "Sorcerer": "Feiticeiro",
    "Warlock": "Bruxo",
    "Wizard": "Mago",
}


def class_label(name):
    return _CLASS_NAMES_PT.get(name, name) if LANG == "pt" else name


# Each line is a Portuguese UI message and its English equivalent. Internal IDs stay unchanged.
_PAIRS = """
Abrir save|Open save
Restaurar tela|Reset edits
Comparar saves|Compare saves
Exportar novo save + backup|Export new save + backup
Escolha um arquivo .sav.|Choose a .sav file.
Idioma|Language
Catálogo global|Global catalog
Lista nativa|Native list
O editor mantém o arquivo original.|The editor keeps your original file.
Crown of the Magister • local • sem mods • edição experimental|Crown of the Magister • local • no mods • experimental editor
O modo avançado permite editar atributos até 30. O limite natural de 40 é opcional.|Advanced mode lets you edit scores up to 30. Raising the natural cap to 40 is optional.
Personagens|Characters
Tesouro|Party wealth
Inventário|Inventory
Catálogo / itens|Item catalog
Avançado / campanha|Advanced / campaign
Modo avançado: até 30|Advanced mode: up to 30
Limite natural de 40 para todos os heróis (experimental)|Natural cap of 40 for all heroes (experimental)
Todos os atributos em 30|All ability scores to 30
Todos os atributos em 20|All ability scores to 20
Restaurar todos os PV|Restore all HP
Campo|Field
Restaurar PV|Restore HP
Força|Strength
Destreza|Dexterity
Constituição|Constitution
Inteligência|Intelligence
Sabedoria|Wisdom
Carisma|Charisma
Experiência (XP)|Experience (XP)
Platina (validada)|Platinum (observed)
Ouro (validado)|Gold (observed)
Campo 3 (oculto; somente leitura)|Field 3 (hidden; read-only)
Prata (validada)|Silver (observed)
Cobre (validado)|Copper (observed)
Você pode editar ouro, platina, prata e cobre. O campo 3 não corresponde a uma moeda visível.|You can edit gold, platinum, silver and copper. Field 3 has no visible currency.
Buscar:|Search:
Pesquisar:|Search:
Excluir / desfazer exclusão|Delete / undo deletion
Alterar quantidade|Change quantity
Preencher pilha selecionada|Fill selected stack
Herói|Hero
Local / slot|Location / slot
Item (nome interno)|Item (internal name)
Qtd.|Qty.
Limite|Limit
Edição|Edit status
Excluir remove a instância inteira. Prefira desequipar antes; itens de missão podem bloquear a campanha.|Deletion removes the entire instance. Unequip first if possible; quest items can break campaign progression.
1. Escolha o personagem  •  2. Encontre o item  •  3. Adicione o item e exporte o save|1. Choose a character  •  2. Find an item  •  3. Add it and export the save
Itens criados com um modelo genérico podem perder cargas ou efeitos especiais.|Items created from a generic template may lose charges or special effects.
Personagem:|Character:
Categoria:|Category:
Só itens disponíveis|Only available items
Item (tradução quando disponível)|Item (friendly name when available)
Categoria|Category
Disponibilidade|Availability
Selecione um item.|Select an item.
Adicionar unidades|Add units
Adicionar item novo|Add new item
Ver no inventário|View in inventory
Exportar lista técnica (opcional)|Export technical list (optional)
Itens pendentes|Pending items
Ver / remover pendentes|View / remove pending items
Exporte até 20 itens por vez.|Export up to 20 new items at a time.
Modelo experimental|Experimental template
O item pode não funcionar ou impedir que o save abra. Adicionar mesmo assim?|This item may not work or may prevent the save from loading. Add it anyway?
Remover selecionado|Remove selected
Aumentar / criar|Increase / create
Pode aumentar|Can increase
Somente consulta|Reference only
Quantidade excede o espaço nas pilhas existentes.|Quantity exceeds available stack capacity.
Quantidade preparada. Exporte um novo save para aplicar.|Quantity queued. Export a new save to apply it.
Modo avançado: eleva os limites naturais quando necessário.|Advanced mode raises natural limits when needed.
Marque o modo avançado antes de digitar valores acima de 20.|Enable advanced mode before entering values above 20.
Excluir|Delete
Alterado|Modified
Editável|Editable
Leitura|Read-only
Excluir item inteiro|Delete entire item
Somente leitura|Read-only
Esta pilha não é editável.|This stack cannot be edited.
Quantidade|Quantity
Comparação de saves|Save comparison
Salvar relatório TXT|Save TXT report
Texto|Text
Save Solasta|Solasta save
Valores inválidos|Invalid values
Confirmar exportação|Confirm export
Salvar cópia editada (escolha um novo nome)|Save edited copy (choose a new name)
Escolha um novo arquivo .sav, sem backup existente.|Choose a new .sav file without an existing backup.
O arquivo original mudou; reabra o save.|The original changed; reopen the save.
Falha na verificação em disco.|Disk verification failed.
Concluído|Done
Falha|Error
Falha ao abrir|Open failed
Erro|Error
Save lido. Nenhum arquivo foi alterado.|Save loaded. No file was modified.
Todas|All
Armas|Weapons
Armaduras e escudos|Armor and shields
Munições|Ammunition
Poções e consumíveis|Potions and consumables
Acessórios mágicos|Magic accessories
Pergaminhos|Scrolls
Receitas e manuais de criação|Crafting recipes and manuals
Ingredientes|Ingredients
Manuais e tomos|Manuals and tomes
Outros|Other
Modelo existente|Existing template
Variante experimental|Experimental variant
Exp: cópia de modelo real|Experimental: real template copy
Exp: grimório vazio|Experimental: empty spellbook
Exp: hipótese consumível|Experimental: inferred consumable
Exp: hipótese de equipamento inferido|Experimental: inferred equipment
Exp: hipótese genérica|Experimental: generic inferred template
Exp: equipamento passivo|Experimental: passive equipment
Exp: manual/tomo (hipótese)|Experimental: manual/tome (inferred)
Exp: poção de cura|Experimental: healing potion
Edição experimental — todas as alterações são aplicadas apenas ao exportar.|Experimental edits take effect when you export.
Importar definições de outro save|Import definitions from another save
Maximizar facções|Maximize reputation
Reputação|Reputation
XP / nível desejado|XP / target level
Talentos|Feats
Adicionar talento|Add feat
Remover talento|Remove feat
Adicionar todos os talentos|Add all feats
Remover todos os talentos|Remove all feats
Adicionar talentos selecionados|Add selected feats
Remover talentos selecionados|Remove selected feats
Adicionar talentos selecionados ou remover|Manage selected feats
Substituir talento pelo selecionado|Replace with selected feat
Escolher talento atual para substituir|Choose current feat to replace
Escolha uma operação de talento|Choose what to do with this feat
O personagem não possui outro talento treinado para substituir.|Character has no other trained feat to replace.
Nenhum talento disponível.|No feats available.
Todos os talentos do catálogo já estão treinados.|All catalog feats are already trained.
Nenhum dos talentos selecionados está treinado neste personagem.|None of the selected feats is trained on this character.
Talento não treinado|Feat not trained
Remoção pendente|Pending removal
Substituição pendente|Pending replacement
Catálogo permanente de talentos: IDs reais independentes dos saves carregados. RaiseShield concede proficiência com escudos e reação contra ataque à distância enquanto empunha escudo. FlawlessConcentration exige conjuração e concede vantagem em testes de concentração. Sem escolhas adicionais nesses dois talentos.|Permanent feat catalog: real IDs independent of loaded saves. RaiseShield grants shield proficiency and a reaction against ranged attacks while wielding a shield. FlawlessConcentration requires spellcasting and grants advantage on concentration checks. Neither feat has additional choices.
Catálogo permanente dos 48 talentos BaseGame de Solasta 1.5.46, independente da party. Pré-requisitos originais são informativos e não bloqueiam a edição. Selecione vários talentos ou use os comandos de adicionar/remover todos. Features, modificadores e poderes são mantidos por referências reais do jogo.|Permanent catalog of all 48 Solasta 1.5.46 BaseGame feats, independent of party composition. Original prerequisites are informational and do not block editing. Select multiple feats or use add/remove all. Features, modifiers, and powers are preserved through real game references.
Tipos de efeitos:|Effect types:
Requisitos originais de criacao (apenas informativos):|Original creation requirements (informational only):
classes compativeis:|compatible classes:
exige conjuracao|requires spellcasting
racas compativeis:|compatible races:
atributo minimo:|minimum ability score:
proficiencia de armadura:|armor proficiency:
talentos exigidos:|required feats:
familia exclusiva:|exclusive family:
nenhum registrado|none recorded
Magias|Spells
Truques|Cantrips
Proficiências armas / armaduras|Weapon / armor proficiencies
Perícias|Skills
Sintonização direta|Direct attunement
Missões / campanha|Quests / campaign
Adicionar / editar selecionado|Add / edit selected
Informar definição manual|Enter definition manually
Aprender todas as perícias|Learn all available skills
Proficiências em lote (armas e armaduras)|Bulk weapon and armor proficiencies
Restrição de armadura|Armor restriction
O nome e o GUID da proficiência não correspondem ao catálogo.|The proficiency name and GUID do not match the catalog.
Bloqueia|Blocks
Leve|Light
Média|Medium
Pesada|Heavy
Escudos|Shields
Escudo (tipo)|Shield (type)
Já consta no save. Selecione a linha para remover a concessão do editor.|Already in the save. Select the row to remove the editor grant.
Restrição de outra origem. O editor a preserva.|Restriction from another source. The editor preserves it.
Já está na fila. Use Remover da fila para cancelar.|Already queued. Use Remove from queue to cancel.
Fora do lote. Disponível por seleção individual.|Excluded from the batch. Available by individual selection.
A restrição pode impedir o uso da cota de malha e de escudos de metal mesmo com proficiência. Adicionar a seleção completa?|This restriction may prevent equipping chain mail and metal shields even with proficiency. Add the entire selection?
Sem GUID|Missing GUID
Todas as definições do lote já constam no save ou na fila.|All definitions in the batch are already in the save or queued.
Adicionar {count} de {total} definições do lote?|Add {count} of {total} definitions in the batch?
Remover as {count} concessões do editor deste save? As outras origens serão preservadas.|Remove the {count} editor grants from this save? Other sources will be preserved.
Repertório automático|Automatic spell repertoire
Mostrar registros internos de missões|Show internal quest records
Limpar sintonizações incompatíveis antigas|Clear old incompatible attunements
Opção|Option
Estado / valor|State / value
Fila de alterações avançadas|Advanced edit queue
Remover da fila|Remove from queue
Colocar em 100 as facções comerciais e políticas encontradas?|Set discovered trade and political factions to 100?
Já possui|Already has
Adicionar em lote|Add in bulk
Sintonização|Attunement
Nenhum vínculo incompatível encontrado neste personagem.|No known incompatible attunement on this character.
Limpar vínculos|Clear attunements
Valores entre -100 e 100. Não altera facções de monstros.|Values from -100 to 100. Monster factions are not changed.
Limite deste save • nível {cap}. Nas campanhas oficiais, os níveis 13 a 16 exigem jogar a campanha da expansão Palace of Ice. Crown of the Magister e Lost Valley continuam no 12.|This save goes up to level {cap}. Only Palace of Ice supports levels 13–16 in official campaigns. Crown of the Magister and Lost Valley stop at 12.
Já treinado|Already trained
Já treinada|Already trained
Importável|Importable
Importe um save com talentos treinados ou informe nome interno e GUID reais. O registro de talento pode precisar também das habilidades concedidas. Sem garantia de efeito.|Import a save containing trained feats or enter a real internal name and GUID. Feat records may require associated features; effects are not guaranteed.
Truque|Cantrip
Magia|Spell
Repertório automático prioriza a classe; classes preparadoras recebem a magia nas listas conhecida e preparada. Magias fora da classe e truques continuam experimentais.|Automatic selection prioritizes class repertoires. Preparing classes receive known and prepared entries. Off-class spells and cantrips remain experimental.
Disponível|Available
Copia a definição de proficiência real para uma nova categoria de habilidades. Paladino fornece armas e armaduras amplas; teste no jogo.|Copies a real proficiency definition into an added feature category. Paladin offers broad weapon and armor training; test in game.
Não sintonizado|Not attuned
Somente equipamentos com exigência de sintonização identificada. Não aumenta o limite global; mais de três vínculos continuam experimentais.|Only identified attunement-compatible equipment. Does not change the global limit; more than three links remain experimental.
Ativa|Active
Concluída|Completed
Falhou|Failed
Possível missão do diário|Possible journal quest
Compatibilidade interna|Internal compatibility
Tutorial|Tutorial
Cenário / evento interno|Internal scenario / event
Registro não classificado|Unclassified record
Filtro por nomes internos (não confirmação do diário). Alterar estado não executa scripts, recompensas nem eventos. Marque Mostrar registros internos para ver todos.|Heuristic internal-name filter, not verified against the journal. Changing a state does not run scripts, rewards or events. Show internal records to see everything.
Nenhuma opção disponível|No option available
Confirmar|Confirm
Na fila|Queued
Na fila (repertório)|Queued (repertoire)
Definição pendente com GUID diferente; remova a anterior primeiro.|Queued definition has a different GUID; remove the previous entry first.
Item incompatível com sintonização|Item is incompatible with attunement
Alteração pendente atualizada.|Pending edit updated.
Alteração avançada preparada; exporte uma cópia.|Advanced edit queued; export a copy.
Sintonizar|Attune
Remover sintonização|Remove attunement
Risco de campanha|Campaign risk
Alterar o registro não executa a lógica da missão. Continuar?|Changing the record does not execute quest logic. Continue?
Alterar missão|Edit quest
Alterar resultado de uma etapa|Edit step outcome
Etapa|Step
Resultado bruto|Raw outcome
Informe o valor interno (sem interpretação garantida)|Enter internal value (interpretation not guaranteed)
Nenhum repertório de classe adequado; para escolha manual, desmarque Repertório automático.|No suitable class repertoire; disable automatic selection to choose manually.
Repertório de destino|Target repertoire
Como registrar a magia|How to register the spell
Conhecida|Known
Preparada|Prepared
Conhecida e preparada|Known and prepared
truque conhecido|known cantrip
conhecida|known
preparada|prepared
Definições|Definitions
Disponível para talentos, magias e proficiências.|Available for feats, spells and proficiencies.
Nome interno|Internal name
Nome exato da definição|Exact definition name
GUID real de 32 caracteres hexadecimais|Real 32-character hexadecimal GUID
Truque?|Cantrip?
É um truque de nível zero?|Is this a level-zero cantrip?
Religião|Religion
Atuação|Performance
Atletismo|Athletics
Medicina|Medicine
História|History
Intuição|Insight
Investigação|Investigation
Adestrar animais|Animal Handling
Percepção|Perception
Sobrevivência|Survival
Acrobacia|Acrobatics
Furtividade|Stealth
Arcanismo|Arcana
Natureza|Nature
Persuasão|Persuasion
Enganação|Deception
Intimidação|Intimidation
Prestidigitação|Sleight of Hand
Paladino — armaduras e escudos|Paladin — armor and shields
Druida — armaduras e escudos|Druid — armor and shields
Paladino — armas|Paladin — weapons
Clérigo — armaduras e escudos|Cleric — armor and shields
Clérigo — armas|Cleric — weapons
Elfo — treinamento em armas|Elf — weapon training
Mago — armas|Wizard — weapons
Patrulheiro — armaduras e escudos|Ranger — armor and shields
Patrulheiro — armas|Ranger — weapons
Antiquários|Antiquarians
Igreja de Einar|Church of Einar
Círculo de Danantar|Circle of Danantar
Principado|Principality of Masgarth
Saqueadores|Scavengers
Torre do Conhecimento|Tower of Knowledge
Mochila|Backpack
Equipado|Equipped
Repertórios / espaços de magia|Spellcasting repertoires / slots
Idiomas aprendidos diretamente|Languages learned directly
Magias selecionadas|Selected spells
Proficiências selecionadas|Selected proficiencies
Adicionar|Add
Remover|Remove
Aprender|Learn
Remover completamente|Remove completely
Remover concessões do editor|Remove editor grants
Perícias selecionadas|Selected skills
Idiomas selecionados|Selected languages
Repertórios|Repertoires
Repertório ausente ou ambíguo. Confira a fila.|Missing or ambiguous repertoire. Check the queue.
A característica de conjuração já existe sem um repertório correspondente.|A casting feature already exists without a matching repertoire.
Racial features|Racial features
Características raciais|Racial features
Progressão de conjuração|Spellcasting progression
Classe para progressão de espaços|Class for slot progression
Proficiências|Proficiencies
Idiomas|Languages
Disponível para talentos, magias, proficiências, perícias e idiomas.|Available for feats, spells, proficiencies, skills and languages.
Remover idiomas|Remove languages
Repertório para remover|Repertoire to remove
Remover proficiências concedidas pelo editor|Remove editor-granted proficiencies
Aprender todos os idiomas|Learn all languages
Remover todos os idiomas|Remove all languages
Nenhuma classe serializada para vincular a progressão de magia.|No serialized class is available to link spell progression.
Este repertório não usa um perfil de conjuração gerenciado pelo editor.|This repertoire does not use an editor-managed spellcasting profile.
Remover proficiências|Remove proficiencies
Aprender idiomas|Learn languages
Nenhum idioma aprendido ou pendente.|No languages learned or pending.
Nenhum talento está treinado ou pendente.|No feats are trained or pending.
GUID|GUID
Concedida pelo editor|Granted by editor
Outra origem|Other source
Disponível|Available
Aprendido|Learned
Aprendida|Learned
Já treinada|Already trained
Slots|Slots
descanso longo|long rest
espaços|slots
sem espaços neste nível|no slots at this level
repertório existente|existing repertoire
progressão completa|full progression
adicionar a uma classe do personagem|add to a character class
Definição oculta, não implementada ou interna|Hidden, unimplemented, or internal definition
O lote usa o catálogo inteiro, mesmo com filtro. A remoção afeta apenas concessões do editor.|The batch uses the entire catalog, even when filtered. Removal only affects editor grants.
Catálogo permanente das 18 perícias oficiais. Pré-requisitos de criação não bloqueiam as operações.|Permanent catalog of all 18 official skills. Character-creation prerequisites do not block operations.
Somente equipamentos com exigência de sintonização identificada. Não aumenta o limite global; mais de três vínculos continuam experimentais.|Only equipment with an identified attunement requirement. Does not raise the global limit; more than three links remain experimental.
Catálogo permanente de 15 idiomas. Aprendizado direto serializado em TrainedLanguagesCount; remoção não altera outras proficiências nem fontes raciais.|Permanent catalog of 15 languages. Direct learning is serialized in TrainedLanguagesCount; removal does not change other proficiencies or racial sources.
Filtro por nomes internos (não confirmação do diário). Alterar estado não executa scripts, recompensas nem eventos. Marque Mostrar registros internos para ver todos.|Internal-name filter (not verified against the journal). Changing a state does not run scripts, rewards, or events. Enable Show internal records to see all.
Valores entre -100 e 100. Não altera facções de monstros.|Values from -100 to 100. Monster factions are not changed.
Nível fora dos limites deste save.|Level outside the limits of this save.
Catálogo permanente dos 48 talentos BaseGame de Solasta 1.5.46, independente da party. Pré-requisitos originais são informativos e não bloqueiam a edição. Selecione vários talentos ou use os comandos de adicionar/remover todos. Features, modificadores e poderes são mantidos por referências reais do jogo.|Permanent catalog of all 48 Solasta 1.5.46 BaseGame feats, independent of party composition. Original prerequisites are informational and do not block editing. Select multiple feats or use add/remove all. Features, modifiers, and powers use real game references.
"""
TRANSLATIONS = dict(line.split("|", 1) for line in _PAIRS.strip().splitlines())
TRANSLATIONS.update(
    {
        "XP permite subir de nível no jogo. Exporte a cura de heróis vivos e as mudanças de atributos separadamente.\nO modo avançado preserva os bônus de manuais. Equipamentos podem mudar o valor exibido no jogo.": "XP lets you level up in the game. Export healing for living heroes separately from ability changes.\nAdvanced mode keeps bonuses from manuals. Equipment can change the score shown in the game.",
        "\n\nNovo save e backup. Teste no jogo.": "\n\nNew save and backup. Test in game.",
        "\nNenhum save exportado. A fila foi preservada.": "\nNo save exported. The queue was preserved.",
        " - Editado": " - Edited",
    }
)
# For dynamic messages only, translate distinctive phrases, never internal names.
_FRAGMENTS = {
    ": Ativa": ": Active",
    ": Concluída": ": Completed",
    ": Falhou": ": Failed",
    " / Lista nativa": " / Native list",
    " / Catálogo global": " / Global catalog",
    ": aprender idioma ": ": learn language ",
    ": remover idioma ": ": remove language ",
    ": lote racial (": ": racial traits (",
    ": substituir talento ": ": replace feat ",
    ": remover todos os talentos conhecidos": ": remove all known feats",
    ": adicionar todos os ": ": add all ",
    " talentos do catálogo": " feats in the catalog",
    " talentos selecionados": " selected feats",
    ": adicionar talento ": ": add feat ",
    ": remover talento ": ": remove feat ",
    " / repertório racial": " / racial repertoire",
    ": registrar progressão ": ": link spell progression to ",
    ": remover ": ": remove ",
    " / truque conhecido (": " / known cantrip (",
    " / conhecida (": " / known (",
    " / preparada (": " / prepared (",
    "Na fila: sintonizar ": "Queued: attune ",
    "Na fila: dessintonizar ": "Queued: unattune ",
    " · inicial": " · starter",
    " dependências": " dependencies",
    "Item adicionado: ": "Item added: ",
    "Item removido: ": "Item removed: ",
    "Local: ": "Location: ",
    " heróis  |  ": " heroes  |  ",
    " | PV ": " | HP ",
    "Nível ": "Level ",
    "Limite de edição: ": "Edit limit: ",
    "Itens pendentes: ": "Pending items: ",
    " itens": " items",
    " no personagem. Espaço para mais ": " on character. Room for ",
    " nas pilhas atuais.": " more in existing stacks.",
    ": pode criar 1 unidade na mochila (": ": can create 1 unit in backpack (",
    "). Exporte uma cópia e teste no jogo.": "). Export a copy and test in game.",
    ": já pertence ao personagem. Nenhuma pilha editável com espaço livre.": ": already owned. No editable stack with free capacity.",
    ": o personagem não possui este item. Sem modelo compatível para criar nesta versão.": ": not owned. No compatible creation template in this version.",
    "Quantas unidades deseja acrescentar? (1 a ": "How many units to add? (1 to ",
    ". Exporte novo save para aplicar.": ". Export a new save to apply.",
    ": informe um número inteiro.": ": enter an integer.",
    " fora do intervalo 1–": " outside range 1–",
    " Marque “Modo avançado”.": " Enable advanced mode.",
    ": valor ": ": value ",
    "Não suportado: ": "Unsupported: ",
    ": excluir a instância e toda a pilha? Itens equipados ou de missão podem ter referências externas.": ": delete the entire instance and stack? Equipped or quest items may have external references.",
    " — 1 a ": " — 1 to ",
    ": restaurar PV": ": restore HP",
    ": limite de ": ": limit of ",
    ": adicionar ": ": add ",
    ": remover proficiência ": ": remove proficiency ",
    ": remover repertório ": ": remove repertoire ",
    ": remover magia ": ": remove spell ",
    "Excluir item ": "Delete item ",
    "\n... mais ": "\n... and ",
    " alterações": " edits",
    "Save exportado e relido.": "Save exported and re-read.",
    "Teste no jogo.": "Test in game.",
    "Exportado: ": "Exported: ",
    "no grupo": "in party",
    "referência externa": "external reference",
    "\nSem GUID: ": "\nMissing GUID: ",
    ": todas as ": ": all ",
    " definições disponíveis já foram aprendidas ou estão na fila.": " available definitions are already learned or queued.",
    " definições disponíveis?": " available definitions?",
    " novas definições na fila.": " new definitions queued.",
    ": todos os idiomas do catálogo já foram aprendidos ou estão na fila.": ": all catalog languages are already learned or queued.",
    ": aprender todos os ": ": learn all ",
    " idiomas disponíveis?": " available languages?",
    " idiomas aprendidos diretamente?": " directly learned languages?",
    "Nenhum idioma aprendido ou pendente.": "No languages are learned or pending.",
    "Nenhuma proficiência concedida pelo editor para remover.": "No editor-granted proficiency to remove.",
    " concessões diretas do editor? Outras fontes serão preservadas.": " direct editor grants? Other sources will be preserved.",
    ": todos os talentos do catálogo já estão treinados.": ": all catalog feats are already trained.",
    " é uma definição interna/auxiliar e não pode ser aprendida diretamente.": " is an internal/helper definition and cannot be learned directly.",
    " não está conhecida nem preparada neste personagem.": " is not known or prepared on this character.",
    " não está treinado neste personagem.": " is not trained on this character.",
    "nada acrescentado.": "nothing was added.",
    " vínculos de objetos identificados como incompatíveis? Os itens não serão excluídos. Itens desconhecidos não serão alterados.": " attunements on known incompatible items? Items will not be deleted. Unknown items are not changed.",
    ": limpar vínculo de ": ": clear attunement on ",
    "/18 definições de perícias conhecidas. O botão inclui todas as disponíveis, não inventa GUIDs. Importe outros saves para completar.": "/18 known skill definitions. The button adds all available definitions, without inventing GUIDs. Import other saves to complete the list.",
    "Sintonizado: ": "Attuned: ",
    "Na fila: ": "Queued: ",
    "Pendente: ": "Pending: ",
    " — já está na fila.": " — already queued.",
    " — já possui; nada acrescentado.": " — already owned; nothing added.",
    " — já está no repertório.": " — is already in the repertoire.",
    " — já está no repertório racial.": " — is already in the racial repertoire.",
    ": outra fonte foi preservada; remova-a pela origem correspondente.": ": another source was preserved; remove it from its original source.",
    ": reputação ": ": reputation ",
    ": XP para nível ": ": XP for level ",
    ": talento ": ": feat ",
    ": perícia ": ": skill ",
    " (registro)": " (record)",
    " (definição manual)": " (manual definition)",
    ": sintonizar ": ": attune ",
    ": dessintonizar ": ": unattune ",
    "Remover ": "Remove ",
    "Moeda ": "Currency ",
    "PV atuais: ": "Current HP: ",
    "Herói adicionado/removido: ": "Hero added/removed: ",
    "Inventário não comparável: ": "Inventory not comparable: ",
    "Bytes diferentes (descompactados): ": "Different uncompressed bytes: ",
    "Tamanho descompactado: ": "Uncompressed size: ",
    " bytes; offsets não comparáveis diretamente.": " bytes; offsets cannot be compared directly.",
    "Comparação semântica parcial; não abrange todos os estados, missões ou objetos do mundo.": "Partial semantic comparison; does not cover all states, quests or world objects.",
    "Novo save e backup.": "New save and backup.",
    "Criar uma cópia e um backup?": "Create a copy and a backup?",
    "Nenhum save exportado. A fila foi preservada.": "No save exported. The queue was preserved.",
}
# Diagnostics shown by the existing binary editor.
_DIAGNOSTICS = """
Alteração fora dos campos autorizados.|Edit outside authorized fields.
Atributo duplicado ou inválido|Duplicate or invalid attribute
Atributo truncado|Truncated attribute
Backup já existe. Escolha outro nome.|Backup already exists. Choose another name.
Bloco esperado: |Expected block: 
Cabeçalho truncado|Truncated header
Campo ausente ou ambíguo: |Missing or ambiguous field: 
Campo não editável ou valor inválido.|Field not editable or invalid value.
Campo truncado|Truncated field
Contagem de atributos inválida.|Invalid attribute count.
Escolha outro arquivo .sav.|Choose another .sav file.
Escolha um nome válido, sem caracteres proibidos ou espaços nas extremidades.|Choose a valid name without prohibited characters or leading/trailing spaces.
Estrutura de atributos incompatível.|Incompatible attribute structure.
Estrutura de modificadores não suportada.|Unsupported modifier structure.
Falha ao redimensionar cabeçalho.|Header resizing failed.
Falha ao reler PV|HP reread failed
Falha ao reler atributos.|Attribute reread failed.
Falha ao reler limites de atributos.|Attribute limit reread failed.
Falha ao reler moeda|Currency reread failed
Falha ao reler nome.|Name reread failed.
Falha ao reler quantidade|Quantity reread failed
Falha ao reler tesouro.|Party wealth reread failed.
Falha ao validar nome.|Name validation failed.
Falha de recompressão.|Recompression failed.
Formato monetário incompatível.|Incompatible currency format.
Grupo de campanha não identificado univocamente.|Campaign party not uniquely identified.
Herói inválido|Invalid hero
Inventário não suportado|Unsupported inventory
Item não identificado|Unidentified item
Lista de heróis inconsistente.|Inconsistent hero list.
Lista de modificadores inconsistente.|Inconsistent modifier list.
Modificador racial não suportado.|Unsupported ancestry modifier.
Modificador permanente não suportado.|Unsupported permanent modifier.
Moeda inválida|Invalid currency
Moeda inválida (0 a 1.000.000).|Invalid currency (0 to 1,000,000).
Nome de atributo inválido|Invalid attribute name
Nome deve ter entre 1 e 127 bytes UTF-8 (formato de texto suportado).|Name must contain 1 to 127 UTF-8 bytes (supported text format).
Nome reservado pelo Windows.|Windows reserved name.
Não é um save GZIP.|Not a GZIP save.
O destino já existe. Escolha outro.|Destination already exists. Choose another.
O original mudou após a abertura. Reabra o arquivo.|Original changed after opening. Reopen the file.
Ouro em conflito.|Conflicting gold values.
Personagem inconsciente/morto ou PV inválidos.|Unconscious/dead character or invalid HP.
Personagem não é herói suportado.|Character is not a supported hero.
Pilha não editável ou quantidade acima do limite.|Stack not editable or quantity above limit.
Quantidade de personagens não suportada.|Unsupported number of characters.
Registro de moeda inválido.|Invalid currency record.
Restaure PV em uma edição separada de atributos.|Restore HP in a separate export from ability edits.
Save excede limite de segurança.|Save exceeds safety size limit.
Tamanho inválido: |Invalid size: 
Tesouro inconsistente.|Inconsistent party wealth.
Texto de formato não suportado|Unsupported text format
Texto inválido|Invalid text
Valor fora do intervalo permitido.|Value outside allowed range.
Valor inteiro inválido.|Invalid integer value.
Valor-base fora dos limites após considerar os bônus raciais.|Base value outside limits after ancestry bonuses.
Valor-base fora dos limites após considerar os bônus permanentes.|Base value outside limits after permanent bonuses.
Versão de save não homologada (esperada: 12).|Unsupported save version (expected: 12).
XP fora dos limites do save.|XP outside save limits.
Ancestral inválido|Invalid parent
Contagem inválida|Invalid count
Count inválido|Invalid count
Definição existente com GUID diferente|Existing definition has a different GUID
Estado inválido|Invalid state
GUID inválido|Invalid GUID
Item não removido|Item not removed
Lista de definições incompatível|Incompatible definition list
Mapa de facções inválido|Invalid faction map
Não reduz níveis já adquiridos|Does not reduce levels already earned
Outcomes inválidos|Invalid outcomes
Releitura inválida|Invalid reread
Reputação divergente|Reputation mismatch
Reputação fora de -100 a 100|Reputation outside -100 to 100
Slot não encontrado|Slot not found
Tipo de magia inválido|Invalid spell type
Atributos divergentes|Attribute mismatch
Dados divergentes|Data mismatch
Estrutura especial|Special structure
Herói divergente|Hero mismatch
ID ou modelo original inválido|Invalid ID or original template
Inserção inválida|Invalid insertion
Inventário divergente|Inventory mismatch
Item não possui modelo simples compatível neste save.|No compatible simple template for item in this save.
Nome longo|Long name
Personagem inválido|Invalid character
Mochila cheia. Libere um espaço no jogo.|Backpack full. Free a slot in game.
Não foi encontrado um par de IDs livres após 4096 tentativas. Nenhum save exportado.|No free ID pair found after 4096 attempts. No save exported.
"""
_FRAGMENTS.update(
    dict(line.split("|", 1) for line in _DIAGNOSTICS.strip().splitlines())
)


# Exact names are converted at the presentation boundary, never in save fields.
def tr(value):
    if LANG == "pt" or not isinstance(value, str):
        return value
    if value in TRANSLATIONS:
        return TRANSLATIONS[value]
    # Single pass prevents cascading replacements.
    return _PATTERN.sub(lambda m: _FRAGMENTS[m.group(0)], value)


def display_internal(name):
    name = name.replace("_", " ")
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    name = re.sub(r"(?<=[A-Za-z])(?=\+\d)", " ", name)
    return " ".join(name.split())


_RACIAL_NOTES = {
    "Character-creation selection pool; no direct player feature.": (
        "Escolha na criação do personagem. Não concede um traço por si só.",
        "Choose during character creation. This choice alone grants no trait.",
    ),
    "Internal ancestry choice without a mapped direct effect.": (
        "Escolha de ancestralidade sem efeito direto identificado.",
        "Ancestry choice with no known direct effect.",
    ),
    "Explicit ancestry choice with mapped breath power; do not add in bulk.": (
        "Escolha o sopro desta ancestralidade individualmente.",
        "Select this ancestry’s breath weapon separately.",
    ),
    "Internal selection set; resolve the choice in character creation.": (
        "Faça esta escolha na criação do personagem.",
        "Make this choice during character creation.",
    ),
    "Contains unresolved character-creation choices; use individual child features.": (
        "Selecione cada opção de criação separadamente.",
        "Select each character creation option separately.",
    ),
    "Direct feature reference; dependencies/effects may still require in-game validation.": (
        "Este traço pode depender de outras escolhas. Confira o efeito no jogo.",
        "This trait may depend on other choices. Check its effect in the game.",
    ),
    "Observed save reference; not classified in the permanent catalog.": (
        "Traço encontrado no save e ausente do catálogo.",
        "Found in this save but missing from the catalog.",
    ),
}


def racial_note(note):
    return _RACIAL_NOTES[note][LANG == "en"] if note in _RACIAL_NOTES else note


def risk_warning():
    if LANG == "pt":
        return "Algumas alterações podem travar a campanha mais adiante. Guarde o original e jogue em uma cópia."
    return "Some edits can have delayed effects and block campaign progress. Keep the original and play on a copy."


def tr_values(values):
    return tuple(tr(x) for x in values)


def tr_filetypes(values):
    return [(tr(label), pattern) for label, pattern in values]


TRANSLATIONS.update(
    {
        "Antiquaristas": "Antiquarians",
        "Principado de Masgarth": "Principality of Masgarth",
        "Catadores": "Scavengers",
        "—": "—",
        "Campo": "Field",
    }
)
# Phrase translation for compound labels; omit short ambiguous words and internal identifiers.
_FRAGMENTS.update(
    {
        k: v
        for k, v in TRANSLATIONS.items()
        if len(k) >= 8
        and any(c in k for c in (" ", "ã", "ç", "é", "ó", "í", "ê", "ú", "á"))
    }
)


_EFFECT_LABELS = {
    "AbilityCheckAffinity": ("Testes de atributo", "Ability checks"),
    "ActionAffinity": ("Ações", "Actions"),
    "AdditionalDamage": ("Dano adicional", "Extra damage"),
    "Ancestry": ("Ancestralidade", "Ancestry"),
    "AttackModifier": ("Modificador de ataque", "Attack modifier"),
    "AttributeModifier": ("Modificador de atributo", "Ability modifier"),
    "CampAffinity": ("Acampamento", "Camping"),
    "CastSpell": ("Conjuração", "Spellcasting"),
    "CombatAffinity": ("Combate", "Combat"),
    "ConditionAffinity": ("Condições", "Conditions"),
    "CraftingAffinity": ("Fabricação", "Crafting"),
    "DamageAffinity": ("Resistências e dano", "Damage and resistances"),
    "DeathSavingThrowAffinity": ("Testes contra a morte", "Death saving throws"),
    "DieRollModifier": ("Modificador de rolagem", "Roll modifier"),
    "EquipmentAffinity": ("Equipamento", "Equipment"),
    "FeatureSet": ("Conjunto de características", "Feature set"),
    "HealingModifier": ("Modificador de cura", "Healing modifier"),
    "MagicAffinity": ("Magia", "Magic"),
    "MoveMode": ("Modo de movimento", "Movement mode"),
    "MoveThroughEnemyModifier": ("Passagem por inimigos", "Moving through enemies"),
    "MovementAffinity": ("Movimento", "Movement"),
    "ObservedFeature": ("Característica do save", "Saved feature"),
    "PointPool": ("Pontos para distribuir", "Points to spend"),
    "Power": ("Poder", "Power"),
    "Proficiency": ("Proficiência", "Proficiency"),
    "SavingThrowAffinity": ("Testes de resistência", "Saving throws"),
    "Sense": ("Sentidos", "Senses"),
    "TerrainTypeAffinity": ("Terreno", "Terrain"),
}
_PT_NAMES = {
    "Abyssal": "Abissal",
    "Common": "Comum",
    "Draconic": "Dracônico",
    "Druidic": "Druídico",
    "Dwarvish": "Anão",
    "Elvish": "Élfico",
    "Giant": "Gigante",
    "Gnomish": "Gnômico",
    "Goblin": "Goblin",
    "Halfling": "Halfling",
    "Infernal": "Infernal",
    "Orc": "Orc",
    "Spy Code": "Código de espiões",
    "Terran": "Terran",
    "Tirmarian": "Tirmariano",
    "Dwarf": "Anão",
    "HalfElf": "Meio-elfo",
    "Human": "Humano",
    "Strength": "Força",
    "Dexterity": "Destreza",
    "Constitution": "Constituição",
    "Intelligence": "Inteligência",
    "Wisdom": "Sabedoria",
    "Charisma": "Carisma",
    "LightArmorCategory": "armaduras leves",
    "MediumArmorCategory": "armaduras médias",
    "HeavyArmorCategory": "armaduras pesadas",
    "BaseGame": "Jogo base",
    "ObservedSave": "Save",
    "InnerStrength": "Inner Strength",
    "LostValley": "Lost Valley",
    "PalaceOfIce": "Palace of Ice",
}


def language_source(name):
    # Queued actions retain one source language when the UI language changes.
    return _PT_NAMES.get(name, name)


for _verb, _action in (("aprender", "learn"), ("remover", "remove")):
    for _language in (
        "Abyssal",
        "Common",
        "Draconic",
        "Druidic",
        "Dwarvish",
        "Elvish",
        "Giant",
        "Gnomish",
        "Goblin",
        "Halfling",
        "Infernal",
        "Orc",
        "Spy Code",
        "Terran",
        "Tirmarian",
    ):
        _FRAGMENTS[f": {_verb} idioma {language_source(_language)}"] = (
            f": {_action} language {_language}"
        )

_PATTERN = re.compile(
    "|".join(re.escape(k) for k in sorted(_FRAGMENTS, key=len, reverse=True))
)


def display_name(key):
    if LANG == "pt":
        return _PT_NAMES.get(key, class_label(key))
    return {
        "HalfElf": "Half-Elf",
        "LightArmorCategory": "light armor",
        "MediumArmorCategory": "medium armor",
        "HeavyArmorCategory": "heavy armor",
        "ObservedSave": "Save",
    }.get(key, display_internal(key))


def effect_label(name):
    value = name.removeprefix("FeatureDefinition")
    return (
        _EFFECT_LABELS[value][LANG == "en"]
        if value in _EFFECT_LABELS
        else display_internal(value)
    )


def feat_description(data):
    """Render prerequisites in the selected language, including after a language switch."""
    en = LANG == "en"
    r = data["prerequisites"]
    parts = [", ".join(map(effect_label, data["feature_types"]))]

    def add(label, value):
        parts.append(label[en] + " " + value)

    if r["must_cast_spells"]:
        parts.append("Requires spellcasting" if en else "Exige conjuração")
    if r["minimal_ability_score"]:
        score = r["minimal_ability_score"]
        parts.append(f'{display_name(score["name"])} {score["value"]}+')
    if r["armor_proficiency"]:
        add(
            ("Proficiência em", "Proficiency with"),
            display_name(r["armor_proficiency"]["category"]),
        )
    for key, label in (
        ("compatible_classes", ("Classes ·", "Classes ·")),
        ("compatible_races", ("Raças ·", "Races ·")),
        ("known_feats", ("Exige", "Requires")),
    ):
        if r[key]:
            add(label, ", ".join(map(display_name, r[key])))
    if r["family_tag"]:
        add(("Família exclusiva ·", "Exclusive group ·"), r["family_tag"])
    return "  |  ".join(filter(None, parts))


def feature_warning(kind):
    en = (
        "Changing reputation may affect later events.",
        "Custom adventures can reach 16 without DLC. Playtests stop at 12. Level up in the game.",
        "Some feats can only raise an ability score to 20.",
        "Some repertoires hide cantrips on the action bar.",
        "If your Strength is too low, armor can slow you down.",
        "Duplicate proficiency does not grant expertise.",
        "More than three attunements may have no effect.",
        "Skipping quest stages may block progress or rewards.",
        "Removing all racial movement traits can immobilize the character.",
        "The character sheet hides Abyssal.",
        "Adding a subclass repertoire before choosing a subclass can block level-up.",
    )
    pt = (
        "Alterar a reputação pode afetar eventos futuros.",
        "Aventuras personalizadas podem chegar ao nível 16 sem DLC. O modo de teste vai até 12. Evolua no jogo.",
        "Alguns talentos só aumentam o atributo até 20.",
        "Alguns repertórios ocultam truques na barra.",
        "Se faltar Força, a armadura pode reduzir seu movimento.",
        "Repetir a mesma proficiência não concede especialização.",
        "Mais de três sintonizações podem não ter efeito.",
        "Pular etapas pode bloquear missões ou recompensas.",
        "Remover todos os modos de movimento raciais pode imobilizar o personagem.",
        "A ficha do jogo oculta Abissal.",
        "Se o personagem ainda não tem subclasse, um repertório de subclasse pode travar a evolução.",
    )
    return (en if LANG == "en" else pt)[kind]
