/* MuhasibPro —客户端 (1C tipli interfeys) */
"use strict";

const S = {
  boot: null, org: null, from: null, to: null,
  route: {k: "dashboard"}, editing: null,
};

/* ============================ köməkçilər ============================ */
const $ = (sel, root) => (root || document).querySelector(sel);
const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

async function api(path, body, method) {
  const opt = {method: method || (body === undefined ? "GET" : "POST")};
  if (body !== undefined) {
    opt.headers = {"Content-Type": "application/json"};
    opt.body = JSON.stringify(body);
  }
  const r = await fetch(path, opt);
  const data = await r.json().catch(() => ({}));
  if (!r.ok || data.error) throw new Error(data.error || ("HTTP " + r.status));
  return data;
}

function money(v) {
  const n = Number(v || 0);
  const s = Math.abs(n).toLocaleString("az-Latn-AZ", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  return (n < 0 ? "-" : "") + s;
}
function num(v, d) {
  const n = Number(v || 0);
  return n.toLocaleString("az-Latn-AZ", {minimumFractionDigits: d === undefined ? 2 : d, maximumFractionDigits: d === undefined ? 2 : d});
}
function esc(s) {
  return String(s === undefined || s === null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
function toast(msg, kind) {
  const t = document.createElement("div");
  t.className = "tst " + (kind || "info");
  t.textContent = msg;
  $("#toast").appendChild(t);
  setTimeout(() => t.remove(), kind === "err" ? 6000 : 3200);
}
function today() { return new Date().toISOString().slice(0, 10); }
function monthStart(d) { return (d || today()).slice(0, 8) + "01"; }
function yearStart(d) { return (d || today()).slice(0, 4) + "-01-01"; }

/* ============================ modal ============================ */
function openModal(title, bodyHtml, footHtml) {
  $("#modalTitle").textContent = title;
  $("#modalBody").innerHTML = bodyHtml;
  $("#modalFoot").innerHTML = footHtml || "";
  $("#modalWrap").classList.remove("hidden");
}
function closeModal() { $("#modalWrap").classList.add("hidden"); }
$("#modalClose").onclick = closeModal;
$("#modalWrap").onclick = (e) => { if (e.target.id === "modalWrap") closeModal(); };

/* ============================ seçimlərin siyahısı ============================ */
function leafAccounts() {
  const parents = new Set(S.boot.accounts.filter(a => a.parent_code).map(a => a.parent_code));
  return S.boot.accounts.filter(a => !parents.has(a.code) && a.active);
}
function accOptions(selected, filterFn) {
  let list = leafAccounts();
  if (filterFn) list = list.filter(filterFn);
  return list.map(a => `<option value="${a.code}" ${a.code === selected ? "selected" : ""}>${esc(a.code + " " + a.name)}</option>`).join("");
}
function optList(items, keyName, valKey, selected, placeholder) {
  let h = placeholder === undefined ? "" : `<option value="">${esc(placeholder || "—")}</option>`;
  return h + items.filter(i => i.active === undefined || i.active)
    .map(i => `<option value="${i[valKey]}" ${String(i[valKey]) === String(selected) ? "selected" : ""}>${esc(i[keyName])}</option>`).join("");
}

/* ============================ naviqasiya ============================ */
const NAV = [
  {sec: "Əsas", items: [
    {k: "dashboard", ico: "🏠", t: "İş masası"},
    {k: "opening", ico: "⚖", t: "Başlanğıc qalıqlar"},
  ]},
  {sec: "Jurnallar", items: [
    {k: "journal", p: {type: "all"}, ico: "📚", t: "Bütün sənədlər"},
    {k: "journal", p: {type: "sale"}, ico: "📤", t: "Satış"},
    {k: "journal", p: {type: "purchase"}, ico: "📥", t: "Alış"},
    {k: "journal", p: {type: "payment_out"}, ico: "🏦", t: "Ödəniş tapşırıqları"},
    {k: "journal", p: {type: "payment_in"}, ico: "💰", t: "Banka daxilolmalar"},
    {k: "journal", p: {type: "cash_in"}, ico: "💵", t: "Kassa mədaxil"},
    {k: "journal", p: {type: "cash_out"}, ico: "💸", t: "Kassa məxaric"},
    {k: "journal", p: {type: "payroll"}, ico: "👥", t: "Əmək haqqı"},
    {k: "journal", p: {type: "tax_payment"}, ico: "🧾", t: "Vergi ödənişləri"},
    {k: "journal", p: {type: "fa_receipt"}, ico: "🏗", t: "Əsas vəsaitlər"},
    {k: "journal", p: {type: "manual"}, ico: "✏", t: "Mühasibat arayışları"},
  ]},
  {sec: "Hesabatlar", items: []},
  {sec: "İstinad kitabları", items: [
    {k: "ref", p: {t: "counterparties"}, ico: "🤝", t: "Kontragentlər"},
    {k: "ref", p: {t: "items"}, ico: "📦", t: "Nomenklatura"},
    {k: "ref", p: {t: "employees"}, ico: "👤", t: "İşçilər"},
    {k: "ref", p: {t: "fixed_assets"}, ico: "🏗", t: "Əsas vəsait kartları"},
    {k: "ref", p: {t: "warehouses"}, ico: "🏬", t: "Anbarlar"},
    {k: "ref", p: {t: "bank_accounts"}, ico: "🏦", t: "Bank hesabları"},
    {k: "ref", p: {t: "cash_desks"}, ico: "💵", t: "Kassalar"},
    {k: "ref", p: {t: "organizations"}, ico: "🏢", t: "Təşkilatlar"},
    {k: "ref", p: {t: "accounts"}, ico: "📒", t: "Hesablar planı"},
  ]},
  {sec: "Xidmət", items: [
    {k: "payrollcalc", ico: "🧮", t: "Əmək haqqı kalkulyatoru"},
    {k: "import", ico: "⬆", t: "Məlumat idxalı"},
    {k: "settings", ico: "⚙", t: "Tənzimləmələr"},
  ]},
];

function renderNav() {
  const q = ($("#navSearch").value || "").toLowerCase();
  const rpt = S.boot.reports.map(r => ({k: "report", p: {id: r.id}, ico: "📊", t: r.name, s: r.section}));
  const bySec = {};
  rpt.forEach(r => { (bySec[r.s] = bySec[r.s] || []).push(r); });
  let h = "";
  NAV.forEach(sec => {
    let items = sec.items;
    if (sec.sec === "Hesabatlar") {
      items = [];
      Object.keys(bySec).forEach(s => items.push({sec: s, items: bySec[s]}));
    }
    const flat = [];
    items.forEach(it => { if (it.items) it.items.forEach(x => flat.push({grp: it.sec, ...x})); else flat.push(it); });
    const vis = flat.filter(it => !q || it.t.toLowerCase().includes(q));
    if (!vis.length) return;
    h += `<div class="navsec">${esc(sec.sec)}</div>`;
    let lastGrp = null;
    vis.forEach((it, i) => {
      if (it.grp && it.grp !== lastGrp) { h += `<div class="navitem" style="opacity:.7;font-size:11px;padding-left:10px">${esc(it.grp)}</div>`; lastGrp = it.grp; }
      const id = "nav" + sec.sec + i;
      const act = S.route.k === it.k && JSON.stringify(S.route.p || {}) === JSON.stringify(it.p || {}) ? " active" : "";
      h += `<div class="navitem${act}" data-k="${it.k}" data-p='${esc(JSON.stringify(it.p || {}))}'><span class="ico">${it.ico || "•"}</span>${esc(it.t)}</div>`;
    });
  });
  $("#navTree").innerHTML = h;
  $$("#navTree .navitem[data-k]").forEach(el => {
    el.onclick = () => go(el.dataset.k, JSON.parse(el.dataset.p || "{}"));
  });
}
$("#navSearch").oninput = renderNav;

function go(k, p) {
  S.route = {k, p: p || {}};
  renderNav();
  const fn = {dashboard: viewDashboard, journal: viewJournal, report: viewReport,
              ref: viewRef, opening: viewOpening, settings: viewSettings,
              import: viewImport, payrollcalc: viewPayrollCalc}[k] || viewDashboard;
  $("#view").innerHTML = "<div class='sub'>Yüklənir...</div>";
  Promise.resolve(fn(S.route.p)).catch(e => { toast(e.message, "err"); $("#view").innerHTML = errBox(e); });
}
function errBox(e) {
  return `<div class="ok-flag n"><b>Xəta:</b> ${esc(e.message)}</div>`;
}

/* ============================ İŞ MASASI ============================ */
async function viewDashboard() {
  const st = await api("/api/stats");
  const chk = await api("/api/report/balance_check", {org_id: S.org, date_to: S.to});
  const inc = await api("/api/report/income_statement", {org_id: S.org, date_from: S.from, date_to: S.to});
  const rows = {};
  (inc.rows || []).forEach(r => rows[r.label] = r.value);
  const org = S.boot.organizations.find(o => o.id === S.org) || {};
  const h = `
  <h1>${esc(org.name || "İş masası")}</h1>
  <div class="sub">${esc(org.full_name || "")} ${org.tin ? "· VÖEN " + esc(org.tin) : ""} ·
    Dövr: ${S.from} — ${S.to}</div>
  <div class="ok-flag ${chk.balanced ? "y" : "n"}">${esc(chk.message || "")}</div>
  <div class="cards">
    ${card("Satış (dövr üzrə)", money(rows["Satışdan gəlirlər (ƏDV-siz)"] || 0))}
    ${card("Xalis mənfəət", money(rows["XALİS MƏNFƏƏT (ZƏRƏR)"] || 0), (rows["XALİS MƏNFƏƏT (ZƏRƏR)"] || 0) >= 0 ? "pos" : "neg")}
    ${card("Aktivlər", money(chk.rows[0].value))}
    ${card("Öhdəliklər + Kapital", money(chk.rows[1].value))}
    ${card("Sənədlər (keçirilmiş)", st.posted)}
    ${card("Layihə sənədlər", st.drafts, st.drafts ? "neg" : "")}
    ${card("Kontragentlər", st.counterparties)}
    ${card("İşçilər", st.employees)}
  </div>

  <h2>Sürətli əməliyyatlar</h2>
  <div class="toolbar">
    ${Object.keys(S.boot.doc_types).map(t =>
      `<button class="btn" data-new="${t}">+ ${esc(S.boot.doc_types[t].name)}</button>`).join("")}
  </div>

  <h2>Son sənədlər</h2>
  <div class="panel">${await journalTable(await api(`/api/documents?org=${S.org}&from=${S.from}&to=${S.to}`), 12)}</div>
  `;
  $("#view").innerHTML = h;
  $$("[data-new]").forEach(b => b.onclick = () => openDocForm(b.dataset.new));
  bindJournalRows();
}
function card(k, v, cls) {
  return `<div class="card"><div class="k">${esc(k)}</div><div class="v ${cls || ""}">${esc(v)}</div></div>`;
}

/* ============================ JURNAL ============================ */
async function viewJournal(p) {
  const type = (p && p.type) || "all";
  const url = `/api/documents?org=${S.org}&from=${S.from}&to=${S.to}&type=${type}`;
  const docs = await api(url);
  const title = type === "all" ? "Bütün sənədlər" : (S.boot.doc_types[type] || {}).name || type;
  const types = Object.keys(S.boot.doc_types)
    .map(t => `<option value="${t}" ${t === type ? "selected" : ""}>${esc(S.boot.doc_types[t].name)}</option>`).join("");
  $("#view").innerHTML = `
    <h1>${esc(title)}</h1>
    <div class="sub">${docs.length} sənəd · ${S.from} — ${S.to}</div>
    <div class="toolbar">
      <select id="jType"><option value="all" ${type === "all" ? "selected" : ""}>— Hamısı —</option>${types}</select>
      <button class="btn primary" id="jNew">+ Yeni sənəd</button>
      <button class="btn" id="jEdit">Redaktə</button>
      <button class="btn ok" id="jPost">✓ Keçir</button>
      <button class="btn" id="jUnpost">↺ Keçirməyi ləğv et</button>
      <button class="btn danger" id="jDel">Sil</button>
      <span class="sp"></span>
      <button class="btn" id="jXls">⬇ Excel</button>
      <button class="btn" id="jPrint">🖨 Çap</button>
    </div>
    <div class="panel">${await journalTable(docs)}</div>`;
  $("#jType").onchange = e => go("journal", {type: e.target.value});
  $("#jNew").onclick = () => openDocForm(type === "all" ? "sale" : type);
  bindJournalRows();
  const pick = () => {
    const tr = $("table.grid tbody tr.sel");
    if (!tr) { toast("Sənəd seçin", "err"); return null; }
    return tr.dataset.id;
  };
  $("#jEdit").onclick = async () => { const id = pick(); if (id) openDocForm(null, id); };
  $("#jPost").onclick = async () => {
    const id = pick(); if (!id) return;
    try { await api(`/api/document/post/${id}`, {}); toast("Sənəd keçirildi", "ok"); go("journal", {type}); }
    catch (e) { toast(e.message, "err"); }
  };
  $("#jUnpost").onclick = async () => {
    const id = pick(); if (!id) return;
    try { await api(`/api/document/unpost/${id}`, {}); toast("Keçirmə ləğv edildi", "ok"); go("journal", {type}); }
    catch (e) { toast(e.message, "err"); }
  };
  $("#jDel").onclick = async () => {
    const id = pick(); if (!id) return;
    if (!confirm("Sənəd silinsin?")) return;
    await api(`/api/document/delete/${id}`, {}); toast("Silindi", "ok"); go("journal", {type});
  };
  $("#jXls").onclick = () => { window.location = `/api/export/journal/${type}?org=${S.org}&from=${S.from}&to=${S.to}`; };
  $("#jPrint").onclick = () => window.print();
}

function journalTable(docs, limit) {
  const list = limit ? docs.slice(0, limit) : docs;
  if (!list.length) return "<div class='sub' style='padding:14px'>Sənəd yoxdur.</div>";
  let h = `<table class="grid"><thead><tr>
    <th>№</th><th>Tarix</th><th>Sənəd növü</th><th>Təşkilat</th><th>Kontragent</th>
    <th class="num">Məbləğ</th><th class="ctr">Vəziyyət</th><th>Qeyd</th></tr></thead><tbody>`;
  let tot = 0;
  list.forEach(d => {
    tot += d.amount;
    h += `<tr data-id="${d.id}" ondblclick="window.__openDoc('${d.doc_type}',${d.id})">
      <td>${esc(d.number)}</td><td>${esc(d.doc_date)}</td><td>${esc(d.type_name)}</td>
      <td>${esc(d.org_name)}</td><td>${esc(d.party_name)}</td>
      <td class="num">${money(d.amount)}</td>
      <td class="ctr"><span class="badge ${d.status === "posted" ? "p" : "d"}">${d.status === "posted" ? "Keçirilib" : "Layihə"}</span></td>
      <td>${esc(d.comment)}</td></tr>`;
  });
  h += `</tbody><tfoot><tr><td colspan="5">Cəmi</td><td class="num">${money(tot)}</td><td colspan="2"></td></tr></tfoot></table>`;
  return h;
}
function bindJournalRows() {
  $$("table.grid tbody tr[data-id]").forEach(tr => {
    tr.onclick = () => { $$("table.grid tbody tr").forEach(x => x.classList.remove("sel")); tr.classList.add("sel"); };
  });
}
window.__openDoc = (t, id) => openDocForm(t, id);

/* ============================ SƏNƏD FORMASI ============================ */
const DOCCONF = {
  sale: {party: "customer", head: [["wh_id", "Anbar", "wh"], ["vat_included", "Qiymət ƏDV daxildir", "bool", true],
          ["cash_received", "Nağd ödəniş alınıb", "bool"], ["cash_id", "Kassa", "cash"]],
         lines: {items: 1, cols: [["item_id", "Nomenklatura", "item"], ["qty", "Miqdar", "n"],
                  ["price", "Qiymət", "m"], ["vat_rate", "ƏDV %", "pct"]], calc: 1}},
  purchase: {party: "supplier", head: [["wh_id", "Anbar", "wh"], ["vat_included", "Qiymət ƏDV daxildir", "bool", true],
             ["paid", "Dərhal ödənildi", "bool"], ["bank_id", "Bank hesabı", "bank"]],
             lines: {items: 1, cols: [["item_id", "Nomenklatura", "item"], ["qty", "Miqdar", "n"],
                      ["price", "Qiymət", "m"], ["vat_rate", "ƏDV %", "pct"],
                      ["expense_account", "Xərc hesabı", "acc"]], calc: 1}},
  payment_out: {party: "supplier", head: [["amount", "Məbləğ", "m"], ["kind", "Ödəniş növü", "sel",
                [["supplier", "Təchizatçıya"], ["salary", "Əmək haqqı"], ["advance", "Təhtəlhesab avans"],
                 ["vat", "ƏDV"], ["profit_tax", "Mənfəət vergisi"], ["income_tax", "Gəlir vergisi"],
                 ["social", "Sosial sığorta"], ["unemployment", "İşsizlikdən sığorta"],
                 ["medical", "Tibbi sığorta"], ["loan", "Kredit"], ["other", "Digər"]]],
                ["bank_id", "Bank hesabı", "bank"], ["account_dt", "Debit hesabı (digər üçün)", "acc"],
                ["purpose", "Təyinatı", "txt"]]},
  payment_in: {party: "customer", head: [["amount", "Məbləğ", "m"], ["kind", "Daxilolma növü", "sel",
              [["customer", "Alıcıdan"], ["founder", "Təsisçidən"], ["loan", "Kredit"], ["other", "Digər"]]],
              ["bank_id", "Bank hesabı", "bank"], ["account_ct", "Kredit hesabı (digər üçün)", "acc"],
              ["purpose", "Təyinatı", "txt"]]},
  transfer: {head: [["amount", "Məbləğ", "m"], ["direction", "İstiqamət", "sel",
             [["cash_to_bank", "Kassadan banka"], ["bank_to_cash", "Bankdan kassaya"]]],
             ["bank_id", "Bank hesabı", "bank"], ["cash_id", "Kassa", "cash"], ["purpose", "Qeyd", "txt"]]},
  cash_in: {party: "customer", head: [["amount", "Məbləğ", "m"], ["kind", "Növ", "sel",
           [["customer", "Alıcıdan"], ["founder", "Təsisçidən"], ["other", "Digər"]]],
           ["cash_id", "Kassa", "cash"], ["account_ct", "Kredit hesabı (digər)", "acc"], ["purpose", "Təyinatı", "txt"]]},
  cash_out: {party: "supplier", head: [["amount", "Məbləğ", "m"], ["kind", "Növ", "sel",
            [["supplier", "Təchizatçıya"], ["salary", "Əmək haqqı"], ["advance", "Təhtəlhesab avans"], ["other", "Digər"]]],
            ["cash_id", "Kassa", "cash"], ["emp_id", "İşçi", "emp"], ["account_dt", "Debit hesabı (digər)", "acc"],
            ["purpose", "Təyinatı", "txt"]]},
  payroll: {head: [["period", "Dövr (AAAA-AA)", "txt"], ["profile", "Profil", "sel",
            [["private_non_oil", "Qeyri-dövlət / neft-qaz olmayan"], ["state_oil", "Dövlət / neft-qaz"]]]],
            rows: {mode: "payroll"}},
  payroll_payment: {head: [["source", "Mənbə", "sel", [["bank", "Bank"], ["cash", "Kassa"]]],
                    ["bank_id", "Bank hesabı", "bank"], ["cash_id", "Kassa", "cash"],
                    ["period", "Dövr (AAAA-AA)", "txt"]], rows: {mode: "payrollpay"}},
  tax_payment: {head: [["bank_id", "Bank hesabı", "bank"]], rows: {mode: "tax"}},
  vat_accrual: {head: [["date_from", "Dövrün əvvəli", "date"]]},
  profit_tax: {head: [["date_from", "Dövrün əvvəli", "date"], ["rate", "Dərəcə", "pct"]]},
  fa_receipt: {party: "supplier", head: [["name", "Adı", "txt"], ["inv_no", "İnventar №", "txt"],
               ["group_code", "Hesab (qrup)", "acc"], ["cost", "Dəyər (ƏDV daxil)", "m"],
               ["vat", "ƏDV məbləği", "m"], ["useful_months", "Faydalı müddət (ay)", "n"],
               ["start_date", "İstismara verilmə", "date"], ["depr_account", "Amortizasiya hesabı", "acc"],
               ["expense_account", "Xərc hesabı", "acc"]]},
  fa_depreciation: {head: []},
  fa_sale: {party: "customer", head: [["fa_id", "Əsas vəsait", "fa"], ["price", "Satış qiyməti (ƏDV daxil)", "m"],
           ["vat_rate", "ƏDV %", "pct"]]},
  advance_report: {head: [["emp_id", "İşçi", "emp"], ["cash_id", "Kassa", "cash"], ["returned", "Kassaya qaytarılan qalıq", "m"]],
                   lines: {cols: [["account", "Xərc hesabı", "acc"], ["amount", "Məbləğ (ƏDV daxil)", "m"],
                          ["vat_rate", "ƏDV %", "pct"], ["note", "Qeyd", "txt"]]}},
  inventory_move: {head: [["kind", "Növ", "sel", [["move", "Anbarlararası köçürmə"], ["writeoff", "Silinmə"]]],
                   ["wh_from", "Anbardan", "wh"], ["wh_to", "Anbara", "wh"],
                   ["expense_account", "Xərc hesabı (silinmədə)", "acc"]],
                   lines: {cols: [["item_id", "Nomenklatura", "item"], ["qty", "Miqdar", "n"]]}},
  manual: {lines: {cols: [["dt", "Debit", "acc"], ["ct", "Kredit", "acc"], ["amount", "Məbləğ", "m"],
              ["dt_party", "DT kontragent", "party"], ["ct_party", "KT kontragent", "party"],
              ["note", "Qeyd", "txt"]]}},
  period_close: {head: [["date_from", "Dövrün əvvəli", "date"], ["calc_profit_tax", "Mənfəət vergisi hesablansın", "bool", true]]},
};

function fieldHtml(k, label, type, def, data) {
  const v = data[k] !== undefined ? data[k] : def;
  const id = "f_" + k;
  let inp;
  switch (type) {
    case "bool": inp = `<input type="checkbox" id="${id}" ${v ? "checked" : ""}>`; break;
    case "m": inp = `<input type="number" step="0.01" id="${id}" value="${v === undefined ? "" : esc(v)}">`; break;
    case "n": inp = `<input type="number" step="1" id="${id}" value="${v === undefined ? "" : esc(v)}">`; break;
    case "pct": inp = `<input type="number" step="0.01" id="${id}" value="${v === undefined ? "" : esc(Number(v) * 100)}">`; break;
    case "date": inp = `<input type="date" id="${id}" value="${esc(v || "")}">`; break;
    case "txt": inp = `<input type="text" id="${id}" value="${esc(v || "")}">`; break;
    case "acc": inp = `<select id="${id}"><option value=""></option>${accOptions(v)}</select>`; break;
    case "party": inp = `<select id="${id}">${optList(S.boot.counterparties, "name", "id", v, "—")}</select>`; break;
    case "item": inp = `<select id="${id}">${optList(S.boot.items, "name", "id", v, "—")}</select>`; break;
    case "emp": inp = `<select id="${id}">${optList(S.boot.employees, "name", "id", v, "—")}</select>`; break;
    case "wh": inp = `<select id="${id}">${optList(S.boot.warehouses, "name", "id", v, "—")}</select>`; break;
    case "bank": inp = `<select id="${id}">${optList(S.boot.bank_accounts, "name", "id", v, "—")}</select>`; break;
    case "cash": inp = `<select id="${id}">${optList(S.boot.cash_desks, "name", "id", v, "—")}</select>`; break;
    case "fa": inp = `<select id="${id}">${optList(S.boot.fixed_assets, "name", "id", v, "—")}</select>`; break;
    case "sel": inp = `<select id="${id}">` + def.map(o => `<option value="${o[0]}" ${String(o[0]) === String(v) ? "selected" : ""}>${esc(o[1])}</option>`).join("") + "</select>"; break;
    default: inp = `<input type="text" id="${id}" value="${esc(v || "")}">`;
  }
  const cls = type === "m" || type === "n" || type === "pct" ? " money" : "";
  return `<div class="f${type === "txt" && k === "purpose" ? " w100" : ""}${cls}"><label>${esc(label)}</label>${inp}</div>`;
}

async function openDocForm(type, id) {
  let doc = {doc_type: type, doc_date: today(), org_id: S.org, party_id: null, comment: "", data: {}};
  if (id) {
    doc = await api("/api/document/" + id);
    type = doc.doc_type;
  } else {
    const n = await api("/api/next_number", {doc_type: type, date: doc.doc_date});
    doc.number = n.number;
  }
  const conf = DOCCONF[type] || {};
  const meta = S.boot.doc_types[type] || {};
  const d = doc.data || {};

  let head = `<div class="frow">
    <div class="f"><label>Nömrə</label><input id="h_number" value="${esc(doc.number)}"></div>
    <div class="f"><label>Tarix</label><input type="date" id="h_date" value="${esc(doc.doc_date)}"></div>
    <div class="f"><label>Təşkilat</label><select id="h_org">${optList(S.boot.organizations, "name", "id", doc.org_id)}</select></div>
    <div class="f"><label>Kontragent</label><select id="h_party">${optList(
      S.boot.counterparties.filter(c => !conf.party || c.kind === conf.party || c.kind === "both"),
      "name", "id", doc.party_id, "—")}</select></div>
    <div class="f w100"><label>Qeyd / əsas</label><input id="h_comment" value="${esc(doc.comment || "")}"></div>
  </div>`;
  if (conf.head && conf.head.length) {
    head += `<div class="frow">` + conf.head.map(f => fieldHtml(f[0], f[1], f[2], f[3], d)).join("") + `</div>`;
  }

  let body = "";
  if (conf.lines) body = linesGrid(conf, d.lines || []);
  else if (conf.rows && conf.rows.mode === "payroll") body = payrollGrid(d.rows || []);
  else if (conf.rows && conf.rows.mode === "payrollpay") body = payrollPayGrid(d.rows || []);
  else if (conf.rows && conf.rows.mode === "tax") body = taxGrid(d.rows || []);

  const foot = `<button class="btn" onclick="closeModal()">Bağla</button>
    <button class="btn" id="dSave">💾 Yadda saxla</button>
    <button class="btn ok" id="dPost">✓ Yadda saxla və keçir</button>`;
  openModal((id ? "Redaktə: " : "Yeni: ") + (meta.name || type) + " №" + doc.number, head + body, foot);
  $("#dSave").onclick = () => saveDoc(type, doc.id, false);
  $("#dPost").onclick = () => saveDoc(type, doc.id, true);
  bindLineGrid(conf);
  if (conf.rows && conf.rows.mode === "payroll") { $("#calcPayroll").onclick = calcPayroll; }
}

function linesGrid(conf, rows) {
  const cols = conf.lines.cols;
  let h = `<h2>Sənədin hissələri</h2><div class="panel"><table class="grid lines"><thead><tr><th style="width:28px">№</th>`;
  cols.forEach(c => h += `<th>${esc(c[1])}</th>`);
  if (conf.lines.calc) h += `<th class="num">Netto</th><th class="num">ƏDV</th><th class="num">Cəmi</th>`;
  h += `<th style="width:28px"></th></tr></thead><tbody>`;
  (rows.length ? rows : [{}]).forEach((r, i) => { h += lineRow(conf, cols, r, i); });
  h += `</tbody><tfoot><tr id="lnTot"></tr></tfoot></table></div>
    <button class="btn small" id="addLine">+ Sətir əlavə et</button>`;
  return h;
}
function lineRow(conf, cols, r, i) {
  let h = `<tr data-i="${i}"><td class="ctr">${i + 1}</td>`;
  cols.forEach(c => {
    const [k, , t] = c;
    const v = r[k];
    if (t === "item") h += `<td><select data-k="${k}">${optList(S.boot.items, "name", "id", v, "—")}</select></td>`;
    else if (t === "acc") h += `<td><select data-k="${k}"><option value=""></option>${accOptions(v)}</select></td>`;
    else if (t === "party") h += `<td><select data-k="${k}">${optList(S.boot.counterparties, "name", "id", v, "—")}</select></td>`;
    else if (t === "pct") h += `<td><input type="number" step="0.01" data-k="${k}" value="${v === undefined ? 18 : Number(v) * 100}"></td>`;
    else if (t === "m") h += `<td><input type="number" step="0.01" data-k="${k}" value="${v === undefined ? "" : esc(v)}" class="rt"></td>`;
    else if (t === "n") h += `<td><input type="number" step="0.001" data-k="${k}" value="${v === undefined ? "" : esc(v)}" class="rt"></td>`;
    else h += `<td><input type="text" data-k="${k}" value="${esc(v || "")}"></td>`;
  });
  if (conf.lines.calc) h += `<td class="num c_net">0.00</td><td class="num c_vat">0.00</td><td class="num c_tot">0.00</td>`;
  h += `<td><button class="btn small danger rm" title="Sil">✕</button></td></tr>`;
  return h;
}
function bindLineGrid(conf) {
  const add = $("#addLine");
  if (add) add.onclick = () => {
    const tb = $("table.lines tbody");
    const i = tb.children.length;
    tb.insertAdjacentHTML("beforeend", lineRow(conf, conf.lines.cols, {}, i));
    bindLineGrid(conf); recalc(conf);
  };
  $$("table.lines .rm").forEach(b => b.onclick = () => { b.closest("tr").remove(); renum(conf); });
  $$("table.lines input, table.lines select").forEach(el => {
    el.oninput = el.onchange = () => recalc(conf);
  });
  recalc(conf);
}
function renum(conf) {
  $$("table.lines tbody tr").forEach((tr, i) => { tr.dataset.i = i; tr.children[0].textContent = i + 1; });
  recalc(conf);
}
function recalc(conf) {
  const vatIncl = ($("#f_vat_included") || {}).checked;
  let tn = 0, tv = 0, tt = 0;
  $$("table.lines tbody tr").forEach(tr => {
    const get = k => { const e = tr.querySelector(`[data-k="${k}"]`); return e ? e.value : ""; };
    if (conf.lines.calc) {
      const qty = Number(get("qty") || 0), price = Number(get("price") || 0);
      const rate = Number(get("vat_rate") || 0) / 100;
      let net, vat;
      if (vatIncl) { const g = qty * price; net = g / (1 + rate); vat = g - net; }
      else { net = qty * price; vat = net * rate; }
      const t = net + vat;
      tr.querySelector(".c_net").textContent = money(net);
      tr.querySelector(".c_vat").textContent = money(vat);
      tr.querySelector(".c_tot").textContent = money(t);
      tn += net; tv += vat; tt += t;
    }
  });
  const tot = $("#lnTot");
  if (tot) tot.innerHTML = conf.lines.calc
    ? `<td colspan="${conf.lines.cols.length + 1}" style="text-align:right">CƏMİ</td><td class="num">${money(tn)}</td><td class="num">${money(tv)}</td><td class="num">${money(tt)}</td><td></td>`
    : `<td colspan="${conf.lines.cols.length + 2}" style="text-align:right">CƏMİ</td>`;
}
function collectLines(conf) {
  const vatIncl = ($("#f_vat_included") || {}).checked;
  const out = [];
  $$("table.lines tbody tr").forEach(tr => {
    const o = {};
    conf.lines.cols.forEach(c => {
      const [k, , t] = c;
      const e = tr.querySelector(`[data-k="${k}"]`);
      if (!e) return;
      let v = e.value;
      if (t === "pct") v = Number(v || 0) / 100;
      else if (t === "m" || t === "n") v = Number(v || 0);
      else if (t === "item" || t === "party") v = v ? Number(v) : null;
      o[k] = v;
    });
    const hasVal = Object.keys(o).some(k => o[k] !== "" && o[k] !== null && o[k] !== 0);
    if (hasVal) out.push(o);
  });
  return out;
}

/* ---- Əmək haqqı cədvəli ---- */
function payrollGrid(rows) {
  return `<h2>İşçilər üzrə hesablanma</h2>
  <div class="toolbar noprint"><button class="btn" id="calcPayroll">🧮 Hesabla</button>
    <button class="btn small" id="addEmpRow">+ İşçi əlavə et</button>
    <span class="hint">Dövr üzrə bütün aktiv işçilər avtomatik götürülür (sətir boş olduqda).</span></div>
  <div class="panel"><table class="grid lines" id="payTbl"><thead><tr>
    <th>İşçi</th><th class="num">Tarif</th><th class="num">Mükafat</th><th class="num">Xəstəlik</th>
    <th class="num">Avans</th><th class="num">Gəlir v.</th><th class="num">S.sığ. işçi</th>
    <th class="num">S.sığ. işəg.</th><th class="num">Netto</th><th class="num">Xərc</th><th></th>
  </tr></thead><tbody>${rows.map((r, i) => payRow(r, i)).join("") || payRow({}, 0)}</tbody>
  <tfoot><tr id="payTot"></tr></tfoot></table></div>`;
}
function payRow(r, i) {
  const c = r.calc || {};
  return `<tr><td><select data-k="emp_id">${optList(S.boot.employees, "name", "id", r.emp_id, "—")}</select></td>
  <td><input type="number" step="0.01" data-k="gross" value="${r.gross || ""}" class="rt"></td>
  <td><input type="number" step="0.01" data-k="bonus" value="${r.bonus || ""}" class="rt"></td>
  <td><input type="number" step="0.01" data-k="sick" value="${r.sick || ""}" class="rt"></td>
  <td><input type="number" step="0.01" data-k="advance" value="${r.advance || ""}" class="rt"></td>
  <td class="num cc_it">${money(c.income_tax || 0)}</td><td class="num cc_sse">${money(c.ss_emp || 0)}</td>
  <td class="num cc_ssp">${money(c.ss_erp || 0)}</td><td class="num cc_net">${money(c.net || 0)}</td>
  <td class="num cc_cost">${money(c.cost || 0)}</td>
  <td><button class="btn small danger rm">✕</button></td></tr>`;
}
async function calcPayroll() {
  const period = ($("#f_period") || {}).value || today().slice(0, 7);
  const profile = ($("#f_profile") || {}).value;
  const rows = collectPayRows();
  const r = await api("/api/payroll/preview", {year: Number(period.slice(0, 4)), profile, rows});
  const tb = $("#payTbl tbody");
  tb.innerHTML = r.rows.map((c, i) => payRow({emp_id: c.emp_id, gross: c.gross, calc: c}, i)).join("");
  bindPayRows();
  toast("Hesablandı. " + r.rate_table[0], "ok");
}
function bindPayRows() {
  $$("#payTbl .rm").forEach(b => b.onclick = () => { b.closest("tr").remove(); payTot(); });
  $$("#payTbl input").forEach(e => e.oninput = payTot);
  payTot();
}
function payTot() {
  let g = 0, n = 0;
  $$("#payTbl tbody tr").forEach(tr => {
    g += Number((tr.querySelector('[data-k="gross"]') || {}).value || 0);
    n += Number((tr.querySelector(".cc_net").textContent || "0").replace(/\s/g, "").replace(",", ".")) || 0;
  });
  const t = $("#payTot");
  if (t) t.innerHTML = `<td>CƏMİ</td><td class="num">${money(g)}</td><td colspan="6"></td><td class="num">${money(n)}</td><td></td>`;
}
function collectPayRows() {
  const out = [];
  $$("#payTbl tbody tr").forEach(tr => {
    const g = k => { const e = tr.querySelector(`[data-k="${k}"]`); return e ? e.value : ""; };
    if (!g("emp_id") && !g("gross")) return;
    out.push({emp_id: Number(g("emp_id")) || null, gross: Number(g("gross") || 0),
              bonus: Number(g("bonus") || 0), sick: Number(g("sick") || 0),
              advance: Number(g("advance") || 0)});
  });
  return out;
}
function payrollPayGrid(rows) {
  return `<h2>Ödəniləcək işçilər</h2>
  <div class="toolbar noprint"><button class="btn small" id="addPayRow">+ Sətir</button>
  <span class="hint">Netto məbləği "Əmək haqqının hesablanması" sənədindən götürülür.</span></div>
  <div class="panel"><table class="grid lines" id="ppTbl"><thead><tr><th>İşçi</th><th class="num">Netto</th><th></th></tr></thead>
  <tbody>${(rows.length ? rows : [{}]).map((r, i) =>
    `<tr><td><select data-k="emp_id">${optList(S.boot.employees, "name", "id", r.emp_id, "—")}</select></td>
     <td><input type="number" step="0.01" data-k="net" value="${r.net || ""}" class="rt"></td>
     <td><button class="btn small danger rm">✕</button></td></tr>`).join("")}</tbody></table></div>`;
}
function taxGrid(rows) {
  const kinds = [["vat", "ƏDV (68.1)"], ["profit_tax", "Mənfəət vergisi (68.2)"], ["income_tax", "Gəlir vergisi (68.3)"],
                 ["social", "Sosial sığorta (69)"], ["unemployment", "İşsizlikdən sığorta (67.1)"],
                 ["medical", "Tibbi sığorta (67.2)"], ["property_tax", "Əmlak vergisi (68.5)"],
                 ["penalty", "Cərimə (68.4)"], ["other_tax", "Digər (68.6)"]];
  return `<h2>Ödənişlər</h2><div class="toolbar noprint"><button class="btn small" id="addTaxRow">+ Sətir</button></div>
  <div class="panel"><table class="grid lines" id="txTbl"><thead><tr><th>Vergi növü</th><th class="num">Məbləğ</th><th>Qeyd</th><th></th></tr></thead>
  <tbody>${(rows.length ? rows : [{}]).map(r =>
    `<tr><td><select data-k="kind">${kinds.map(k => `<option value="${k[0]}" ${k[0] === r.kind ? "selected" : ""}>${esc(k[1])}</option>`).join("")}</select></td>
     <td><input type="number" step="0.01" data-k="amount" value="${r.amount || ""}" class="rt"></td>
     <td><input type="text" data-k="note" value="${esc(r.note || "")}"></td>
     <td><button class="btn small danger rm">✕</button></td></tr>`).join("")}</tbody></table></div>`;
}

async function saveDoc(type, id, post) {
  const conf = DOCCONF[type] || {};
  const data = {};
  (conf.head || []).forEach(f => {
    const e = $("#f_" + f[0]); if (!e) return;
    let v = f[2] === "bool" ? e.checked : e.value;
    if (f[2] === "pct") v = Number(v || 0) / 100;
    else if (f[2] === "m" || f[2] === "n") v = Number(v || 0);
    else if (["wh", "bank", "cash", "emp", "fa", "party"].includes(f[2])) v = v ? Number(v) : null;
    if (v !== "" && v !== null) data[f[0]] = v;
  });
  if (conf.lines) data.lines = collectLines(conf);
  if (conf.rows && conf.rows.mode === "payroll") {
    const pr = collectPayRows();
    if (pr.length) data.rows = pr;
  }
  if (conf.rows && conf.rows.mode === "payrollpay") {
    data.rows = $$("#ppTbl tbody tr").map(tr => ({
      emp_id: Number((tr.querySelector('[data-k="emp_id"]') || {}).value || 0) || null,
      net: Number((tr.querySelector('[data-k="net"]') || {}).value || 0),
    })).filter(r => r.emp_id && r.net);
  }
  if (conf.rows && conf.rows.mode === "tax") {
    data.rows = $$("#txTbl tbody tr").map(tr => ({
      kind: (tr.querySelector('[data-k="kind"]') || {}).value,
      amount: Number((tr.querySelector('[data-k="amount"]') || {}).value || 0),
      note: (tr.querySelector('[data-k="note"]') || {}).value,
    })).filter(r => r.amount);
  }
  const payload = {
    id: id || null, doc_type: type, number: $("#h_number").value,
    doc_date: $("#h_date").value, org_id: Number($("#h_org").value),
    party_id: Number($("#h_party").value) || null,
    comment: $("#h_comment").value, data,
  };
  try {
    const r = await api("/api/document", payload);
    if (post) {
      await api(`/api/document/post/${r.id}`, {});
      toast("Sənəd keçirildi", "ok");
    } else toast("Yadda saxlanıldı", "ok");
    closeModal();
    await refresh();
    go(S.route.k, S.route.p);
  } catch (e) { toast(e.message, "err"); }
}

/* ============================ HESABATLAR ============================ */
async function viewReport(p) {
  const meta = S.boot.reports.find(r => r.id === p.id);
  if (!meta) throw new Error("Hesabat tapılmadı");
  const def = {date_from: S.from, date_to: S.to};
  let html = `<h1>${esc(meta.name)}</h1><div class="sub">${esc(meta.section)}</div>
    <div class="toolbar noprint" id="rParams">`;
  meta.params.forEach(pr => {
    if (pr.type === "date") html += `<label>${esc(pr.label)}: <input type="date" id="p_${pr.id}" value="${esc(def[pr.id] || "")}"></label>`;
    else if (pr.type === "account") html += `<label>${esc(pr.label)}: <select id="p_${pr.id}">${accOptions("51")}</select></label>`;
    else if (pr.type === "party") html += `<label>${esc(pr.label)}: <select id="p_${pr.id}">${optList(S.boot.counterparties, "name", "id", "", "—")}</select></label>`;
    else if (pr.type === "dim") html += `<label>${esc(pr.label)}: <select id="p_${pr.id}">` +
      Object.keys(S.boot.dims).map(k => `<option value="${k}" ${k === "party" ? "selected" : ""}>${esc(S.boot.dims[k])}</option>`).join("") + "</select></label>";
  });
  html += `<button class="btn primary" id="rRun">Hesabatı qur</button>
    <button class="btn" id="rXls">⬇ Excel</button><button class="btn" id="rPrint">🖨 Çap</button></div>
    <div id="rOut"><div class="sub">Parametrləri seçib "Hesabatı qur" düyməsini basın.</div></div>`;
  $("#view").innerHTML = html;
  const run = async () => {
    const q = {};
    meta.params.forEach(pr => { const e = $("#p_" + pr.id); if (e) q[pr.id] = e.value; });
    q.org_id = S.org;
    const rep = await api("/api/report/" + meta.id, q);
    $("#rOut").innerHTML = renderReport(meta.id, rep);
  };
  $("#rRun").onclick = run;
  $("#rXls").onclick = () => {
    const qs = meta.params.map(pr => { const e = $("#p_" + pr.id); return e ? `${pr.id}=${encodeURIComponent(e.value)}` : ""; })
      .filter(Boolean).join("&");
    window.location = `/api/export/report/${meta.id}?org=${S.org}&${qs}`;
  };
  $("#rPrint").onclick = () => window.print();
  await run();
}

function renderReport(id, rep) {
  let h = `<div class="rptitle">${esc(rep.title || "")}</div>`;
  if (rep.balanced !== undefined)
    h += `<div class="ok-flag ${rep.balanced ? "y" : "n"}">${rep.balanced ? "✓ Balans doğrudur" : "✗ Balans pozulub"} ${esc(rep.message || "")}</div>`;
  if (rep.rows && rep.columns) return h + colsTable(rep);
  if (rep.rows && rep.rows.length && rep.rows[0].label !== undefined) {
    h += `<div class="panel"><table class="grid"><thead><tr><th>Göstərici</th><th class="num">Məbləğ (AZN)</th></tr></thead><tbody>`;
    rep.rows.forEach(r => {
      if (r.value === null || r.value === undefined)
        h += `<tr class="sec"><td colspan="2">${esc(r.label)}</td></tr>`;
      else h += `<tr class="${r.bold ? "bold" : ""}"><td style="padding-left:${10 + (r.indent || 0) * 22}px">${esc(r.label)}</td><td class="num">${money(r.value)}</td></tr>`;
    });
    h += `</tbody></table></div>`;
    if (rep.extra) h += `<div class="cards">` + rep.extra.map(e => card(e.label, String(e.value))).join("") + `</div>`;
    return h;
  }
  if (id === "general_ledger" && rep.rows) {
    h += `<div class="panel"><table class="grid"><thead><tr><th>Tarix</th><th>Sənəd</th><th>DT</th><th>DT analitika</th><th>KT</th><th>KT analitika</th><th class="num">Məbləğ</th><th>Qeyd</th></tr></thead><tbody>`;
    rep.rows.forEach(r => h += `<tr><td>${esc(r.date)}</td><td>${esc(r.doc)}</td><td><b>${esc(r.dt)}</b> ${esc(r.dt_name)}</td><td>${esc(r.dt_sub)}</td><td><b>${esc(r.ct)}</b> ${esc(r.ct_name)}</td><td>${esc(r.ct_sub)}</td><td class="num">${money(r.amount)}</td><td>${esc(r.note)}</td></tr>`);
    h += `</tbody><tfoot><tr><td colspan="6">Cəmi</td><td class="num">${money(rep.total)}</td><td></td></tr></tfoot></table></div>`;
    return h;
  }
  if (id === "account_analysis") {
    if (rep.groups && rep.groups.length) {
      h += `<h2>${esc(rep.dim_label)} üzrə</h2><div class="panel"><table class="grid"><thead><tr><th>${esc(rep.dim_label)}</th><th class="num">DT</th><th class="num">KT</th><th class="num">Saldo</th></tr></thead><tbody>`;
      rep.groups.forEach(g => h += `<tr><td>${esc(g.key)}</td><td class="num">${money(g.dt)}</td><td class="num">${money(g.ct)}</td><td class="num">${money(g.saldo)}</td></tr>`);
      h += `</tbody></table></div>`;
    }
    h += `<h2>Keçidlər</h2><div class="panel"><table class="grid"><thead><tr><th>Tarix</th><th>Sənəd</th><th>DT</th><th>KT</th><th class="num">DT məbləğ</th><th class="num">KT məbləğ</th><th>Qeyd</th></tr></thead><tbody>`;
    (rep.rows || []).forEach(r => h += `<tr><td>${esc(r.date)}</td><td>${esc(r.doc)}</td><td>${esc(r.dt)}</td><td>${esc(r.ct)}</td><td class="num">${money(r.dt_amount)}</td><td class="num">${money(r.ct_amount)}</td><td>${esc(r.note)}</td></tr>`);
    h += `</tbody></table></div>`;
    return h;
  }
  if (id === "payroll_report" && rep.rows) {
    const K = [["period", "Dövr"], ["emp_code", "Kod"], ["emp", "İşçi"], ["position", "Vəzifə"], ["gross", "Gross"],
      ["income_tax", "Gəlir v."], ["ss_emp", "S.s. işçi"], ["ss_erp", "S.s. işəg."], ["its_emp", "Tibbi i."],
      ["its_erp", "Tibbi işəg."], ["ui_emp", "İşsiz. i."], ["ui_erp", "İşsiz. işəg."], ["net", "Netto"], ["cost", "Xərc"]];
    h += `<div class="panel"><table class="grid"><thead><tr>` + K.map(k => `<th class="${k[0].length > 5 ? "num" : ""}">${esc(k[1])}</th>`).join("") + `</tr></thead><tbody>`;
    rep.rows.forEach(r => h += `<tr>` + K.map(k => `<td class="${["gross", "income_tax", "ss_emp", "ss_erp", "its_emp", "its_erp", "ui_emp", "ui_erp", "net", "cost"].includes(k[0]) ? "num" : ""}">${["gross", "income_tax", "ss_emp", "ss_erp", "its_emp", "its_erp", "ui_emp", "ui_erp", "net", "cost"].includes(k[0]) ? money(r[k[0]]) : esc(r[k[0]])}</td>`).join("") + `</tr>`);
    h += `</tbody><tfoot><tr><td colspan="4">CƏMİ</td>` + ["gross", "income_tax", "ss_emp", "ss_erp", "its_emp", "its_erp", "ui_emp", "ui_erp", "net", "cost"].map(k => `<td class="num">${money(rep.totals[k])}</td>`).join("") + `</tr></tfoot></table></div>`;
    return h;
  }
  if (id === "cash_report" && rep.rows) {
    h += `<div class="panel"><table class="grid"><thead><tr><th>Tarix</th><th>Sənəd</th><th>Mənbə</th><th>Hesab</th><th>Kontra</th><th class="num">Daxil</th><th class="num">Xaric</th><th>Qeyd</th></tr></thead><tbody>`;
    rep.rows.forEach(r => h += `<tr><td>${esc(r.date)}</td><td>${esc(r.doc)}</td><td>${esc(r.source)}</td><td>${esc(r.account)}</td><td>${esc(r.counter)}</td><td class="num">${money(r.in)}</td><td class="num">${money(r.out)}</td><td>${esc(r.note)}</td></tr>`);
    h += `</tbody><tfoot><tr><td colspan="5">Cəmi</td><td class="num">${money(rep.totals.in)}</td><td class="num">${money(rep.totals.out)}</td><td></td></tr></tfoot></table></div>`;
    return h;
  }
  if (id === "counterparty_report") {
    if (rep.counterparty) h += `<div class="sub">VÖEN: ${esc(rep.counterparty.tin || "—")}</div>`;
    h += `<div class="panel"><table class="grid"><thead><tr><th>Tarix</th><th>Sənəd</th><th>DT</th><th>KT</th><th class="num">Bizə borc</th><th class="num">Borcumuz</th><th class="num">Saldo</th><th>Qeyd</th></tr></thead><tbody>`;
    (rep.rows || []).forEach(r => h += `<tr><td>${esc(r.date)}</td><td>${esc(r.doc)}</td><td>${esc(r.dt)}</td><td>${esc(r.ct)}</td><td class="num">${money(r.debit)}</td><td class="num">${money(r.credit)}</td><td class="num">${money(r.saldo)}</td><td>${esc(r.note)}</td></tr>`);
    if (rep.totals && rep.rows && rep.rows.length) h += `</tbody><tfoot><tr><td colspan="4">Cəmi</td><td class="num">${money(rep.totals.debit)}</td><td class="num">${money(rep.totals.credit)}</td><td class="num">${money(rep.totals.saldo)}</td><td></td></tr></tfoot>`;
    else h += `</tbody>`;
    h += `</table></div>`;
    return h;
  }
  if ((id === "debtors_creditors" || id === "stock_report" || id === "fixed_assets") && rep.rows) {
    const map = {
      debtors_creditors: [["code", "Hesab"], ["label", "Təyinat"], ["debtor", "Debitor"], ["creditor", "Kreditor"]],
      stock_report: [["code", "Kod"], ["name", "Ad"], ["unit", "Vahid"], ["in", "Daxil"], ["out", "Xaric"], ["qty", "Qalıq"], ["cost", "Maya"], ["value", "Dəyər"]],
      fixed_assets: [["code", "Kod"], ["name", "Ad"], ["inv_no", "Inv.№"], ["group", "Qrup"], ["start", "Tarix"], ["months", "Ay"], ["status", "Vəziyyət"], ["cost", "Dəyər"], ["accumulated", "Amort."], ["residual", "Qalıq"], ["monthly", "Aylıq"]],
    }[id];
    h += `<div class="panel"><table class="grid"><thead><tr>` + map.map(c => `<th class="${c[0] === "code" || c[0] === "name" || c[0] === "label" ? "" : "num"}">${esc(c[1])}</th>`).join("") + `</tr></thead><tbody>`;
    rep.rows.forEach(r => h += `<tr>` + map.map(c => {
      const isNum = !["code", "name", "label", "unit", "inv_no", "group", "start", "status"].includes(c[0]);
      return `<td class="${isNum ? "num" : ""}">${isNum ? money(r[c[0]]) : esc(r[c[0]])}</td>`;
    }).join("") + `</tr>`);
    if (rep.totals) h += `</tbody><tfoot><tr><td colspan="${map.length - Object.keys(rep.totals).length}">CƏMİ</td>` +
      map.slice(-Object.keys(rep.totals).length).map(c => `<td class="num">${money(rep.totals[c[0]])}</td>`).join("") + `</tr></tfoot>`;
    else h += `</tbody>`;
    h += `</table></div>`;
    return h;
  }
  return h + `<div class="panel"><pre style="padding:10px">${esc(JSON.stringify(rep, null, 2))}</pre></div>`;
}

function colsTable(rep) {
  const C = rep.columns;
  let h = `<div class="panel"><table class="grid"><thead>`;
  h += `<tr><th colspan="2">Hesab</th><th colspan="2" class="ctr">Dövrün əvvəlinə</th><th colspan="2" class="ctr">Dövrün dövriyyəsi</th><th colspan="2" class="ctr">Dövrün sonuna</th></tr>`;
  h += `<tr>` + C.map(c => `<th class="${c.type === "money" ? "num" : ""}">${esc(c.label)}</th>`).join("") + `</tr></thead><tbody>`;
  rep.rows.forEach(r => {
    h += `<tr>` + C.map(c => c.type === "money"
      ? `<td class="num">${r[c.key] ? money(r[c.key]) : ""}</td>`
      : `<td>${esc(r[c.key])}</td>`).join("") + `</tr>`;
  });
  const T = rep.totals;
  h += `</tbody><tfoot><tr><td></td><td>CƏMİ</td>` +
    C.filter(c => c.type === "money").map(c => `<td class="num">${money(T[c.key])}</td>`).join("") +
    `</tr></tfoot></table></div>`;
  return h;
}

/* ============================ İSTİNAD KİTABLARI ============================ */
const REFS = {
  counterparties: {title: "Kontragentlər", cols: [["code", "Kod"], ["name", "Ad"], ["tin", "VÖEN"],
    ["kind", "Növ"], ["phone", "Telefon"], ["email", "E-poçt"], ["address", "Ünvan"],
    ["bank_name", "Bank"], ["iban", "IBAN"]],
    fields: [["code", "Kod", "txt"], ["name", "Ad", "txt"], ["tin", "VÖEN", "txt"],
      ["kind", "Növ", "sel", [["both", "Həm müştəri, həm təchizatçı"], ["supplier", "Təchizatçı"], ["customer", "Müştəri"]]],
      ["phone", "Telefon", "txt"], ["email", "E-poçt", "txt"], ["address", "Ünvan", "txt"],
      ["bank_name", "Bank", "txt"], ["iban", "IBAN", "txt"]]},
  items: {title: "Nomenklatura", cols: [["code", "Kod"], ["name", "Ad"], ["unit", "Vahid"],
    ["kind", "Növ"], ["price_minor", "Satış qiyməti"], ["cost_minor", "Maya dəyəri"]],
    fields: [["code", "Kod", "txt"], ["name", "Ad", "txt"], ["unit", "Vahid", "txt"],
      ["kind", "Növ", "sel", [["goods", "Mal"], ["material", "Material"], ["product", "Hazır məhsul"],
        ["service", "Xidmət"], ["fixed_asset", "Əsas vəsait"]]],
      ["price_minor", "Satış qiyməti (AZN)", "m"], ["cost_minor", "Maya dəyəri (AZN)", "m"]]},
  employees: {title: "İşçilər", cols: [["code", "Kod"], ["name", "Ad"], ["fin", "FİN"],
    ["position", "Vəzifə"], ["department", "Şöbə"], ["salary_minor", "Maaş"], ["work_type", "İş yeri"], ["hire_date", "Qəbul"]],
    fields: [["code", "Kod", "txt"], ["name", "Ad", "txt"], ["fin", "FİN", "txt"], ["tin", "VÖEN", "txt"],
      ["position", "Vəzifə", "txt"], ["department", "Şöbə", "txt"], ["salary_minor", "Maaş (AZN)", "m"],
      ["work_type", "İş yeri", "sel", [["main", "Əsas"], ["secondary", "Əlavə"]]],
      ["sector", "Sektor", "sel", [["private_non_oil", "Qeyri-dövlət"], ["state_oil", "Dövlət / neft-qaz"]]],
      ["hire_date", "Qəbul tarixi", "date"], ["fire_date", "İşdən çıxma", "date"], ["bank_card", "Kart №", "txt"]]},
  fixed_assets: {title: "Əsas vəsait kartları", cols: [["code", "Kod"], ["name", "Ad"], ["inv_no", "Inv.№"],
    ["group_code", "Hesab"], ["cost_minor", "Dəyər"], ["useful_months", "Ay"],
    ["monthly_minor", "Aylıq amort."], ["accumulated_minor", "Yığılıb"], ["status", "Vəziyyət"]],
    fields: [["name", "Ad", "txt"], ["inv_no", "İnventar №", "txt"], ["group_code", "Hesab (qrup)", "acc"],
      ["cost_minor", "İlkin dəyər (AZN)", "m"], ["useful_months", "Faydalı müddət (ay)", "n"],
      ["monthly_minor", "Aylıq amortizasiya (AZN)", "m"], ["depr_account", "Amortizasiya hesabı", "acc"],
      ["expense_account", "Xərc hesabı", "acc"], ["start_date", "İstismara verilib", "date"],
      ["status", "Vəziyyət", "sel", [["active", "İstismardadır"], ["sold", "Satılıb"], ["written_off", "Silinib"]]]]},
  warehouses: {title: "Anbarlar", cols: [["code", "Kod"], ["name", "Ad"], ["address", "Ünvan"]],
    fields: [["code", "Kod", "txt"], ["name", "Ad", "txt"], ["address", "Ünvan", "txt"]]},
  bank_accounts: {title: "Bank hesabları", cols: [["code", "Kod"], ["name", "Ad"], ["iban", "IBAN"],
    ["bank_name", "Bank"], ["currency", "Valyuta"], ["account_code", "Hesab"]],
    fields: [["code", "Kod", "txt"], ["name", "Ad", "txt"], ["iban", "IBAN", "txt"],
      ["bank_name", "Bank", "txt"], ["currency", "Valyuta", "txt"], ["account_code", "Mühasibat hesabı", "acc"]]},
  cash_desks: {title: "Kassalar", cols: [["code", "Kod"], ["name", "Ad"], ["account_code", "Hesab"]],
    fields: [["code", "Kod", "txt"], ["name", "Ad", "txt"], ["account_code", "Mühasibat hesabı", "acc"]]},
  organizations: {title: "Təşkilatlar", cols: [["code", "Kod"], ["name", "Ad"], ["tin", "VÖEN"],
    ["director", "Rəhbər"], ["accountant", "Baş mühasib"], ["phone", "Telefon"]],
    fields: [["code", "Kod", "txt"], ["name", "Qısa ad", "txt"], ["full_name", "Tam ad", "txt"],
      ["tin", "VÖEN", "txt"], ["address", "Ünvan", "txt"], ["phone", "Telefon", "txt"],
      ["email", "E-poçt", "txt"], ["director", "Rəhbər", "txt"], ["accountant", "Baş mühasib", "txt"],
      ["bank_name", "Bank", "txt"], ["iban", "IBAN", "txt"],
      ["tax_regime", "Vergi rejimi", "sel", [["vat", "ƏDV ödəyicisi"], ["simplified", "Sadələşdirilmiş"]]]]},
  accounts: {title: "Hesablar planı", cols: [["code", "Kod"], ["name", "Ad"], ["type", "Tip"],
    ["kind", "Növ"], ["section", "Bölmə"]],
    fields: [["code", "Kod", "txt"], ["name", "Ad", "txt"],
      ["type", "Tip", "sel", [["A", "Aktiv"], ["P", "Passiv"], ["AP", "Aktiv-passiv"], ["X", "Balansarxası"]]],
      ["kind", "Növ", "sel", [["balance", "Balans"], ["pnl", "Maliyyə nəticələri"], ["offbalance", "Balansarxası"]]],
      ["section", "Bölmə", "txt"]]},
};

async function viewRef(p) {
  const cfg = REFS[p.t];
  if (!cfg) throw new Error("Naməlum kitab");
  const rows = await api("/api/crud/" + p.t);
  let h = `<h1>${esc(cfg.title)}</h1><div class="sub">${rows.length} qeyd</div>
  <div class="toolbar"><button class="btn primary" id="rAdd">+ Əlavə et</button>
    <button class="btn" id="rEdit">Redaktə</button><button class="btn danger" id="rDel">Sil</button>
    <span class="sp"></span><input type="search" id="rFilter" placeholder="Filter..." style="padding:4px 8px;border:1px solid var(--bd);border-radius:3px"></div>
  <div class="panel"><table class="grid"><thead><tr>` +
    cfg.cols.map(c => `<th class="${String(c[0]).endsWith("_minor") ? "num" : ""}">${esc(c[1])}</th>`).join("") +
    `</tr></thead><tbody>` +
    rows.map(r => `<tr data-id="${r.id !== undefined ? r.id : esc(r.code)}">` +
      cfg.cols.map(c => {
        const k = c[0], v = r[k];
        if (String(k).endsWith("_minor")) return `<td class="num">${money((v || 0) / 100)}</td>`;
        if (k === "kind") {
          const m = {both: "hər ikisi", supplier: "təchizatçı", customer: "müştəri", goods: "mal",
            material: "material", product: "məhsul", service: "xidmət", fixed_asset: "əsas vəsait",
            main: "əsas", secondary: "əlavə", active: "aktiv", sold: "satılıb", written_off: "silinib",
            A: "Aktiv", P: "Passiv", AP: "Aktiv-passiv", X: "Balansarxası",
            balance: "Balans", pnl: "M.nəticələri", offbalance: "Balansarxası", vat: "ƏDV", simplified: "Sadələşdirilmiş",
            private_non_oil: "qeyri-dövlət", state_oil: "dövlət"};
          return `<td><span class="tag">${esc(m[v] || v || "")}</span></td>`;
        }
        return `<td>${esc(v)}</td>`;
      }).join("") + `</tr>`).join("") +
    `</tbody></table></div>`;
  $("#view").innerHTML = h;
  const pick = () => {
    const tr = $("table.grid tbody tr.sel");
    if (!tr) { toast("Qeyd seçin", "err"); return null; }
    return rows.find(r => String(r.id !== undefined ? r.id : r.code) === tr.dataset.id);
  };
  $("#rAdd").onclick = () => refForm(p.t, null);
  $("#rEdit").onclick = () => { const r = pick(); if (r) refForm(p.t, r); };
  $("#rDel").onclick = async () => {
    const r = pick(); if (!r) return;
    if (!confirm("Silinsin?")) return;
    try {
      await api("/api/crud", {table: p.t, action: "delete", id: r.id !== undefined ? r.id : r.code});
      toast("Silindi", "ok"); await refresh(); go("ref", p);
    } catch (e) { toast(e.message, "err"); }
  };
  $("#rFilter").oninput = e => {
    const q = e.target.value.toLowerCase();
    $$("table.grid tbody tr").forEach(tr => {
      tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none";
    });
  };
  $$("table.grid tbody tr").forEach(tr => {
    tr.onclick = () => { $$("table.grid tbody tr").forEach(x => x.classList.remove("sel")); tr.classList.add("sel"); };
    tr.ondblclick = () => { const r = rows.find(x => String(x.id !== undefined ? x.id : x.code) === tr.dataset.id); if (r) refForm(p.t, r); };
  });
}
function refForm(t, row) {
  const cfg = REFS[t];
  const isNew = !row;
  row = row || {};
  const body = `<div class="form"><div class="frow">` +
    cfg.fields.map(f => {
      let v = row[f[0]];
      if (String(f[0]).endsWith("_minor")) v = (v || 0) / 100;
      return fieldHtml(f[0], f[1], f[2], f[3], {[f[0]]: v});
    }).join("") + `</div></div>`;
  openModal((isNew ? "Yeni: " : "Redaktə: ") + cfg.title, body,
    `<button class="btn" onclick="closeModal()">Bağla</button><button class="btn primary" id="rfSave">Yadda saxla</button>`);
  $("#rfSave").onclick = async () => {
    const data = {};
    cfg.fields.forEach(f => {
      const e = $("#f_" + f[0]); if (!e) return;
      let v = f[2] === "bool" ? e.checked : e.value;
      if (f[2] === "m") v = Number(v || 0);
      else if (f[2] === "n") v = Number(v || 0);
      data[f[0]] = v;
    });
    try {
      await api("/api/crud", {table: t, action: isNew ? "create" : "update",
        id: row.id !== undefined ? row.id : row.code, data});
      toast("Yadda saxlanıldı", "ok"); closeModal(); await refresh(); go("ref", {t});
    } catch (e) { toast(e.message, "err"); }
  };
}

/* ============================ BAŞLANĞIC QALıQLAR ============================ */
async function viewOpening() {
  const rows = await api("/api/bootstrap");
  const list = (rows.opening || []);
  const accs = leafAccounts();
  let h = `<h1>Başlanğıc qalıqlar</h1>
  <div class="sub">Proqramın başlanğıc tarixinə olan dövriyyə-saldo qalıqları.
    Aktiv hesablara debit, passiv hesablara kredit qalığı yazılır.</div>
  <div class="toolbar"><button class="btn primary" id="oAdd">+ Sətir</button>
    <button class="btn" id="oAutofill">Hesablar planını doldur</button>
    <button class="btn ok" id="oSave">💾 Yadda saxla</button>
    <span class="sp"></span><span id="oCheck"></span></div>
  <div class="panel"><table class="grid lines" id="oTbl"><thead><tr>
    <th style="width:340px">Hesab</th><th class="num">Debit</th><th class="num">Kredit</th><th>Qeyd</th><th></th>
  </tr></thead><tbody>` +
  (list.length ? list : []).map(r => oRow(r)).join("") + `</tbody>
  <tfoot><tr id="oTot"></tr></tfoot></table></div>`;
  $("#view").innerHTML = h;
  bindOpen();
  $("#oAdd").onclick = () => { $("#oTbl tbody").insertAdjacentHTML("beforeend", oRow({})); bindOpen(); };
  $("#oAutofill").onclick = () => {
    const have = new Set($$("#oTbl select[data-k=account]").map(s => s.value));
    accs.filter(a => a.kind !== "offbalance" && !have.has(a.code))
      .forEach(a => $("#oTbl tbody").insertAdjacentHTML("beforeend", oRow({account: a.code})));
    bindOpen();
  };
  $("#oSave").onclick = async () => {
    const rowsOut = $$("#oTbl tbody tr").map(tr => ({
      account: (tr.querySelector('[data-k="account"]') || {}).value || "",
      dt: Number((tr.querySelector('[data-k="dt"]') || {}).value || 0),
      ct: Number((tr.querySelector('[data-k="ct"]') || {}).value || 0),
      note: (tr.querySelector('[data-k="note"]') || {}).value || "",
    })).filter(r => r.account && (r.dt || r.ct));
    try {
      const r = await api("/api/opening", {org_id: S.org, rows: rowsOut});
      $("#oCheck").innerHTML = r.check.balanced
        ? `<span class="badge p">Balans doğrudur: ${money(r.check.asset / 100)}</span>`
        : `<span class="badge d">Fərq: ${money(r.check.diff / 100)}</span>`;
      toast("Yadda saxlanıldı", "ok");
    } catch (e) { toast(e.message, "err"); }
  };
}
function oRow(r) {
  return `<tr><td><select data-k="account"><option value=""></option>` +
    leafAccounts().map(a => `<option value="${a.code}" ${a.code === r.account ? "selected" : ""}>${esc(a.code + " " + a.name)}</option>`).join("") +
    `</select></td>
    <td><input type="number" step="0.01" data-k="dt" value="${r.dt ? (r.dt / 100) : ""}" class="rt"></td>
    <td><input type="number" step="0.01" data-k="ct" value="${r.ct ? (r.ct / 100) : ""}" class="rt"></td>
    <td><input type="text" data-k="note" value="${esc(r.note || "")}"></td>
    <td><button class="btn small danger rm">✕</button></td></tr>`;
}
function bindOpen() {
  $$("#oTbl .rm").forEach(b => b.onclick = () => { b.closest("tr").remove(); oTot(); });
  $$("#oTbl input").forEach(e => e.oninput = oTot);
  oTot();
}
function oTot() {
  let d = 0, c = 0;
  $$("#oTbl tbody tr").forEach(tr => {
    d += Number((tr.querySelector('[data-k="dt"]') || {}).value || 0);
    c += Number((tr.querySelector('[data-k="ct"]') || {}).value || 0);
  });
  const t = $("#oTot");
  if (t) t.innerHTML = `<td>CƏMİ</td><td class="num">${money(d)}</td><td class="num">${money(c)}</td>
    <td class="${Math.abs(d - c) < 0.005 ? "" : "num"}">${Math.abs(d - c) < 0.005 ? '<span class="badge p">Bərabərdir</span>' : '<span class="badge d">Fərq: ' + money(d - c) + "</span>"}</td><td></td>`;
}

/* ============================ İDXAL ============================ */
async function viewImport() {
  const tg = S.boot.import_targets;
  let h = `<h1>Məlumat idxalı</h1>
  <div class="sub">.txt, .csv və .xlsx fayllarını yapışdırın və ya seçin.
    Kodlaşdırma (UTF-8 / CP1251), ayırıcı (; , TAB) və sütun adları avtomatik tanınır.</div>
  <div class="form"><div class="frow">
    <div class="f"><label>Nə idxal olunur</label><select id="iTarget">` +
    Object.keys(tg).map(k => `<option value="${k}">${esc(tg[k].name)}</option>`).join("") +
    `</select></div>
    <div class="f"><label>Fayl</label><input type="file" id="iFile" accept=".txt,.csv,.xlsx,.xlsm"></div>
    <div class="f"><label>Əməliyyat növü (əməliyyat idxalında)</label><select id="iDocType">` +
    Object.keys(S.boot.doc_types).map(t => `<option value="${t}">${esc(S.boot.doc_types[t].name)}</option>`).join("") +
    `</select></div>
    <div class="f"><label>Mövcudları əvəz et</label><input type="checkbox" id="iReplace"></div>
  </div>
  <div class="hint" id="iCols"></div>
  <div class="f w100" style="margin-top:8px"><label>Məlumat (birinci sətir başlıq olmalıdır)</label>
    <textarea id="iText" rows="10" style="width:100%;font-family:var(--mono);font-size:12px" placeholder="Kod;Ad;VÖEN&#10;1;ABC MMC;1234567891"></textarea></div>
  <div class="toolbar" style="margin-top:8px"><button class="btn" id="iDetect">Tanı</button>
    <button class="btn primary" id="iRun">⬆ İdxal et</button><span id="iInfo"></span></div>
  </div><div id="iOut"></div>`;
  $("#view").innerHTML = h;
  const showCols = () => { $("#iCols").textContent = "Gözlənilən sütunlar: " + (tg[$("#iTarget").value] || {}).columns; };
  $("#iTarget").onchange = showCols; showCols();
  $("#iFile").onchange = e => {
    const f = e.target.files[0]; if (!f) return;
    const rd = new FileReader();
    rd.onload = () => {
      if (f.name.toLowerCase().endsWith(".xlsx")) { $("#iText").value = ""; $("#iFile").dataset.b64 = rd.result.split(",")[1]; toast("Excel faylı yükləndi"); }
      else $("#iText").value = rd.result;
    };
    if (f.name.toLowerCase().endsWith(".xlsx")) rd.readAsDataURL(f); else rd.readAsText(f, "utf-8");
  };
  const b64 = () => $("#iFile").dataset.b64 || "";
  $("#iDetect").onclick = async () => {
    const r = await api("/api/import/detect",
      b64() ? {raw_b64: b64()} : {text: $("#iText").value});
    $("#iInfo").innerHTML = `Aşkar edildi: ${r.rows} sətir, ${r.columns} sütun, ayırıcı "${r.delimiter === "\t" ? "TAB" : esc(r.delimiter)}", kodlaşdırma ${esc(r.encoding)}`;
    $("#iOut").innerHTML = `<div class="panel"><table class="grid"><thead><tr>` +
      (r.header || []).map(x => `<th>${esc(x)}</th>`).join("") + `</tr></thead><tbody>` +
      (r.sample || []).slice(1).map(s => `<tr>` + s.map(x => `<td>${esc(x)}</td>`).join("") + `</tr>`).join("") +
      `</tbody></table></div>`;
  };
  $("#iRun").onclick = async () => {
    const body = {target: $("#iTarget").value, text: $("#iText").value,
                  org_id: S.org, replace: $("#iReplace").checked,
                  doc_type: $("#iDocType").value};
    if (b64()) { body.raw_b64 = b64(); body.text = ""; }
    try {
      const r = await api("/api/import/run", body);
      let m = `Əlavə: ${r.inserted || r.created || 0}, Yeniləndi: ${r.updated || 0}`;
      if (r.skipped) m += `, Buraxıldı: ${r.skipped}`;
      if (r.errors && r.errors.length) m += " · Xətalar: " + r.errors.slice(0, 5).join(" | ");
      $("#iInfo").innerHTML = `<b>${esc(m)}</b>`;
      toast(r.error || m, r.error ? "err" : "ok");
      await refresh();
    } catch (e) { toast(e.message, "err"); }
  };
}

/* ============================ ƏMƏK HAQQI KALKULYATORU ============================ */
async function viewPayrollCalc() {
  $("#view").innerHTML = `<h1>Əmək haqqı kalkulyatoru</h1>
  <div class="sub">Azərbaycan Vergi Məcəlləsinə əsasən bütün tutulmaların hesablanması</div>
  <div class="form"><div class="frow">
    <div class="f"><label>Aylıq gəlir (gross, AZN)</label><input type="number" id="pcGross" value="1500" step="0.01"></div>
    <div class="f"><label>İl</label><select id="pcYear">` +
    [2025, 2026, 2027, 2028].map(y => `<option value="${y}" ${y === 2026 ? "selected" : ""}>${y}</option>`).join("") +
    `</select></div>
    <div class="f"><label>Profil</label><select id="pcProf">
      <option value="private_non_oil">Qeyri-dövlət / neft-qaz olmayan</option>
      <option value="state_oil">Dövlət / neft-qaz</option></select></div>
    <div class="f"><label>İş yeri</label><select id="pcWt"><option value="main">Əsas</option><option value="secondary">Əlavə</option></select></div>
    <button class="btn primary" id="pcGo" style="align-self:flex-end">Hesabla</button>
  </div></div><div id="pcOut"></div>`;
  const run = async () => {
    const r = await api("/api/payroll/preview", {
      year: Number($("#pcYear").value), profile: $("#pcProf").value,
      rows: [{gross: Number($("#pcGross").value), work_type: $("#pcWt").value}]});
    const c = r.rows[0];
    const L = [["gross", "Hesablanmış əmək haqqı (gross)"], ["taxable", "Vergiyə cəlb olunan məbləğ"],
      ["income_tax", "Gəlir vergisi (işçinin)"], ["ss_emp", "Sosial sığorta (işçi 3%/10%)"],
      ["its_emp", "İcbari tibbi sığorta (işçi)"], ["ui_emp", "İşsizlikdən sığorta (işçi)"],
      ["total_emp", "İşçidən tutulanların cəmi"], ["net", "NETTO (ələ keçən)"],
      ["ss_erp", "Sosial sığorta (işəgötürən)"], ["its_erp", "Tibbi sığorta (işəgötürən)"],
      ["ui_erp", "İşsizlikdən sığorta (işəgötürən)"], ["total_erp", "İşəgötürən ayırmalarının cəmi"],
      ["cost", "Ümumi xərc (işəgötürən üçün)"]];
    $("#pcOut").innerHTML = `<div class="panel"><table class="grid"><tbody>` +
      L.map(k => `<tr class="${["net", "cost", "total_emp", "total_erp"].includes(k[0]) ? "bold" : ""}">
        <td>${esc(k[1])}</td><td class="num">${money(c[k[0]])}</td></tr>`).join("") +
      `</tbody></table></div><div class="panel" style="padding:10px"><b>Tətbiq olunan dərəcələr:</b><ul style="margin:6px 0 0 18px">` +
      r.rate_table.map(x => `<li>${esc(x)}</li>`).join("") + `</ul></div>`;
  };
  $("#pcGo").onclick = run;
  await run();
}

/* ============================ TƏNZİMLƏMƏLƏR ============================ */
async function viewSettings() {
  const st = S.boot.settings;
  const G = [
    ["Ümumi", [["company_name", "Şirkətin adı", "txt"], ["base_currency", "Valyuta", "txt"],
      ["default_org", "Defolt təşkilat", "txt"]]],
    ["ƏDV və vergilər", [["vat_rate", "ƏDV dərəcəsi (0.18)", "txt"], ["vat_input_account", "Alınmış ƏDV hesabı", "acc"],
      ["vat_output_account", "Ödənilməli ƏDV hesabı", "acc"], ["profit_tax_rate", "Mənfəət vergisi dərəcəsi", "txt"],
      ["profit_tax_account", "Mənfəət vergisi hesabı", "acc"], ["profit_result_account", "Maliyyə nəticəsi hesabı", "acc"],
      ["retained_earnings_account", "Bölüşdürülməmiş mənfəət hesabı", "acc"]]],
    ["Əmək haqqı", [["payroll_profile", "Defolt profil", "txt"], ["salary_account", "İşçilərlə hesablaşma", "acc"],
      ["salary_expense_account", "Əmək haqqı xərci", "acc"], ["income_tax_account", "Gəlir vergisi", "acc"],
      ["social_ins_account", "Sosial sığorta", "acc"], ["unemployment_ins_account", "İşsizlikdən sığorta", "acc"],
      ["medical_ins_account", "Tibbi sığorta", "acc"]]],
    ["Alış / satış", [["supplier_account", "Təchizatçılar", "acc"], ["customer_account", "Alıcılar", "acc"],
      ["purchase_goods_account", "Alınan mallar", "acc"], ["purchase_materials_account", "Alınan materiallar", "acc"],
      ["purchase_service_account", "Alınan xidmətlər", "acc"], ["sales_account", "Satış", "acc"],
      ["cost_account", "Maya dəyəri", "acc"]]],
    ["Pul və əsas vəsaitlər", [["cash_account", "Kassa", "acc"], ["bank_account", "Bank", "acc"],
      ["fa_account", "Əsas vəsaitlər", "acc"], ["fa_capex_account", "Kapital qoyuluşları", "acc"],
      ["fa_depr_account", "Amortizasiya", "acc"], ["fa_depr_expense_account", "Amortizasiya xərci", "acc"]]],
  ];
  let h = `<h1>Tənzimləmələr</h1>
  <div class="sub">Uçot siyasəti və hesabların uyğunlaşdırılması. Dəyişikliklər dərhal tətbiq olunur.</div>`;
  G.forEach(g => {
    h += `<h2>${esc(g[0])}</h2><div class="form"><div class="frow">` +
      g[1].map(f => fieldHtml(f[0], f[1], f[2], null, {[f[0]]: st[f[0]]})).join("") + `</div></div>`;
  });
  h += `<div class="toolbar"><button class="btn primary" id="sSave">💾 Yadda saxla</button>
    <span class="sp"></span>
    <button class="btn danger" id="sWipe">Bazanı təmizlə (demo olmadan)</button></div>`;
  $("#view").innerHTML = h;
  $("#sSave").onclick = async () => {
    const out = {};
    G.forEach(g => g[1].forEach(f => { const e = $("#f_" + f[0]); if (e) out[f[0]] = e.value; }));
    await api("/api/settings", {settings: out});
    toast("Yadda saxlanıldı", "ok"); await refresh();
  };
  $("#sWipe").onclick = () => toast("Baza faylını silmək üçün proqramı bağlayıb data/ qovluğunu təmizləyin.", "info");
}

/* ============================ ümumi ============================ */
async function refresh() {
  S.boot = await api("/api/bootstrap");
  const os = $("#orgSelect");
  os.innerHTML = S.boot.organizations.map(o => `<option value="${o.id}">${esc(o.name)}</option>`).join("");
  os.value = S.boot.settings.default_org || (S.boot.organizations[0] || {}).id;
  S.org = Number(os.value);
  renderNav();
}
$("#orgSelect").onchange = e => { S.org = Number(e.target.value); go(S.route.k, S.route.p); };
$("#btnRefresh").onclick = async () => { await refresh(); go(S.route.k, S.route.p); };
$("#periodMonth").onclick = () => { S.from = monthStart(); S.to = today(); $("#dateFrom").value = S.from; $("#dateTo").value = S.to; go(S.route.k, S.route.p); };
$("#periodYear").onclick = () => { S.from = yearStart(); S.to = today(); $("#dateFrom").value = S.from; $("#dateTo").value = S.to; go(S.route.k, S.route.p); };
$("#dateFrom").onchange = e => { S.from = e.target.value; go(S.route.k, S.route.p); };
$("#dateTo").onchange = e => { S.to = e.target.value; go(S.route.k, S.route.p); };
$("#btnDemo").onclick = async () => {
  if (!confirm("Nümunə məlumat bazası yaradılsın? (mövcud sənədlər varsa, əlavə edilməyəcək)")) return;
  try { const r = await api("/api/demo", {}); toast("Nümunə bazası yaradıldı: " + r.stats.documents + " sənəd", "ok"); await refresh(); go("dashboard"); }
  catch (e) { toast(e.message, "err"); }
};

/* ============================ start ============================ */
(async function init() {
  try {
    await refresh();
    S.from = yearStart(); S.to = today();
    $("#dateFrom").value = S.from; $("#dateTo").value = S.to;
    go("dashboard");
  } catch (e) {
    $("#view").innerHTML = errBox(e);
  }
})();
