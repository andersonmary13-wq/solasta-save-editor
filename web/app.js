// Game data stays in memory in this tab. Only the language preference persists.
const repo = "https://github.com/andersonmary13-wq/solasta-save-editor";
const folder =
  "%USERPROFILE%\\AppData\\LocalLow\\Tactical Adventures\\Solasta\\Saves";
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) =>
  Array.from(root.querySelectorAll(selector));
const content = $("#content"),
  sheet = $("#sheet"),
  fileInput = $("#file");
let language = navigator.language.startsWith("pt") ? "pt" : "en";
try {
  language =
    localStorage.getItem("solasta-language") === "pt"
      ? "pt"
      : localStorage.getItem("solasta-language") === "en"
        ? "en"
        : language;
} catch {}
const t = (en, pt) => (language === "pt" ? pt : en);
const esc = (text) =>
  String(text ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[c],
  );
const readable = (id) =>
  String(id ?? "")
    .replace(/_/g, " ")
    .replace(/([a-z])([A-Z])/g, "$1 $2");
const tally = (n, en, pt) =>
  n + " " + (n === 1 ? t(en, pt) : t(en + "s", pt + "s"));
const number = (n) =>
  Number(n).toLocaleString(language === "pt" ? "pt-BR" : "en");
const icons = {
  folder: "M3 19V5h6l3 3h9v3M3 19l3-8h16l-3 8Z",
  book: "M12 6c-3-2-6-3-10-2v15c4-1 7 0 10 2 3-2 6-3 10-2V4c-4-1-7 0-10 2v15",
  down: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  copy: "M9 9h12v12H9zM5 16H3V3h13v2",
  git: "M9 21v-4c-3 1-4-1-5-2m11 6v-4q0-1-1-2c5-.5 7-3 7-6 0-2-1-3-2-4l-.1-3-4 1a13 13 0 0 0-6 0L5 2v3C4 6 3 7 3 9c0 3 2 5.5 7 6q-1 1-1 2",
  shield: "M12 2 3 6v5c0 5 5 9 9 11 4-2 9-6 9-11V6Z M8 12l3 3 5-6",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3",
  undo: "M9 14 3 8l6-6M3 8h11a7 7 0 1 1 0 14h-3",
  x: "M6 6l12 12M6 18 18 6",
  file: "M5 3h9l5 5v13H5ZM14 3v6h5M9 13h6M9 17h5",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM9 9a3 3 0 1 1 4.5 2.6Q12 12 12 14M12 17h.01",
};
const icon = (key) =>
  `<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="${icons[key]}"/></svg>`;
const button = (action, text, css = "", glyph = "", extra = "") =>
  `<button type="button" data-action="${action}" class="${css}" ${extra}>${glyph ? icon(glyph) : ""}${esc(text)}</button>`;
const opt = (value, name, selected) =>
  `<option value="${esc(value)}" ${String(value) === String(selected) ? "selected" : ""}>${esc(name)}</option>`;
const dropdown = (key, label, options, css = "") =>
  `<label class="${css}">${label}<select name="${key}" id="${key}">${options}</select></label>`;
const numeric = (id, label, value, min, max) =>
  `<label>${esc(label)}<input id="${id}" name="${id}" type="number" inputmode="numeric" required value="${value}" min="${min}" max="${max}"></label>`;
const check = (id, label, checked = false) =>
  `<label class="check"><input id="${id}" type="checkbox" name="${id}" ${checked ? "checked" : ""}>${label}</label>`;
const tip = (text) => `<div class="note"><p>${esc(text)}</p></div>`;
const panel = (title, html) =>
  `<section class="panel"><h2>${esc(title)}</h2>${html}</section>`;
const applyButton = () =>
  `<button type="submit" class="primary">${t("Apply changes", "Aplicar alterações")}</button>`;
const selected = new Set();
const sessions = new Map();
let focusId = 0,
  ids = 0,
  serial = 0,
  worker,
  pending,
  busy = false,
  timer,
  nextFocus;
const active = () => sessions.get(focusId);
const hero = () => active().state.heroes[active().index];
const catalog = () => active().catalogs;
const label = (id) => active()?.labels[id]?.name || readable(id);
const hasChanges = () =>
  selected.size ||
  draftFields().length ||
  Array.from(sessions.values()).some((s) => s.state.dirty);

// Controls outside forms are usually filters. Only stack sizes also edit the file.
function draftFields(except) {
  return $$("form input, form select, [data-guid] input", content).filter(
    (field) => {
      if (except?.contains(field) || ["level", "advanced"].includes(field.id))
        return false;
      if (field.type === "checkbox")
        return field.checked !== field.defaultChecked;
      if (field.tagName === "SELECT")
        return (
          field.selectedIndex !==
          Math.max(
            0,
            Array.from(field.options).findIndex((o) => o.defaultSelected),
          )
        );
      return field.validity.badInput || field.value !== field.defaultValue;
    },
  );
}

function guardDraft(proceed) {
  if (!selected.size && !draftFields().length) return proceed();
  modal(
    t("Unapplied changes", "Alterações pendentes"),
    "<p>" +
      t(
        "Cancel to go back and apply your changes. If you discard them, they won’t be in the download.",
        "Cancele para voltar e aplicar as alterações. Se descartá-las, elas ficarão fora da cópia.",
      ) +
      "</p>",
    t("Discard changes", "Descartar alterações"),
    () => {
      render();
      proceed();
    },
  );
}

