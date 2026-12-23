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


# Each line is a Portuguese UI message and its English equivalent. Internal IDs stay unchanged.
_PAIRS = """
Abrir save|Open save
Restaurar tela|Reset edits
Comparar saves|Compare saves
Exportar novo save + backup|Export new save + backup
Selecione um save .sav.|Select a .sav file.
O original nunca será sobrescrito.|The original is never overwritten.
Crown of the Magister • local • sem mods • edição experimental|Crown of the Magister • local • no mods • experimental editor
Atributos até 30 confirmados. Novas operações experimentais: teste em cópia.|Ability scores up to 30 observed in game. Advanced edits are experimental; use a copy.
Personagens|Characters
Tesouro|Party wealth
Inventário|Inventory
Catálogo / itens|Item catalog
Avançado / campanha|Advanced / campaign
Modo avançado: até 30|Advanced mode: up to 30
Limite natural 40 (experimental; todos os heróis)|Natural cap 40 (experimental; all heroes)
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
Ouro, platina, prata e cobre confirmados pelo jogador. Campo 3 permanece bloqueado: não há moeda correspondente visível.|Gold, platinum, silver and copper observed in game. Field 3 remains read-only: no corresponding visible currency identified.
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
Catálogo integral: itens sem modelo real usam hipótese genérica. Cargas e efeitos especiais não garantidos. Teste em cópias.|Full discovered catalog: items without a real template use experimental models. Charges and special effects are not guaranteed. Use copies.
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
O tipo e as propriedades podem não corresponder ao item real. Pode não funcionar ou impedir o carregamento. Adicionar mesmo assim?|The type and properties may not match the real item. It may fail or prevent loading. Add anyway?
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
Exp: hipótese consumível|Experimental: inferred consumable
Exp: hipótese genérica|Experimental: generic inferred template
Exp: equipamento passivo|Experimental: passive equipment
Exp: manual/tomo (hipótese)|Experimental: manual/tome (inferred)
Exp: poção de cura|Experimental: healing potion
Edição experimental — todas as alterações são aplicadas apenas ao exportar.|Experimental editing — changes are applied only on export.
Importar definições de outro save|Import definitions from another save
Maximizar facções|Maximize factions
Reputação|Reputation
XP / nível desejado|XP / target level
Talentos|Feats
Magias|Spells
Proficiências armas / armaduras|Weapon / armor proficiencies
Perícias|Skills
Sintonização direta|Direct attunement
Missões / campanha|Quests / campaign
Adicionar / editar selecionado|Add / edit selected
Informar definição manual|Enter definition manually
Aprender todas as perícias|Learn all available skills
Adicionar todas as proficiências em armas e armaduras|Add all weapon and armor proficiencies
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
Define o XP necessário; suba os níveis pelo jogo para que habilidades e escolhas sejam concedidas corretamente. Campanha base: até 12.|Sets required XP; level up in game to receive features and choices correctly. Base campaign: up to level 12.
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
"""
TRANSLATIONS = dict(line.split("|", 1) for line in _PAIRS.strip().splitlines())
TRANSLATIONS.update(
    {
        "XP não altera nível diretamente. PV: apenas cura de heróis vivos; altere atributos e cure em exportações separadas.\nModo avançado aumenta o limite natural sem apagar aumentos dos manuais. Equipamentos podem alterar o valor efetivo.": "XP does not directly change level. HP restoration is for living heroes; edit abilities and heal in separate exports.\nAdvanced mode raises natural limits without removing manual bonuses. Equipment can alter effective values.",
        "\n\nNovo save e backup. Teste no jogo.": "\n\nNew save and backup. Test in game.",
        "\nNenhum save exportado. A fila foi preservada.": "\nNo save exported. The queue was preserved.",
        " - Editado": " - Edited",
    }
)
# For dynamic messages only, translate distinctive phrases, never internal names.
_FRAGMENTS = {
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
    " vínculos de objetos identificados como incompatíveis? Os itens não serão excluídos. Itens desconhecidos não serão alterados.": " attunements on known incompatible items? Items will not be deleted. Unknown items are not changed.",
    ": limpar vínculo de ": ": clear attunement on ",
    "/18 definições de perícias conhecidas. O botão inclui todas as disponíveis, não inventa GUIDs. Importe outros saves para completar.": "/18 known skill definitions. The button adds all available definitions, without inventing GUIDs. Import other saves to complete the list.",
    "Sintonizado: ": "Attuned: ",
    "Na fila: ": "Queued: ",
    "Pendente: ": "Pending: ",
    " — já está na fila.": " — already queued.",
    " — já possui; nada acrescentado.": " — already owned; nothing added.",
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


_PATTERN = re.compile(
    "|".join(re.escape(k) for k in sorted(_FRAGMENTS, key=len, reverse=True))
)


def display_internal(name):
    name = name.replace("_", " ")
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    name = re.sub(r"(?<=[A-Za-z])(?=\+\d)", " ", name)
    return " ".join(name.split())


def risk_warning():
    if LANG == "pt":
        return "RECURSOS EXPERIMENTAIS: testes limitados não garantem segurança futura. Missões, magias, perícias, talentos, proficiências, sintonização e recursos de classe podem causar bugs mais adiante, inclusive bloquear a campanha. Mantenha backups separados e teste em outro slot."
    return "EXPERIMENTAL FEATURES: limited tests do not guarantee future safety. Quest, spell, skill, feat, proficiency, attunement and class-specific edits may cause delayed bugs or block campaign progression. Keep separate backups and test in another slot."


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
_PATTERN = re.compile(
    "|".join(re.escape(k) for k in sorted(_FRAGMENTS, key=len, reverse=True))
)


def feature_warning(kind):
    en = (
        "Observed in game; not tested throughout the campaign.",
        "Partial: XP editing does not grant levels or class choices directly.",
        "Experimental: feat effects and later level-up interactions are unverified.",
        "Partial: an off-class spell appeared in a repertoire; casting and later progression are not fully tested.",
        "Partial: proficiency edits observed; class progression and all equipment combinations unverified.",
        "Partial: trained skills observed; not all skill definitions are available or tested.",
        "Experimental: more than three effective attunements are not proven.",
        "High risk: delayed quest locks, missed rewards or broken events are possible.",
        "Experimental: tested in-game for movement, proficiencies and persistence after leveling up. Retain a valid movement feature. Some individual racial effects remain partially tested or untested.",
    )
    pt = (
        "Observado no jogo; não testado em toda a campanha.",
        "Parcial: editar XP não concede níveis ou escolhas de classe diretamente.",
        "Experimental: efeitos dos talentos e progressão posterior não validados.",
        "Parcial: magia de outra classe apareceu no repertório; conjuração e progressão não foram testadas integralmente.",
        "Parcial: proficiências observadas; progressão e todas as combinações de equipamento não validadas.",
        "Parcial: perícias treinadas observadas; nem todas as definições estão disponíveis ou testadas.",
        "Experimental: mais de três sintonizações efetivas não comprovadas.",
        "Alto risco: possíveis bloqueios posteriores, recompensas perdidas ou eventos quebrados.",
        "Experimental: edição racial validada no jogo quanto a movimento, proficiências e persistência após subir de nível. Mantenha uma característica válida de movimento. Alguns efeitos raciais individuais ainda não foram integralmente testados.",
    )
    return (en if LANG == "en" else pt)[kind]