function notify(message, persistent = false) {
  clearTimeout(timer);
  $("#notice").textContent = message;
  if (!persistent)
    timer = setTimeout(() => {
      $("#notice").textContent = "";
    }, 3700);
}
function modal(title, html, confirm, action) {
  sheet.innerHTML = `<form><h2 id="dialog-title">${esc(title)}</h2>${html}<div class="controls">
    ${button("cancel", confirm ? t("Cancel", "Cancelar") : t("Close", "Fechar"))}
    ${confirm ? `<button type="submit" class="primary">${esc(confirm)}</button>` : ""}</div></form>`;
  sheet.querySelector("form").onsubmit = (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    sheet.close();
    action?.(data);
  };
  sheet.showModal();
}
function confirmAction(text, proceed, label = t("Continue", "Continuar")) {
  modal(
    t("Review changes", "Confira as alterações"),
    `<p>${esc(text)}</p>`,
    label,
    proceed,
  );
}
function report(error) {
  const detail = String(error.message || error);
  const msg =
    detail === "runtime"
      ? t(
          "The editor couldn't start. Check your connection and try again.",
          "O editor não iniciou. Confira a conexão e tente de novo.",
        )
      : detail;
  modal(
    t("Couldn’t finish this step", "Não foi possível concluir"),
    `<p>${esc(msg)}</p>`,
  );
}
function createWorker() {
  const instance = new Worker(new URL("./worker.js", import.meta.url), {
    type: "module",
  });
  instance.onmessage = ({ data }) => {
    if (pending?.serial !== data.serial) return;
    if ("checkpoint" in data)
      sessions.get(pending.id).checkpoint = data.checkpoint;
    if (data.error) pending.reject(new Error(data.error));
    else pending.resolve(data.result);
    pending = null;
  };
  instance.onerror = () => {
    const error = new Error(
      sessions.size
        ? t(
            "The editor stopped. Your last applied changes are still in this tab. Try again. Undo history has been cleared.",
            "O editor parou. As alterações aplicadas continuam nesta aba. Tente novamente. O histórico de desfazer foi limpo.",
          )
        : "runtime",
    );
    for (const s of sessions.values()) {
      s.recover = true;
      s.state.undo = 0;
    }
    const undo = $('[data-action="undo"]');
    if (undo) undo.disabled = true;
    if (pending) pending.reject(error);
    else report(error);
    pending = null;
    instance.terminate();
    worker = null;
  };
  return instance;
}
async function call(id, method, value, bytes) {
  const s = sessions.get(id);
  if (s?.recover && method !== "close") {
    const result = await send(id, "open", null, s.original.slice(0));
    s.state = s.checkpoint
      ? await send(id, "restore", null, s.checkpoint.slice(0))
      : result.state;
    s.recover = false;
  }
  return send(id, method, value, bytes);
}
function send(id, method, value, bytes) {
  worker ??= createWorker();
  return new Promise((resolve, reject) => {
    pending = { resolve, reject, id, serial: ++serial };
    worker.postMessage(
      { id, method, language, value, bytes, serial },
      bytes ? [bytes] : [],
    );
  });
}
async function task(
  fn,
  progress = t("Applying changes…", "Aplicando alterações…"),
) {
  if (busy) return;
  busy = true;
  document.body.classList.add("busy");
  content.setAttribute("aria-busy", "true");
  content.inert = true;
  const progressTimer = setTimeout(() => notify(progress, true), 180);
  try {
    const message = await fn();
    notify(message || "");
  } catch (err) {
    notify("");
    report(err);
  } finally {
    clearTimeout(progressTimer);
    busy = false;
    document.body.classList.remove("busy");
    content.removeAttribute("aria-busy");
    content.inert = false;
    if (nextFocus && !sheet.open) nextFocus.focus({ preventScroll: true });
    nextFocus = null;
  }
}
async function openFiles(files) {
  await task(
    async () => {
      const rejected = [];
      for (const file of files) {
        if (sessions.size >= 5) {
          rejected.push(
            t(
              "Close a save before opening more than five.",
              "Feche um save antes de abrir mais de cinco.",
            ),
          );
          break;
        }
        if (
          !/\.sav$/i.test(file.name) ||
          file.size > 128 * 1024 * 1024 ||
          !file.size
        ) {
          rejected.push(file.name);
          continue;
        }
        const id = ++ids;
        try {
          const original = await file.arrayBuffer();
          const data = await call(id, "open", null, original.slice(0));
          sessions.set(id, {
            ...data,
            id,
            filename: file.name,
            index: 0,
            tab: "stats",
            original,
          });
          focusId = id;
        } catch (err) {
          if (err.message === "runtime") throw err;
          rejected.push(file.name + " — " + err.message);
        }
      }
      render();
      if (rejected.length)
        modal(
          t("Check these files", "Confira estes arquivos"),
          `<p>${t(
            "Choose a Solasta campaign save (.sav) up to 128 MB. Character files and Solasta II saves aren’t supported.",
            "Use um save de campanha do Solasta (.sav) de até 128 MB. Fichas avulsas e saves de Solasta II não são compatíveis.",
          )}</p>
       <p>${rejected.map(esc).join("<br>")}</p>`,
        );
    },
    t(
      "Opening your save locally. The first load may take a moment…",
      "Abrindo o save no navegador. A primeira vez pode demorar um pouco…",
    ),
  );
}
function change(value, method = "apply", submitted) {
  const s = active();
  // Applying a form must not erase values typed in another form on the same page.
  const remaining = submitted ? draftFields(submitted) : [];
  task(async () => {
    const y = window.scrollY;
    const state = await call(s.id, method, { hero: s.index, ...value });
    s.state = state;
    render();
    for (const field of remaining) {
      const guid = field.closest("[data-guid]")?.dataset.guid;
      const next = guid
        ? $$("[data-guid] input", content).find(
            (el) => el.closest("[data-guid]").dataset.guid === guid,
          )
        : document.getElementById(field.id);
      if (!next) continue;
      if (field.type === "checkbox") next.checked = field.checked;
      else next.value = field.value;
    }
    if (remaining.some((f) => f.id === "xpValue"))
      $("#level").value = xpTarget(hero(), $("#xpValue").valueAsNumber);
    if (remaining.some((f) => f.form?.id === "abilities")) {
      $("#advanced").checked = remaining.some(
        (f) =>
          f.form?.id === "abilities" &&
          f.form.querySelector("#advanced").checked,
      );
      $("#advanced").dispatchEvent(new Event("change", { bubbles: true }));
    }
    window.scrollTo(0, y);
    return method === "apply"
      ? t(
          "Applied in this tab. Download a copy to keep it.",
          "Alteração aplicada nesta aba. Baixe uma cópia para guardar.",
        )
      : t("Working copy updated.", "Cópia de trabalho atualizada.");
  });
}
function download() {
  const s = active();
  const initial =
    s.filename.slice(0, -4).slice(0, 70) + t(" - Edited", " - Editado");
  modal(
    t("Download a copy", "Baixar uma cópia"),
    `<p>${t(
      "Keep the original until you’ve loaded the new save in Solasta. Move the download to your Saves folder.",
      "Guarde o original até abrir a cópia no Solasta. Mova o arquivo baixado para a pasta Saves.",
    )}</p>
    <label>${t("New save name (without .sav)", "Nome da cópia (sem .sav)")}<input name="filename" required maxlength="127" autocomplete="off" spellcheck="false" value="${esc(initial)}"></label>`,
    t("Download .sav", "Baixar .sav"),
    (data) =>
      task(
        async () => {
          const name = data.get("filename").trim();
          if (
            [s.state.name, s.filename.slice(0, -4)].some(
              (n) => n.toLowerCase() === name.toLowerCase(),
            )
          ) {
            throw new Error(
              t(
                "Choose a different name to keep the original.",
                "Escolha outro nome para preservar o original.",
              ),
            );
          }
          const bytes = await call(s.id, "export", name);
          const a = document.createElement("a");
          const url = URL.createObjectURL(
            new Blob([bytes], { type: "application/octet-stream" }),
          );
          a.href = url;
          a.download = name + ".sav";
          document.body.append(a);
          a.click();
          a.remove();
          setTimeout(() => URL.revokeObjectURL(url), 60000);
          // A click cannot tell us whether the browser actually saved the file.
          return t(
            "Download started. Check your Downloads folder.",
            "Download iniciado. Confira a pasta Downloads.",
          );
        },
        t("Checking the new save…", "Conferindo o novo save…"),
      ),
  );
}
function rail() {
  document.documentElement.lang = t("en", "pt-BR");
  $("#skip").textContent = t("Skip to editor", "Ir para o editor");
  const nav = $("#workspace");
  nav.classList.toggle("empty", !sessions.size);
  nav.setAttribute("aria-label", t("Saves", "Saves abertos"));
  nav.innerHTML =
    button(
      "home",
      t("Open saves", "Abrir saves"),
      "rail-link",
      "folder",
      !focusId ? 'aria-current="page"' : "",
    ) +
    `<div class="count">${t("Open files", "Arquivos abertos")}<strong>${sessions.size}</strong></div>` +
    Array.from(sessions.values())
      .map(
        (s) => `<div class="session">
      <button data-action="session" data-id="${s.id}" class="rail-link" title="${esc(s.filename)}" ${focusId === s.id ? 'aria-current="page"' : ""}>
        ${icon("file")}<span>${s.state.dirty ? "• " : ""}${esc(s.filename)}</span></button>
      <button class="plain" data-action="close" data-id="${s.id}" aria-label="${t("Close", "Fechar")} ${esc(s.filename)}">${icon("x")}</button></div>`,
      )
      .join("");
  const help = t("How to use", "Como usar"),
    source = t("Source code", "Código-fonte"),
    win = t("Windows app", "Versão Windows");
  $("#links").innerHTML =
    `<button class="rail-link" data-action="guide" aria-label="${help}" title="${help}">${icon("help")}<span>${help}</span></button>
    <a class="rail-link" href="${repo}/releases/latest" aria-label="${win}" title="${win}" target="_blank" rel="noopener">${icon("down")}<span>${win}</span></a>
    <a class="rail-link" href="${repo}" aria-label="${source}" title="${source}" target="_blank" rel="noopener">${icon("git")}<span>${source}</span></a>
    <div class="languages">${["en", "pt"].map((id) => button(id, id === "pt" ? "PT-BR" : "EN", "", "", `aria-pressed="${language === id}" aria-label="${id === "en" ? "English" : "Português do Brasil"}"`)).join("")}</div>
    <small class="version">v1.0.0 · ${t("Unofficial", "Não oficial")}</small>`;
}
function home() {
  return `<header class="heading"><div><h1>${t("Save files", "Saves de campanha")}</h1>
    <p translate="no">Solasta: Crown of the Magister</p></div>
    <div class="home-actions">
      <a class="coffee-link" href="https://www.buymeacoffee.com/andersonmada" target="_blank" rel="noopener noreferrer"
        aria-label="${t("Buy me a coffee (opens in a new tab)", "Me pague um café (abre em nova aba)")}">
        <img src="./buy-me-a-coffee.png" alt="Buy Me a Coffee" width="217" height="60" />
      </a>
      <a class="btn" href="${repo}/releases/latest/download/SolastaSaveEditor.exe">${icon("down")}${t("Download for Windows", "Baixar para Windows")}</a>
    </div></header>
    <section class="landscape" id="drop">
      <h2 class="display">${t("Open a save", "Abrir um save")}</h2>
      <p>${t("Drop your .sav files here or choose them from your computer.", "Arraste seus arquivos .sav para cá ou escolha no computador.")}</p>
      ${button("browse", t("Choose files", "Escolher arquivos"), "primary", "folder")}
      <small>${icon("lock")}${t("Your files stay in this browser.", "Seus arquivos ficam neste navegador.")}</small>
    </section>
    <section class="location"><h2>${icon("folder")}${t("Save folder on Windows", "Pasta de saves no Windows")}</h2>
    <div class="path"><code translate="no">${folder}</code>${button("copy", t("Copy path", "Copiar caminho"), "", "copy")}</div></section>
    <section class="note"><h2>${icon("shield")}${t("Keep your original save", "Guarde o save original")}</h2>
    <p>${t(
      "The browser downloads a separate copy. Move it to the folder above and load it in the game before you continue your campaign.",
      "O navegador baixa uma cópia. Mova o arquivo para a pasta acima e abra a cópia no jogo antes de seguir com a campanha.",
    )}</p></section>`;
}

const sections = () => ({
  stats: t("Character", "Personagem"),
  inventory: t("Inventory", "Inventário"),
  magic: t("Spells", "Magias"),
  feats: t("Feats", "Talentos"),
  skills: t("Skills", "Perícias"),
  proficiencies: t("Proficiencies", "Proficiências"),
  racial: t("Racial traits", "Traços raciais"),
  languages: t("Languages", "Idiomas"),
  campaign: t("Campaign", "Campanha"),
});
const classes = {
  Barbarian: "Bárbaro",
  Bard: "Bardo",
  Cleric: "Clérigo",
  Druid: "Druida",
  Fighter: "Guerreiro",
  Monk: "Monge",
  Paladin: "Paladino",
  Ranger: "Patrulheiro",
  Rogue: "Ladino",
  Sorcerer: "Feiticeiro",
  Warlock: "Bruxo",
  Wizard: "Mago",
  MartialSpellblade: "Lâmina arcana",
  RoguishShadowCaster: "Conjurador das sombras",
  TraditionLight: "Tradição da luz",
};
const classLabel = (key) => t(readable(key), classes[key] || readable(key));
const level = (n) => t("Level ", "Nível ") + n;
function xpTarget(h, value) {
  const n = catalog().xp.findIndex(
    (xp, index) => index >= h.level && index <= h.level_cap && xp === value,
  );
  return n < 0 ? "" : String(n);
}
function stats(h) {
  const expanded = Object.values(h.abilities).some((n) => n > 20);
  const target = xpTarget(h, h.xp);
  const levels = catalog()
    .xp.map((xp, n) =>
      n >= h.level && n <= h.level_cap
        ? opt(n, level(n) + " · " + number(xp) + " XP", target)
        : "",
    )
    .join("");
  return (
    `<div class="line"><h2>${esc(h.name)}</h2><div class="row-hp">
    <strong>${h.hp} / ${h.max_hp} ${t("HP", "PV")}</strong>
    ${button("heal", t("Heal", "Curar"), "", "", h.hp <= 0 || h.hp >= h.max_hp ? "disabled" : "")}</div></div>` +
    panel(
      t("Ability scores", "Atributos"),
      `<form id="abilities"><div class="grid">
      ${catalog()
        .abilities.map((k) =>
          numeric(
            k,
            label(k),
            h.abilities[k],
            1,
            Math.max(h.abilities[k], expanded ? 30 : 20),
          ),
        )
        .join("")}</div>
      <div class="controls">${check("advanced", t("Allow scores up to 30", "Permitir valores até 30"), expanded)}
      ${check("cap40", t("Raise the natural limit to 40", "Elevar o limite natural para 40"))}</div>
      <p>${t("The higher limit leaves room for bonuses. Direct edits stop at 30.", "O limite maior abre espaço para bônus. A edição direta vai até 30.")}</p>
      <div class="controls">${applyButton()}</div></form>`,
    ) +
    panel(
      t("Experience", "Experiência"),
      `<p id="xp-limit"><strong>${t("Save limits", "Limites deste save")}</strong> · ${level(h.level_cap)} · ${number(h.xp_max)} XP</p>
      <form id="xp" class="controls">
      ${numeric("xpValue", "XP", h.xp, h.xp_min, h.xp_max)}
      ${dropdown("level", t("XP for level", "XP para o nível"), opt("", t("Choose level…", "Escolha o nível…"), target) + levels)}
      ${applyButton()}</form>
      <p>${t(
        "Level up in the game. The base campaign and Lost Valley stop at 12. Palace of Ice and some custom campaigns go up to 16.",
        "Evolua no jogo. A campanha base e Lost Valley vão até o nível 12. Palace of Ice e algumas campanhas personalizadas vão até o 16.",
      )}</p>`,
    )
  );
}
function inventory(h) {
  const options = catalog()
    .items.map((id) => `<option value="${esc(id)}">${esc(label(id))}</option>`)
    .join("");
  const rows = h.items
    .map(
      (item, i) => `<div class="row" data-guid="${esc(item.guid)}">
    <div class="grow"><strong>${esc(label(item.name))}</strong><br>
    <small>${esc(item.name)} · ${item.area === "Equipped" ? t("Equipped", "Equipado") : t("Backpack", "Mochila")}
    ${item.owner ? " · " + esc(item.owner) : ""}</small></div>
    <div class="controls">
    ${item.editable && item.max > 1 ? numeric("qty" + i, t("Quantity", "Quantidade"), item.qty, 1, item.max) + button("quantity", t("Set", "Aplicar")) : `<strong>× ${item.qty}</strong>`}
    ${item.attunable || item.attuned ? button("attune", item.attuned ? t("Unattune", "Desvincular") : t("Attune", "Sintonizar")) : ""}
    ${button("remove_item", t("Remove", "Remover"), "danger")}</div></div>`,
    )
    .join("");
  return (
    panel(
      t("Add to backpack", "Adicionar à mochila"),
      `<form id="add_item" class="controls">
    <label class="grow">${t("Search by name or game ID", "Buscar por nome ou código do jogo")}
      <input list="item-list" id="item-name" name="item" autocomplete="off" required placeholder="${t("Try Chain Mail…", "Ex. Cota de malha…")}">
    </label><datalist id="item-list">${options}</datalist>
    <button type="submit" class="primary">${t("Add item", "Adicionar item")}</button></form>
    <small>${t("Some items require DLC. More than three attunements may have no effect.", "Alguns itens exigem DLC. Mais de três sintonizações podem não ter efeito.")}</small>`,
    ) +
    panel(
      t("Carried items", "Itens do personagem"),
      rows || t("No items found.", "Nenhum item encontrado."),
    )
  );
}
function campaign(s) {
  const money = ["Platinum", "Gold", "", "Silver", "Copper"];
  const pt = ["Platina", "Ouro", "", "Prata", "Cobre"];
  const factions = Object.entries(s.factions)
    .map(
      (
        [k, v],
        i,
      ) => `<form class="row" data-kind="reputation" data-key="${esc(k)}">
    <span class="grow">${esc(label(k))}</span>${numeric("rep" + i, t("Reputation", "Reputação"), v, -100, 100)}${applyButton()}</form>`,
    )
    .join("");
  const quests = Object.entries(s.quests)
    .map(
      ([k, v], i) => `<form class="row" data-kind="quest" data-key="${esc(k)}">
    <span class="grow">${esc(label(k))}</span>${dropdown(
      "quest" + i,
      t("Status", "Estado"),
      opt("Active", t("Active", "Ativa"), v) +
        opt("Completed", t("Completed", "Concluída"), v) +
        opt("Failed", t("Failed", "Fracassada"), v),
    )}${applyButton()}</form>`,
    )
    .join("");
  return (
    panel(
      t("Party funds", "Dinheiro do grupo"),
      `<form id="coins"><div class="grid">
    ${[0, 1, 3, 4].map((i) => numeric("coin" + i, t(money[i], pt[i]), s.coins[i], 0, 1000000)).join("")}</div>${applyButton()}</form>`,
    ) +
    panel(
      t("Factions", "Facções"),
      factions
        ? tip(
            t(
              "Reputation can change future events.",
              "A reputação pode afetar eventos futuros.",
            ),
          ) + factions
        : t(
            "No editable factions in this save.",
            "Este save não tem facções editáveis.",
          ),
    ) +
    panel(
      t("Quest journal", "Diário de missões"),
      quests
        ? tip(
            t(
              "Skipping stages may block quests or rewards. Keep a separate save.",
              "Pular etapas pode bloquear missões ou recompensas. Guarde um save separado.",
            ),
          ) + quests
        : t(
            "No editable quests in this save.",
            "Este save não tem missões editáveis.",
          ),
    )
  );
}
function selectionBox(isMagic) {
  return `<div class="controls">
    <label class="grow">${t("Search", "Buscar")}<input type="search" name="search" autocomplete="off" id="search" placeholder="${t("Name or game ID…", "Nome ou código do jogo…")}"></label>
    ${dropdown("filter", t("Show", "Mostrar"), opt("", t("All", "Tudo"), "") + opt("owned", t("On character", "No personagem")) + opt("missing", t("Available", "Disponíveis")))}
    ${button("select-all", t("Select visible", "Marcar visíveis"))}${button("clear", t("Clear", "Limpar"))}</div>
    <div class="choices" id="entries"></div>
    <div class="controls"><span class="mark grow" id="count" aria-live="polite"></span>
    ${
      isMagic
        ? magicActions()
        : button(
            "remove",
            t("Remove selected", "Remover seleção"),
            "danger",
            "",
            "data-needs-selection",
          ) +
          button(
            "add",
            t("Add selected", "Adicionar seleção"),
            "primary",
            "",
            "data-needs-selection",
          )
    }
    </div>`;
}
function traits(key, h) {
  const hints = {
    feats: t(
      "Some feats only raise a score to 20.",
      "Alguns talentos só aumentam o atributo até 20.",
    ),
    skills: t(
      "Select one skill or several. Repeating a proficiency doesn’t grant expertise.",
      "Escolha uma ou mais perícias. Repetir a proficiência não concede especialização.",
    ),
    languages: t(
      "The game hides Abyssal on the character sheet.",
      "A ficha do jogo oculta o idioma Abissal.",
    ),
    proficiencies: t(
      "Druid armor proficiency can prevent the use of metal armor. Bulk selection skips this restriction. Only grants from this editor can be removed.",
      "A proficiência de druida pode impedir o uso de armaduras de metal. A seleção em lote pula essa restrição. Só é possível remover concessões do editor.",
    ),
    racial: t(
      "Removing all movement traits can leave the character unable to move. Select visible skips options that need individual review.",
      "Remover todos os traços de movimento pode imobilizar o personagem. Marcar visíveis ignora opções que exigem revisão individual.",
    ),
  };
  return panel(
    sections()[key] + " · " + h[key].length,
    `<p>${hints[key]}</p>${selectionBox(false)}`,
  );
}
const circles = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];
function spellLevel(n) {
  return n === 0 ? t("Cantrips", "Truques") : t("Level ", "Círculo ") + n;
}
function profileName(key) {
  const p = catalog().magic.profiles[key];
  return p
    ? classLabel(p.class) + (p.subclass ? " / " + classLabel(p.subclass) : "")
    : readable(key.replace(/^CastSpell/, ""));
}
function spellContext() {
  const h = hero(),
    s = active(),
    profiles = catalog().magic.profiles;
  const keys = Object.keys(profiles);
  const rows = h.magic.repertoires;
  const feature =
    s.feature ||
    rows.find((r) => profiles[r.feature])?.feature ||
    "CastSpellWizard";
  return {
    profiles,
    keys,
    rows,
    feature,
    p: profiles[feature],
    r: rows.find((r) => r.feature === feature),
  };
}
function magicActions() {
  const { p, r, feature } = spellContext();
  const prepared = p?.spell_readyness === "Prepared";
  const op = (key, title, css = "") =>
    button(key, title, css, "", "data-needs-selection");
  return `${
    prepared
      ? dropdown(
          "prepare",
          t("On add", "Ao adicionar"),
          opt("-1", t("Prepare all selected", "Preparar seleção")) +
            opt("auto", t("Estimated limit", "Limite estimado")) +
            (p.spell_knowledge === "Spellbook"
              ? opt("0", t("Scribe only", "Só inscrever"))
              : ""),
        )
      : ""
  }
     ${r && prepared ? op("unprepare", t("Unprepare", "Despreparar")) : ""}
     ${r ? op("forget", t("Remove spells", "Remover magias"), "danger") : ""}
     ${feature === "CastSpellWarlock" ? op("arcanum", t("Mystic Arcanum", "Arcanum Místico")) : ""}
     ${op("learn", t("Add selected", "Adicionar seleção"), "primary")}
     ${r?.next && (r.next.cantrips || r.next.spells) ? op("advance", t("Use for next level", "Usar para o próximo nível")) : ""}`;
}
function spells(h) {
  const { profiles, keys, rows, feature, p, r } = spellContext();
  const allKeys = [...new Set([...keys, ...rows.map((row) => row.feature)])];
  const title = (key) =>
    (rows.some((row) => row.feature === key) ? "✓ " : "") + profileName(key);
  let html = `<div class="controls">${dropdown("profile", t("Repertoire", "Repertório"), allKeys.map((k) => opt(k, title(k), feature)).join(""), "grow")}
    ${!r ? button("grant", t("Grant repertoire", "Conceder repertório")) : ""}
    ${r?.removable ? button("remove-rep", t("Remove repertoire", "Remover repertório"), "danger") : ""}
    ${feature === "CastSpellWizard" && !r ? button("starter", t("Wizard starter", "Mago inicial")) : ""}</div>`;
  if (p)
    html += `<p>${esc(label(p.ability))} · ${
      p.spell_knowledge === "Spellbook"
        ? t("Spellbook and preparation", "Grimório e preparo")
        : p.spell_readyness === "Prepared"
          ? t("Prepared spells", "Magias preparadas")
          : t("Known spells", "Magias conhecidas")
    } · ${p.unique_level_slots ? t("Short rest", "Descanso curto") : t("Long rest", "Descanso longo")}</p>`;
  if (r) {
    const slots = r.slots
      .map((n, i) =>
        n > 0
          ? `<span class="badge">${spellLevel(i + 1)} · ${n - (r.spent?.[i + 1] || 0)}/${n}</span>`
          : "",
      )
      .join("");
    html += `<strong>${r.source === "editor" ? t("Granted by editor", "Concedido pelo editor") : t("Native repertoire", "Repertório nativo")}</strong>
      <p>${tally(r.cantrips.length, "cantrip", "truque")} · ${r.known.length} ${t("known", r.known.length === 1 ? "conhecida" : "conhecidas")} · ${r.prepared.length} ${t("prepared", r.prepared.length === 1 ? "preparada" : "preparadas")}</p>
      <div>${slots}</div>`;
    if (r.next && (r.next.spells || r.next.cantrips))
      html += `<p>${level(r.next.level)} · ${tally(r.next.cantrips, "cantrip", "truque")} · ${tally(r.next.spells, "spell", "magia")}</p>`;
  }
  if (feature === "CastSpellWizard" && h.magic.books.length)
    html += `<p>${h.magic.books.map((b) => esc(t("Spellbook", "Grimório") + " · " + b.pages + t(" free pages", " páginas livres"))).join(" / ")}</p>`;
  if (!r && rows.length)
    html += tip(
      t(
        "With multiple repertoires, some higher-level spells can disappear from Cast Spell.",
        "Com vários repertórios, magias de círculos altos podem ficar fora do menu Cast Spell.",
      ),
    );
  if (p?.subclass && !r)
    html += tip(
      t(
        "Granting a subclass repertoire before choosing a subclass can block level-up.",
        "Conceder um repertório de subclasse antes de escolher a subclasse pode travar a evolução.",
      ),
    );
  html += h.magic.warnings
    .map((text) => tip(text.replace(/^CastSpell[A-Za-z]+/, profileName)))
    .join("");
  const scopes =
    (p ? opt("native", t("Class list", "Lista da classe")) : "") +
    opt("all", t("All classes", "Todas as classes")) +
    opt("owned", t("In repertoire", "No repertório")) +
    (p?.supplements || [])
      .map((a) =>
        opt(a.scope, readable(a.subclass) + " · " + readable(a.feature)),
      )
      .join("") +
    (r?.next
      ? opt("next", t("Next level options", "Escolhas do próximo nível"))
      : "");
  const levels =
    opt("any", t("All spells", "Todas as magias")) +
    circles
      .filter((n) =>
        Object.values(catalog().magic.spells).some((v) => v.level === n),
      )
      .map((n) => opt(n, spellLevel(n)))
      .join("");
  html += `<div class="controls">${dropdown("scope", t("Spell list", "Lista de magias"), scopes, "grow")}
    ${dropdown("circle", t("Spell level", "Círculo"), levels)}
    ${p ? button("batch", t("Add list…", "Adicionar lista…")) : ""}
    ${button("racial-spells", t("Add as racial…", "Adicionar como raciais…"), "", "", "data-needs-selection")}</div>`;
  if (p?.spell_knowledge === "Spellbook" && r)
    html += check(
      "erase",
      t(
        "Also erase removed spells from spellbooks",
        "Ao remover, apagar também dos grimórios",
      ),
    );
  return panel(t("Spellcasting", "Conjuração"), html + selectionBox(true));
}

function listEntries() {
  if (!$("#entries")) return;
  const key = active().tab,
    h = hero(),
    isMagic = key === "magic";
  const search = $("#search").value.trim().toLowerCase();
  const filter = $("#filter").value;
  let items = catalog()[key],
    have = h[key],
    rep,
    spells;
  if (isMagic) {
    const { p, r } = spellContext();
    rep = r;
    spells = catalog().magic.spells;
    const scope = $("#scope").value;
    have = r
      ? [
          ...r.cantrips,
          ...r.known,
          ...r.prepared,
          ...r.scribed,
          ...Object.values(r.extras).flat(),
        ]
      : [];
    if (scope === "owned") items = have;
    else if (scope === "native") items = p.spells;
    else if (scope === "all") items = Object.keys(spells);
    else if (scope === "next")
      items = [...r.next.options, ...r.next.cantripOptions];
    else items = p.supplements.find((x) => x.scope === scope)?.spells || [];
    const circle = $("#circle").value;
    items = items.filter(
      (k) =>
        spells[k] && (circle === "any" || spells[k].level === Number(circle)),
    );
  }
  const owned = new Set(have);
  items = Array.from(new Set(items)).filter(
    (id) =>
      (!filter || owned.has(id) === (filter === "owned")) &&
      (label(id) + " " + id).toLowerCase().includes(search),
  );
  items.sort(
    (a, b) =>
      (isMagic ? spells[a].level - spells[b].level : 0) ||
      label(a).localeCompare(label(b), language),
  );
  $("#entries").innerHTML =
    items
      .map((id) => {
        let info = active().labels[id]?.description || "";
        let status = owned.has(id) ? t("Learned", "Aprendido") : "";
        if (isMagic) {
          info = spellLevel(spells[id].level);
          if (rep?.prepared.includes(id)) status = t("Prepared", "Preparada");
          else if (rep?.scribed.includes(id))
            status = t("In spellbook", "No grimório");
          else if (rep?.extras.MysticArcanum?.includes(id))
            status = t("Mystic Arcanum", "Arcanum Místico");
        }
        if (key === "proficiencies" && owned.has(id))
          status = h.editor_proficiencies.includes(id)
            ? t("Editor", "Editor")
            : t("Native", "Nativa");
        return `<label class="choice" title="${esc(id)}"><input type="checkbox" name="entry" value="${esc(id)}" ${selected.has(id) ? "checked" : ""}>
      <span>${esc(label(id))}${info ? `<small>${esc(info)}</small>` : ""}${status ? `<small class="mark">${status}</small>` : ""}</span></label>`;
      })
      .join("") ||
    `<p>${t("No matches. Try a different filter.", "Nenhum resultado. Tente outro filtro.")}</p>`;
  count();
}
function count() {
  $("#count").textContent =
    selected.size +
    t(" selected", selected.size === 1 ? " selecionado" : " selecionados");
  $$("[data-needs-selection]").forEach((b) => (b.disabled = !selected.size));
}
function editor(s) {
  const h = hero();
  const tabs = sections();
  const views = {
    stats: () => stats(h),
    inventory: () => inventory(h),
    magic: () => spells(h),
    campaign: () => campaign(s.state),
  };
  return `<header class="heading"><div class="grow"><h1>${esc(s.filename)}</h1>
    <p>${s.state.campaign === "UserCampaign" ? t("Custom campaign", "Campanha personalizada") : esc(readable(s.state.campaign))} · ${s.state.location === "UserLocationDB" ? t("Custom location", "Local personalizado") : esc(readable(s.state.location))}</p></div>
    <div class="controls">${button("undo", t("Undo", "Desfazer"), "", "undo", s.state.undo ? "" : "disabled")}
    ${button("reset", t("Reset", "Restaurar"), "plain", "", s.state.dirty ? "" : "disabled")}
    ${button("download", t("Download copy", "Baixar cópia"), "primary", "down")}</div></header>
    <div class="tiles">${s.state.heroes
      .map(
        (
          v,
          i,
        ) => `<button class="hero" data-action="hero" data-id="${i}" aria-pressed="${i === s.index}">
      ${esc(v.name)}<small>${esc(v.classes.map(classLabel).join(" / "))} · ${level(v.level)} · ${v.hp}/${v.max_hp} ${t("HP", "PV")}</small></button>`,
      )
      .join("")}</div>
    <nav class="tabs" aria-label="${t("Edit save", "Editar save")}">${Object.entries(
      tabs,
    )
      .map(([k, name]) =>
        button(
          "tab",
          name,
          "",
          "",
          `data-tab="${k}" ${s.tab === k ? 'aria-current="page"' : ""}`,
        ),
      )
      .join("")}</nav>
    ${s.state.warnings.map(tip).join("")}
    ${views[s.tab] ? views[s.tab]() : traits(s.tab, h)}`;
}
function render(focusSelector) {
  rail();
  selected.clear();
  content.innerHTML = active() ? editor(active()) : home();
  listEntries();
  if (!focusSelector) return;
  const target = $(focusSelector);
  if (busy) nextFocus = target;
  else target?.focus({ preventScroll: true });
}
function magicCommand(op, extras = {}) {
  const { r, feature } = spellContext();
  const action = { type: "magic", op, feature, ...extras };
  if (r && op !== "racial") action.rep = r.index;
  if (["add", "batch"].includes(op) && $("#prepare")) {
    const value = $("#prepare").value;
    action.prepare = value === "auto" ? "auto" : Number(value);
  }
  if (op === "forget") action.erase = Boolean($("#erase")?.checked);
  if (op === "racial") delete action.feature;
  if (["forget", "unprepare", "remove"].includes(op)) {
    const message =
      op === "remove"
        ? t(
            "Remove the granted repertoire? Spellbooks stay in the inventory.",
            "Remover o repertório concedido? Os grimórios ficam no inventário.",
          )
        : action.erase
          ? t(
              "Remove these spells and erase their inscriptions from all spellbooks?",
              "Remover as magias e apagar suas inscrições de todos os grimórios?",
            )
          : t(
              "This can affect native spells. Apply the change to the selection?",
              "A alteração pode afetar magias nativas. Aplicar à seleção?",
            );
    return confirmAction(message, () => change(action));
  }
  change(action);
}
function batch() {
  const { p, feature } = spellContext();
  modal(
    t("Add a spell list", "Adicionar uma lista"),
    `<p>${t(
      "This adds the whole list, regardless of your search. Learning every spell can leave you with no choices at level-up.",
      "A lista inteira será adicionada, independentemente da busca. Aprender tudo pode deixar você sem escolhas ao evoluir.",
    )}</p>
      ${dropdown(
        "batch-scope",
        profileName(feature),
        opt(
          "native_level",
          t("Class at current level", "Classe no nível atual"),
        ) +
          opt("native", t("Entire class list", "Classe completa")) +
          opt(
            "level",
            t(
              "All classes at current level",
              "Todas as classes no nível atual",
            ),
          ) +
          opt("all", t("All classes and levels", "Todas as classes e níveis")) +
          p.supplements
            .map((s) =>
              opt(s.scope, readable(s.subclass) + " · " + readable(s.feature)),
            )
            .join(""),
      )}`,
    t("Add list", "Adicionar lista"),
    (data) => magicCommand("batch", { scope: data.get("batch-scope") }),
  );
}
function explain() {
  modal(
    t("How to use the editor", "Como usar o editor"),
    `<p>${t(
      "Paste the Windows folder path into File Explorer. Drop a campaign .sav here, select a character and apply your changes.",
      "Cole o caminho da pasta na barra do Explorador de Arquivos. Arraste um .sav da campanha para cá, escolha o personagem e aplique as alterações.",
    )}</p>
    <p>${t(
      "Each file has its own undo history. Closing the tab clears all open saves. Download the copy with a new name and move it to the game folder.",
      "Cada arquivo tem seu próprio histórico. Fechar a aba descarta os saves abertos. Baixe a cópia com outro nome e mova o arquivo para a pasta do jogo.",
    )}</p>
    <p>${t(
      "Try the copy in a separate slot. Quest changes, feats and spells may affect later events or level-up.",
      "Teste a cópia em outro espaço. Missões, talentos e magias podem afetar eventos futuros ou a evolução.",
    )}</p>
    <p>${t(
      "This unofficial tool runs locally in your browser. For automatic backups, use the Windows app.",
      "Esta ferramenta não oficial roda no navegador. Para backups automáticos, use a versão Windows.",
    )}</p>
    <p><a href="${repo}/releases" target="_blank" rel="noopener">${t("Downloads and past versions", "Downloads e versões anteriores")}</a> · <a href="${repo}/actions" target="_blank" rel="noopener">${t("Public tests", "Testes públicos")}</a></p>`,
  );
}
function closeSession(id) {
  const close = () =>
    task(async () => {
      await call(id, "close");
      sessions.delete(id);
      if (id === focusId) focusId = 0;
      render();
      if (!sessions.size) {
        worker?.terminate();
        worker = null;
      }
    });
  if (sessions.get(id).state.dirty)
    confirmAction(
      t(
        "Did you save your download? Closing discards this working copy.",
        "Já salvou o arquivo baixado? Ao fechar, você perde esta cópia de trabalho.",
      ),
      close,
    );
  else close();
}
function traitsCommand(remove) {
  const h = hero(),
    key = active().tab;
  const owned =
    remove && key === "proficiencies" ? h.editor_proficiencies : h[key];
  const names = Array.from(selected).filter(
    (id) => owned.includes(id) === remove,
  );
  if (!names.length)
    return notify(
      t(
        "No eligible changes in this selection.",
        "Não há alterações possíveis nesta seleção.",
      ),
    );
  const action = { type: key, names, remove };
  if (remove || names.length > 4 || names.includes("ProficiencyDruidArmor")) {
    const message = remove
      ? t(
          "Remove the selected entries? This may include native abilities.",
          "Remover as opções selecionadas? Isso pode incluir habilidades nativas.",
        )
      : t(
          "Apply this selection? Some combinations can affect progression.",
          "Aplicar a seleção? Algumas combinações podem afetar a evolução.",
        );
    confirmAction(message + " (" + names.length + ")", () => change(action));
  } else change(action);
}
document.addEventListener("click", (event) => {
  const b = event.target.closest("button[data-action]");
  if (!b || busy) return;
  const guarded = [
    "home",
    "session",
    "close",
    "pt",
    "en",
    "tab",
    "hero",
    "download",
    "undo",
    "reset",
    "heal",
    "attune",
    "remove_item",
    "batch",
    "grant",
    "starter",
    "remove-rep",
  ];
  if (guarded.includes(b.dataset.action)) guardDraft(() => handleButton(b));
  else handleButton(b);
});
function handleButton(b) {
  const action = b.dataset.action,
    id = Number(b.dataset.id),
    s = active();
  if (action === "cancel") return sheet.close();
  if (action === "guide") return explain();
  if (action === "browse") return fileInput.click();
  if (action === "copy" && !navigator.clipboard)
    return modal(
      t("Copy this path", "Copie o caminho"),
      '<input aria-label="Windows" readonly value="' + folder + '">',
    );
  if (action === "copy")
    return navigator.clipboard
      .writeText(folder)
      .then(() => notify(t("Path copied", "Caminho copiado")))
      .catch(() =>
        modal(t("Copy this path", "Copie o caminho"), `<code>${folder}</code>`),
      );
  if (action === "home" && !s) return fileInput.click();
  if (action === "home" || action === "session") {
    focusId = id || 0;
    render("#workspace [aria-current]");
    return;
  }
  if (action === "close") return closeSession(id);
  if (action === "pt" || action === "en") {
    if (action === language) return;
    return task(async () => {
      language = action;
      try {
        localStorage.setItem("solasta-language", language);
      } catch {}
      for (const session of sessions.values())
        Object.assign(session, await call(session.id, "language"));
      render('.languages [aria-pressed="true"]');
    });
  }
  if (!s) return;
  if (action === "tab") {
    s.tab = b.dataset.tab;
    render(".tabs [aria-current]");
    return;
  }
  if (action === "hero") {
    s.index = id;
    s.feature = null;
    render('.hero[aria-pressed="true"]');
    return;
  }
  if (action === "download") return download();
  if (action === "undo") return change({}, "undo");
  if (action === "reset")
    return confirmAction(
      t(
        "Discard all edits to this file?",
        "Descartar todas as edições deste arquivo?",
      ),
      () => change({}, "reset"),
    );
  if (action === "heal") return change({ type: "heal" });
  if (action === "clear") {
    selected.clear();
    listEntries();
    return;
  }
  if (action === "select-all") {
    for (const e of $$("input[name=entry]")) {
      if (s.tab === "racial" && !catalog().racial_bulk.includes(e.value))
        continue;
      if (
        s.tab === "proficiencies" &&
        catalog().restrictions[e.value]?.includes("Metal")
      )
        continue;
      e.checked = true;
      selected.add(e.value);
    }
    count();
    return;
  }
  if (action === "add" || action === "remove")
    return traitsCommand(action === "remove");
  const row = b.closest("[data-guid]");
  if (row) {
    const guid = row.dataset.guid;
    const item = hero().items.find((x) => x.guid === guid);
    if (action === "quantity") {
      const field = $("input", row);
      if (field.reportValidity())
        change(
          { type: action, guid, value: field.valueAsNumber },
          "apply",
          row,
        );
    } else if (action === "attune")
      change({ type: action, guid, enable: !item.attuned });
    else if (action === "remove_item")
      confirmAction(t("Remove ", "Remover ") + label(item.name) + "?", () =>
        change({ type: action, guid }),
      );
    return;
  }
  if (action === "batch") return batch();
  if (action === "grant" || action === "starter") return magicCommand(action);
  if (action === "remove-rep") return magicCommand("remove");
  const op = {
    learn: "add",
    forget: "forget",
    unprepare: "unprepare",
    arcanum: "arcanum",
    advance: "advance",
    "racial-spells": "racial",
  }[action];
  if (op && selected.size) magicCommand(op, { names: Array.from(selected) });
}
content.addEventListener("change", (event) => {
  const e = event.target;
  if (e.name === "entry") {
    if (e.checked) selected.add(e.value);
    else selected.delete(e.value);
    count();
  }
  if (e.id === "level" && e.value)
    $("#xpValue").value = catalog().xp[Number(e.value)];
  if (e.id === "profile") {
    const next = e.value;
    e.value = spellContext().feature;
    guardDraft(() => {
      active().feature = next;
      render("#profile");
    });
  }
  if (e.id === "scope" || e.id === "circle" || e.id === "filter") listEntries();
  if (e.id === "advanced" || e.id === "cap40") {
    if (e.id === "cap40" && e.checked) $("#advanced").checked = true;
    if (e.id === "advanced" && !e.checked) $("#cap40").checked = false;
    for (const k of catalog().abilities)
      $("#" + k).max = Math.max(
        hero().abilities[k],
        $("#advanced").checked ? 30 : 20,
      );
  }
});
content.addEventListener("input", (event) => {
  if (event.target.id === "search") listEntries();
  if (event.target.id === "xpValue")
    $("#level").value = xpTarget(hero(), event.target.valueAsNumber);
});
content.addEventListener("submit", (event) => {
  event.preventDefault();
  if (busy) return;
  const f = event.target;
  const apply = (value) => change(value, "apply", f);
  if (f.id === "abilities") {
    const values = {};
    for (const k of catalog().abilities) {
      const n = $("#" + k).valueAsNumber;
      if (n !== hero().abilities[k] || $("#cap40").checked) values[k] = n;
    }
    if (Object.keys(values).length)
      apply({
        type: f.id,
        values,
        advanced: $("#advanced").checked,
        cap40: $("#cap40").checked,
      });
  }
  if (f.id === "xp") apply({ type: "xp", value: $("#xpValue").valueAsNumber });
  if (f.id === "coins")
    apply({
      type: "coins",
      values: Object.fromEntries(
        [0, 1, 3, 4].map((i) => [i, $("#coin" + i).valueAsNumber]),
      ),
    });
  if (f.id === "add_item") {
    const name = $("#item-name").value.trim();
    const id =
      catalog().items.find((k) => k === name) ||
      catalog().items.find(
        (k) => label(k).toLowerCase() === name.toLowerCase(),
      );
    if (id) apply({ type: "add_item", name: id });
    else
      notify(t("Choose an item from the list.", "Escolha um item da lista."));
  }
  if (f.dataset.kind === "reputation")
    apply({
      type: "reputation",
      name: f.dataset.key,
      value: $("input", f).valueAsNumber,
    });
  if (f.dataset.kind === "quest")
    confirmAction(
      t(
        "Change this journal entry? Skipping steps can block progress.",
        "Alterar esta missão? Pular etapas pode bloquear a campanha.",
      ),
      () =>
        apply({
          type: "quest",
          name: f.dataset.key,
          status: $("select", f).value,
        }),
    );
});
fileInput.onchange = () => {
  const files = Array.from(fileInput.files);
  fileInput.value = "";
  if (files.length && !busy && !sheet.open) guardDraft(() => openFiles(files));
};
window.addEventListener("dragover", (event) => {
  event.preventDefault();
  $("#drop")?.classList.add("dragging");
});
window.addEventListener("dragleave", (event) => {
  if (!event.relatedTarget) $("#drop")?.classList.remove("dragging");
});
window.addEventListener("drop", (event) => {
  event.preventDefault();
  $("#drop")?.classList.remove("dragging");
  const files = Array.from(event.dataTransfer.files);
  if (!busy && !sheet.open && files.length) guardDraft(() => openFiles(files));
});
window.addEventListener("beforeunload", (event) => {
  if (hasChanges() || busy) {
    event.preventDefault();
    event.returnValue = true;
  }
});
render();
