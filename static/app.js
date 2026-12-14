"use strict";

// ------------------------------------------------------------ utilidades
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const brl = (centavos) => (centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const num = (n) => (n == null ? "" : n.toLocaleString("pt-BR", { maximumFractionDigits: 3 }));
const dataBR = (iso) => iso.split("-").reverse().join("/");
const semAcento = (s) => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const soma = (lista, f) => lista.reduce((t, x) => t + f(x), 0);
const unicos = (lista) => [...new Set(lista)].sort((a, b) => a.localeCompare(b, "pt-BR"));
const hojeISO = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };

let E = null;          // estado vindo do servidor
let P = new Map();     // produtos por id
let aba = "painel";

async function api(metodo, url, corpo) {
  let r;
  try {
    r = await fetch(url, { method: metodo, headers: { "Content-Type": "application/json" }, body: corpo ? JSON.stringify(corpo) : undefined });
  } catch {
    throw new Error("Sem resposta do sistema. A janela do iniciar.bat ainda está aberta?");
  }
  const j = await r.json();
  if (!r.ok) throw new Error(j.erro || "Falha na operação.");
  return j;
}

let tAviso;
function avisar(texto, erro = false) {
  const a = $("#aviso");
  (document.querySelector("dialog[open]") || document.body).appendChild(a);
  a.textContent = texto;
  a.className = erro ? "erro" : "";
  a.style.display = "block";
  clearTimeout(tAviso);
  tAviso = setTimeout(() => (a.style.display = "none"), erro ? 6000 : 2500);
}

async function tentar(f, ok) {
  try {
    await f();
    if (ok) avisar(ok);
    return true;
  } catch (e) {
    avisar(e.message, true);
    return false;
  }
}

async function carregar() {
  E = await api("GET", "/api/estado");
  P = new Map(E.produtos.map((p) => [p.id, p]));
  $("#dlProdutos").innerHTML = unicos(E.produtos.map((p) => p.nome)).map((n) => `<option value="${esc(n)}">`).join("");
  $("#dlMercados").innerHTML = unicos(E.compras.map((c) => c.mercado)).map((n) => `<option value="${esc(n)}">`).join("");
  $("#dlCategorias").innerHTML = categorias().map((n) => `<option value="${esc(n)}">`).join("");
  desenhar();
}

const categorias = () => unicos(E.produtos.map((p) => p.categoria));
const produtoPorNome = (nome) => E.produtos.find((p) => semAcento(p.nome) === semAcento(nome.trim()));

function opcoes(select, itens, todos, padrao) {
  const atual = select.dataset.pronto ? select.value : padrao;
  select.innerHTML = (todos ? `<option value="">${todos}</option>` : "") + itens.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join("");
  if ([...select.options].some((o) => o.value === atual)) select.value = atual;
  select.dataset.pronto = "1";
}

// ------------------------------------------------------------ ciclos
function cicloDe(iso) {
  let [a, m, d] = iso.split("-").map(Number);
  if (d < E.config.dia_inicio) { m -= 1; if (m === 0) { m = 12; a -= 1; } }
  return `${a}-${String(m).padStart(2, "0")}-${String(E.config.dia_inicio).padStart(2, "0")}`;
}
function fimCiclo(inicio) {
  const [a, m, d] = inicio.split("-").map(Number);
  return new Date(Date.UTC(a, m, d - 1)).toISOString().slice(0, 10);
}
const nomeCiclo = (i) => `${dataBR(i).slice(0, 5)} a ${dataBR(fimCiclo(i))}`;
const emAndamento = (i) => i === cicloDe(hojeISO());
const ciclos = () => unicos(E.compras.map((c) => cicloDe(c.data))); // ordem crescente
const porCiclo = (i) => E.compras.filter((c) => cicloDe(c.data) === i);
const opcoesCiclo = () => ciclos().reverse().map((i) => [i, `${nomeCiclo(i)} (${porCiclo(i).length} itens)`]);

/** Ciclos encerrados e com registros suficientes (ignora os que têm só alguns dias anotados). */
function ciclosCompletos() {
  const todos = ciclos();
  if (!todos.length) return [];
  const ultimaData = E.compras.reduce((m, c) => (c.data > m ? c.data : m), "");
  const qtds = todos.map((i) => porCiclo(i).length).sort((a, b) => a - b);
  const mediana = qtds[Math.floor(qtds.length / 2)];
  return todos.filter((i) => fimCiclo(i) <= ultimaData && porCiclo(i).length >= mediana / 2);
}
const cicloBase = () => ciclosCompletos().at(-1) || ciclos().at(-1) || "";

// ------------------------------------------------------------ painel
function barras(pares) {
  if (!pares.length) return `<p class="dica">Sem compras neste ciclo.</p>`;
  const max = Math.max(...pares.map((p) => p[1]));
  const total = soma(pares, (p) => p[1]);
  return pares.map(([n, v]) => `<div class="barra" data-balao="${esc(n)}: ${brl(v)} (${Math.round((v / total) * 100)}%)">
      <span>${esc(n)}</span><span><i style="width:${(v / max) * 100}%"></i></span><em>${brl(v)}</em></div>`).join("");
}
function agrupar(compras, f) {
  const m = new Map();
  for (const c of compras) m.set(f(c), (m.get(f(c)) || 0) + c.valor);
  return [...m].sort((a, b) => b[1] - a[1]);
}

function desenharPainel() {
  const lista = ciclos();
  const hoje = cicloDe(hojeISO());
  opcoes($("#pCiclo"), opcoesCiclo(), null, lista.includes(hoje) ? hoje : cicloBase());
  if (document.activeElement !== $("#pOrcamento")) $("#pOrcamento").value = num(E.config.orcamento / 100).replace(/\./g, "");
  const sel = $("#pCiclo").value;
  const doCiclo = porCiclo(sel);
  const total = soma(doCiclo, (c) => c.valor);
  const saldo = E.config.orcamento - total;
  const atual = cicloDe(hojeISO());
  const gastoAtual = soma(porCiclo(atual), (c) => c.valor);
  const encerrados = ciclosCompletos().slice(-3);
  const parcial = !encerrados.includes(sel) && !ciclosCompletos().includes(sel);
  const media = encerrados.length ? soma(encerrados, (i) => soma(porCiclo(i), (c) => c.valor)) / encerrados.length : 0;

  $("#pCartoes").innerHTML = `
    <div class="cartao"><span>Gasto no ciclo selecionado</span><b>${brl(total)}</b><small>${doCiclo.length} itens${parcial ? (emAndamento(sel) ? " · em andamento" : " · registros incompletos") : ""}</small></div>
    <div class="cartao"><span>${saldo >= 0 ? "Sobrou do orçamento" : "Passou do orçamento"}</span><b class="${saldo >= 0 ? "pos" : "neg"}">${saldo >= 0 ? "✓" : "⚠"} ${brl(Math.abs(saldo))}</b><small>orçamento ${brl(E.config.orcamento)}</small></div>
    <div class="cartao"><span>Ciclo de hoje</span><b>${brl(gastoAtual)}</b><small>${nomeCiclo(atual)}</small></div>
    <div class="cartao"><span>Média dos últimos ${encerrados.length} ciclos completos</span><b>${brl(media)}</b></div>`;

  const ultimos = lista.slice(-12);
  const totais = ultimos.map((i) => soma(porCiclo(i), (c) => c.valor));
  const max = Math.max(E.config.orcamento, ...totais, 1) * 1.12;
  $("#gCiclos").innerHTML = `<div class="colunas">
      ${E.config.orcamento ? `<div class="meta" style="bottom:${(E.config.orcamento / max) * 100}%"><span>orçamento</span></div>` : ""}
      ${ultimos.map((i, n) => `<div class="coluna ${i === sel ? "sel" : ""}" data-ciclo="${i}" data-balao="${nomeCiclo(i)}${emAndamento(i) ? " (em andamento)" : ""}&#10;${brl(totais[n])}">
        <em>${brl(totais[n])}</em><i style="height:${(totais[n] / max) * 100}%"></i></div>`).join("")}
    </div><div class="eixo">${ultimos.map((i) => `<div>${dataBR(i).slice(0, 5)}/${i.slice(2, 4)}</div>`).join("")}</div>`;

  $("#gCategorias").innerHTML = barras(agrupar(doCiclo, (c) => P.get(c.produto_id).categoria));
  $("#gMercados").innerHTML = barras(agrupar(doCiclo, (c) => c.mercado));

  const cats = categorias();
  const cel = ultimos.map((i) => new Map(agrupar(porCiclo(i), (c) => P.get(c.produto_id).categoria)));
  $("#pTabela").innerHTML = `<table><tr><th>Categoria</th>${ultimos.map((i) => `<th class="num">${nomeCiclo(i)}</th>`).join("")}</tr>
    ${cats.filter((k) => cel.some((m) => m.has(k))).map((k) => `<tr><td>${esc(k)}</td>${cel.map((m) => `<td class="num">${m.has(k) ? brl(m.get(k)) : "–"}</td>`).join("")}</tr>`).join("")}
    <tr><th>Total</th>${totais.map((t) => `<th class="num">${brl(t)}</th>`).join("")}</tr></table>`;
}

// ------------------------------------------------------------ lançar
let escolhido = null;   // {produto_id} ou {novo:true}
let sugestoes = [];
let pedidoId = 0;
let ultimoNome = "";

const comprasDoProduto = (pid) => E.compras.filter((c) => c.produto_id === pid);
const unitario = (c) => (c.qtd ? c.valor / c.qtd : null);

function melhorPreco(pid, unidade) {
  let melhor = null;
  for (const c of comprasDoProduto(pid)) {
    if (c.unidade === unidade && c.qtd && (!melhor || unitario(c) < unitario(melhor))) melhor = c;
  }
  return melhor;
}
function unidadeComum(compras) {
  const n = {};
  for (const c of compras) if (c.qtd) n[c.unidade] = (n[c.unidade] || 0) + 1;
  return Object.keys(n).sort((a, b) => n[b] - n[a])[0] || "un";
}

function mostrarReconhecido() {
  const caixa = $("#lReconhecido");
  const f = $("#fLancar");
  const digitado = f.nome.value.trim();
  if (!digitado) { caixa.innerHTML = ""; return; }
  const botoes = sugestoes.map((s) => `<button type="button" class="mini ${escolhido?.produto_id === s ? "escolhido" : ""}" data-usar="${s}">${esc(P.get(s).nome)}</button>`).join("");
  let html = "";
  if (escolhido?.produto_id) {
    const p = P.get(escolhido.produto_id);
    const m = melhorPreco(p.id, f.unidade.value);
    html = `✓ Produto: <b>${esc(p.nome)}</b> <span class="etiqueta">${esc(p.categoria)}</span>` +
      (m ? ` <span class="dica">menor preço: ${brl(unitario(m))}/${m.unidade} em ${esc(m.mercado)} (${dataBR(m.data)})</span>` : "");
    if (sugestoes.length) html += `<br>Outros parecidos: ${botoes}`;
  } else {
    if (sugestoes.length) html += `Você quis dizer: ${botoes} <button type="button" class="mini ${escolhido?.novo ? "escolhido" : ""}" data-novo>Não, é produto novo</button><br>`;
    if (!sugestoes.length || escolhido?.novo) {
      const atual = $("#lCategoria")?.value || "";
      html += `➕ Produto novo. <label>Categoria <input id="lCategoria" list="dlCategorias" value="${esc(atual)}"></label>`;
    }
  }
  caixa.innerHTML = html;
}

function usarProduto(pid) {
  const f = $("#fLancar");
  escolhido = { produto_id: pid };
  const historico = comprasDoProduto(pid);
  if (historico.length) f.unidade.value = unidadeComum(historico);
  mostrarReconhecido();
}

async function reconhecer() {
  const f = $("#fLancar");
  const nome = f.nome.value.trim();
  if (nome === ultimoNome) return;
  ultimoNome = nome;
  const meu = ++pedidoId;
  escolhido = null;
  sugestoes = [];
  if (!nome) return mostrarReconhecido();
  const r = await api("POST", "/api/identificar", { nome });
  if (meu !== pedidoId) return;
  sugestoes = r.sugestoes.map((s) => s.produto_id).filter((i) => i !== r.produto_id).slice(0, r.produto_id ? 0 : 4);
  f.marca.value = r.marca;
  f.tamanho.value = r.tamanho;
  if (r.produto_id) usarProduto(r.produto_id);
  else mostrarReconhecido();
}

function itensLancamento() {
  const f = $("#fLancar");
  const itens = E.compras.filter((c) => c.data === f.data.value && semAcento(c.mercado) === semAcento(f.mercado.value.trim()))
    .sort((a, b) => b.id - a.id);
  $("#lTotal").textContent = itens.length ? `— ${itens.length} itens, ${brl(soma(itens, (c) => c.valor))}` : "";
  $("#lItens").innerHTML = itens.length ? tabelaCompras(itens) : `<p class="dica">Nenhum item ainda.</p>`;
}

function desenharLancar() {
  const f = $("#fLancar");
  if (!f.data.value) f.data.value = hojeISO();
  itensLancamento();
}

function previaUnitario() {
  const f = $("#fLancar");
  const q = parseFloat(f.qtd.value.replace(",", "."));
  const v = parseFloat(f.valor.value.replace(",", "."));
  $("#lUnitario").textContent = q > 0 && v > 0 ? `Sai por ${brl((v * 100) / q)} por ${f.unidade.value}` : "";
}

async function adicionarItem(ev) {
  ev.preventDefault();
  const f = ev.target;
  await reconhecer();
  if (!escolhido && sugestoes.length) return avisar("Escolha um produto parecido ou marque “é produto novo”.", true);
  const corpo = Object.fromEntries(new FormData(f));
  if (escolhido?.produto_id) corpo.produto_id = escolhido.produto_id;
  else corpo.categoria = $("#lCategoria")?.value || "";
  const ok = await tentar(async () => {
    await api("POST", "/api/compras", corpo);
    await carregar();
  }, "✓ Item gravado");
  if (!ok) return;
  for (const c of ["nome", "marca", "tamanho", "valor"]) f[c].value = "";
  f.qtd.value = "1";
  f.unidade.value = "un";
  escolhido = null; sugestoes = []; ultimoNome = "";
  $("#lReconhecido").innerHTML = "";
  $("#lUnitario").textContent = "";
  f.nome.focus();
}

// ------------------------------------------------------------ compras
function tabelaCompras(itens, comData = true) {
  return `<table><tr>${comData ? "<th>Data</th><th>Mercado</th>" : ""}<th>Produto</th><th>Marca / tipo</th><th class="num">Qtd</th><th class="num">Unitário</th><th class="num">Valor</th><th></th></tr>
  ${itens.map((c) => `<tr>${comData ? `<td>${dataBR(c.data)}</td><td>${esc(c.mercado)}</td>` : ""}
    <td>${esc(P.get(c.produto_id).nome)}${c.obs ? ` <span class="etiqueta" data-balao="${esc(c.obs)}">obs.</span>` : ""}</td>
    <td>${esc([c.marca, c.tamanho].filter(Boolean).join(" · "))}</td>
    <td class="num">${c.qtd == null ? "?" : num(c.qtd)} ${c.unidade}</td>
    <td class="num">${c.qtd ? brl(unitario(c)) : "–"}</td><td class="num">${brl(c.valor)}</td>
    <td class="num"><button class="mini" data-editar="${c.id}">Editar</button> <button class="mini perigo" data-excluir="${c.id}">Excluir</button></td></tr>`).join("")}
  </table>`;
}

function desenharCompras() {
  opcoes($("#cCiclo"), opcoesCiclo(), "Todos", "");
  opcoes($("#cMercado"), unicos(E.compras.map((c) => c.mercado)).map((m) => [m, m]), "Todos", "");
  opcoes($("#cCategoria"), categorias().map((m) => [m, m]), "Todas", "");
  const busca = semAcento($("#cBusca").value);
  const [ci, me, ca] = [$("#cCiclo").value, $("#cMercado").value, $("#cCategoria").value];
  const itens = E.compras.filter((c) => {
    const p = P.get(c.produto_id);
    return (!ci || cicloDe(c.data) === ci) && (!me || c.mercado === me) && (!ca || p.categoria === ca) &&
      (!busca || semAcento(`${p.nome} ${c.nome_original} ${c.marca}`).includes(busca));
  });
  $("#cResumo").textContent = `${itens.length} itens · ${brl(soma(itens, (c) => c.valor))}`;
  $("#cTabela").innerHTML = tabelaCompras(itens);
}

// ------------------------------------------------------------ produtos
function desenharProdutos() {
  opcoes($("#prCategoria"), categorias().map((m) => [m, m]), "Todas", "");
  const busca = semAcento($("#prBusca").value);
  const cat = $("#prCategoria").value;
  const nomes = new Map();
  for (const a of E.apelidos) nomes.set(a.produto_id, `${nomes.get(a.produto_id) || ""} ${a.nome}`);
  const itens = E.produtos
    .filter((p) => (!cat || p.categoria === cat) && (!busca || semAcento(`${p.nome} ${nomes.get(p.id) || ""}`).includes(busca)))
    .sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
  $("#prResumo").textContent = `${itens.length} produtos. Clique em um para ver preços por mercado, editar ou unificar.`;
  $("#prTabela").innerHTML = `<table><tr><th>Produto</th><th>Categoria</th><th class="num">Compras</th><th class="num">Última compra</th><th class="num">Menor preço</th><th>Onde</th></tr>
    ${itens.map((p) => {
      const h = comprasDoProduto(p.id);
      const un = unidadeComum(h);
      const m = melhorPreco(p.id, un);
      return `<tr class="clicavel" data-produto="${p.id}" tabindex="0"><td>${esc(p.nome)}</td><td>${esc(p.categoria)}</td><td class="num">${h.length}</td>
        <td class="num">${h.length ? dataBR(h[0].data) : "–"}</td><td class="num">${m ? `${brl(unitario(m))}/${un}` : "–"}</td><td>${m ? esc(m.mercado) : ""}</td></tr>`;
    }).join("")}</table>`;
}

function abrirModal(html, aoSalvar) {
  const f = $("#fModal");
  f.innerHTML = html;
  f.onsubmit = async (ev) => {
    if (ev.submitter?.value !== "salvar") return;
    ev.preventDefault();
    if (await tentar(async () => { await aoSalvar(Object.fromEntries(new FormData(f))); await carregar(); }, "✓ Gravado")) $("#modal").close();
  };
  if (!$("#modal").open) $("#modal").showModal();
}
const botoesModal = (extra = "") => `<div class="acoes">${extra}<button value="fechar">Fechar</button><button class="principal" value="salvar">Gravar</button></div>`;
const campo = (rotulo, nome, valor = "", extra = "") => `<label class="cresce">${rotulo} <input name="${nome}" value="${esc(valor)}" ${extra}></label>`;

function novoProduto() {
  abrirModal(`<h2>Incluir produto</h2><div class="linha">${campo("Nome", "nome")}${campo("Categoria", "categoria", "", 'list="dlCategorias"')}</div>
    <p class="dica" id="nvSug"></p>${botoesModal()}`, (d) => api("POST", "/api/produtos", d));
  const nome = $("#fModal").nome;
  nome.focus();
  nome.onchange = async () => {
    const r = await api("POST", "/api/identificar", { nome: nome.value });
    const ids = r.produto_id ? [r.produto_id] : r.sugestoes.map((s) => s.produto_id);
    $("#nvSug").textContent = ids.length ? `Atenção, já existe parecido: ${ids.map((i) => P.get(i).nome).join(", ")}` : "";
  };
}

function abrirProduto(pid) {
  const p = P.get(pid);
  const h = comprasDoProduto(pid);
  const melhores = new Map();
  for (const c of h) {
    if (!c.qtd) continue;
    const k = `${c.mercado}|${c.unidade}`;
    if (!melhores.has(k) || unitario(c) < unitario(melhores.get(k))) melhores.set(k, c);
  }
  const precos = [...melhores.values()].sort((a, b) => a.unidade.localeCompare(b.unidade) || unitario(a) - unitario(b));
  const usados = new Map();
  for (const c of h) usados.set(c.nome_original, (usados.get(c.nome_original) || 0) + 1);
  const outros = E.produtos.filter((x) => x.id !== pid).sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));

  abrirModal(`<h2>${esc(p.nome)}</h2>
    <div class="linha">${campo("Nome", "nome", p.nome)}${campo("Categoria", "categoria", p.categoria, 'list="dlCategorias"')}</div>
    <h2>Menor preço por mercado</h2>
    <div class="rolagem">${precos.length ? `<table><tr><th>Mercado</th><th class="num">Preço unitário</th><th>Marca / tamanho</th><th class="num">Data</th></tr>
      ${precos.map((c) => `<tr><td>${esc(c.mercado)}</td><td class="num">${brl(unitario(c))}/${c.unidade}</td><td>${esc([c.marca, c.tamanho].filter(Boolean).join(" · "))}</td><td class="num">${dataBR(c.data)}</td></tr>`).join("")}</table>` : '<p class="dica">Ainda sem preços.</p>'}</div>
    <h2 style="margin-top:14px">Nomes que viraram este produto</h2>
    <table>${[...usados].map(([n, q]) => `<tr><td>${esc(n)}</td><td class="num">${q} compra(s)</td><td class="num"><button type="button" class="mini" data-separar="${esc(n)}" data-pid="${pid}">Separar</button></td></tr>`).join("") || '<tr><td class="dica">Nenhuma compra ainda.</td></tr>'}</table>
    <h2 style="margin-top:14px">Unificar com outro produto</h2>
    <div class="linha"><label class="cresce">As compras de “${esc(p.nome)}” passam para:
      <select id="mPara"><option value="">— escolha —</option>${outros.map((x) => `<option value="${x.id}">${esc(x.nome)}</option>`).join("")}</select></label>
      <button type="button" data-unificar="${pid}">Unificar</button></div>
    <details><summary>Histórico de compras (${h.length})</summary><div class="rolagem"><table><tr><th>Data</th><th>Mercado</th><th class="num">Qtd</th><th class="num">Valor</th></tr>
      ${h.map((c) => `<tr><td>${dataBR(c.data)}</td><td>${esc(c.mercado)}</td><td class="num">${c.qtd == null ? "?" : num(c.qtd)} ${c.unidade}</td><td class="num">${brl(c.valor)}</td></tr>`).join("")}</table></div></details>
    ${botoesModal(h.length ? "" : `<button type="button" class="perigo" data-excluir-produto="${pid}">Excluir produto</button>`)}`,
  (d) => api("PUT", `/api/produtos/${pid}`, d));
}

function editarCompra(cid) {
  const c = E.compras.find((x) => x.id === cid);
  const lista = [...E.produtos].sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
  const fmt = (n) => (n == null ? "" : String(n).replace(".", ","));
  abrirModal(`<h2>Editar compra</h2>
    <p class="dica">Anotado como “${esc(c.nome_original)}”</p>
    <div class="linha"><label class="cresce">Produto <select name="produto_id">${lista.map((p) => `<option value="${p.id}" ${p.id === c.produto_id ? "selected" : ""}>${esc(p.nome)}</option>`).join("")}</select></label></div>
    <div class="linha">${campo("Mercado", "mercado", c.mercado, 'list="dlMercados"')}${campo("Data", "data", c.data, 'type="date"')}</div>
    <div class="linha">${campo("Marca / tipo", "marca", c.marca)}${campo("Tamanho", "tamanho", c.tamanho)}</div>
    <div class="linha">${campo("Quantidade", "qtd", fmt(c.qtd))}
      <label>Unidade <select name="unidade">${["un", "kg", "L"].map((u) => `<option ${u === c.unidade ? "selected" : ""}>${u}</option>`).join("")}</select></label>
      ${campo("Valor total (R$)", "valor", fmt(c.valor / 100))}</div>
    <div class="linha">${campo("Observação", "obs", c.obs)}</div>${botoesModal()}`,
  (d) => api("PUT", `/api/compras/${cid}`, d));
}

// ------------------------------------------------------------ lista de compras
function itensLista() {
  const base = $("#liCiclo").value;
  const doBase = porCiclo(base);
  const pref = new Map(E.lista.map((l) => [l.produto_id, l]));
  const ids = new Set(doBase.map((c) => c.produto_id));
  for (const l of E.lista) if (l.incluir) ids.add(l.produto_id);
  return [...ids].map((id) => P.get(id))
    .filter((p) => p.categoria !== "Desconhecido")
    .map((p) => {
      const noCiclo = doBase.filter((c) => c.produto_id === p.id);
      const un = unidadeComum(noCiclo.length ? noCiclo : comprasDoProduto(p.id));
      const qtdBase = noCiclo.length ? soma(noCiclo.filter((c) => c.unidade === un), (c) => c.qtd || 0) : 1;
      const l = pref.get(p.id) || { incluir: 0, qtd: null, estoque: null };
      const pedir = l.qtd ?? Math.round(qtdBase * 1000) / 1000;
      const final = l.incluir ? Math.max(Math.round((pedir - (l.estoque || 0)) * 1000) / 1000, 0) : 0;
      const m = melhorPreco(p.id, un);
      return { p, un, qtdBase, l, pedir, final, m, custo: m ? Math.round(final * unitario(m)) : 0 };
    })
    .sort((a, b) => a.p.categoria.localeCompare(b.p.categoria, "pt-BR") || a.p.nome.localeCompare(b.p.nome, "pt-BR"));
}

function desenharLista() {
  opcoes($("#liCiclo"), opcoesCiclo(), null, cicloBase());
  const itens = itensLista();
  const marcados = itens.filter((i) => i.l.incluir && i.final > 0);
  const total = soma(marcados, (i) => i.custo);
  const saldo = E.config.orcamento - total;
  $("#liCartoes").innerHTML = `
    <div class="cartao"><span>Itens a comprar</span><b>${marcados.length}</b><small>de ${itens.length} na lista</small></div>
    <div class="cartao"><span>Custo estimado</span><b>${brl(total)}</b></div>
    <div class="cartao"><span>${saldo >= 0 ? "Folga no orçamento" : "Acima do orçamento"}</span><b class="${saldo >= 0 ? "pos" : "neg"}">${saldo >= 0 ? "✓" : "⚠"} ${brl(Math.abs(saldo))}</b></div>`;
  const fmt = (n) => (n == null ? "" : String(n).replace(".", ","));
  $("#liTabela").innerHTML = `<table><tr><th>Comprar?</th><th>Produto</th><th>Categoria</th><th class="num">Qtd</th><th class="num">Tenho em casa</th><th class="num">A comprar</th><th>Mercado mais barato</th><th class="num">Preço unit.</th><th class="num">Estimado</th></tr>
    ${itens.map((i) => `<tr class="${i.l.incluir ? "" : "apagado"}">
      <td><input type="checkbox" data-li="${i.p.id}" data-campo="incluir" ${i.l.incluir ? "checked" : ""} aria-label="Comprar ${esc(i.p.nome)}"></td>
      <td>${esc(i.p.nome)}</td><td>${esc(i.p.categoria)}</td>
      <td class="num"><input type="text" data-li="${i.p.id}" data-campo="qtd" value="${fmt(i.pedir)}" aria-label="Quantidade de ${esc(i.p.nome)}"> ${i.un}</td>
      <td class="num"><input type="text" data-li="${i.p.id}" data-campo="estoque" value="${fmt(i.l.estoque)}" aria-label="Estoque de ${esc(i.p.nome)}"></td>
      <td class="num">${i.l.incluir ? `${num(i.final)} ${i.un}` : "–"}</td>
      <td>${i.m ? `${esc(i.m.mercado)}${i.m.marca || i.m.tamanho ? ` <span class="dica">${esc([i.m.marca, i.m.tamanho].filter(Boolean).join(" · "))}</span>` : ""}` : "sem preço"}</td>
      <td class="num">${i.m ? brl(unitario(i.m)) : "–"}</td><td class="num">${i.l.incluir ? brl(i.custo) : "–"}</td></tr>`).join("")}</table>`;

  const porMercado = new Map();
  for (const i of marcados) {
    const k = i.m ? i.m.mercado : "Sem preço registrado";
    if (!porMercado.has(k)) porMercado.set(k, []);
    porMercado.get(k).push(i);
  }
  $("#liImpressao").innerHTML = `<h2>Lista de compras — ${dataBR(hojeISO())} — estimado ${brl(total)}</h2>` +
    [...porMercado].map(([m, l]) => `<h2>${esc(m)}</h2><table>${l.map((i) => `<tr><td>☐ ${esc(i.p.nome)}</td><td class="num">${num(i.final)} ${i.un}</td><td class="num">${brl(i.custo)}</td></tr>`).join("")}</table>`).join("");
}

async function marcarTodos(valor) {
  await tentar(async () => {
    for (const i of itensLista()) await api("PUT", `/api/lista/${i.p.id}`, { incluir: valor });
    await carregar();
  }, "✓ Lista atualizada");
}

// ------------------------------------------------------------ padronização
function desenharPadronizar() {
  $("#paSupos").innerHTML = E.suposicoes.length ? `<table>${E.suposicoes.map((s) => {
    const p = produtoPorNome(s.produto);
    return `<tr><td><b>${esc(s.produto)}</b><br><span class="dica">${esc(s.nomes.join(", "))}</span></td><td>${esc(s.motivo)}</td>
      <td class="num">${p ? `<button class="mini" data-produto="${p.id}">Ajustar</button> ` : ""}<button class="mini" data-confirmar="${esc(s.produto)}">Está certo</button></td></tr>`;
  }).join("")}</table>` : `<p class="dica">Tudo confirmado.</p>`;

  $("#paParecidos").innerHTML = E.parecidos.length ? `<table>${E.parecidos.map(({ a, b }) => `<tr>
      <td><b>${esc(P.get(a).nome)}</b> <span class="dica">${comprasDoProduto(a).length} compras</span></td>
      <td><b>${esc(P.get(b).nome)}</b> <span class="dica">${comprasDoProduto(b).length} compras</span></td>
      <td class="num"><button class="mini" data-juntar="${a},${b}">Manter “${esc(P.get(a).nome)}”</button>
        <button class="mini" data-juntar="${b},${a}">Manter “${esc(P.get(b).nome)}”</button>
        <button class="mini" data-diferentes="${a},${b}">São diferentes</button></td></tr>`).join("")}</table>` : `<p class="dica">Nenhuma sugestão pendente.</p>`;

  const busca = semAcento($("#paBusca").value);
  const linhas = E.apelidos.map((a) => ({ ...a, produto: P.get(a.produto_id).nome }))
    .filter((a) => !busca || semAcento(`${a.nome} ${a.produto}`).includes(busca))
    .sort((a, b) => a.produto.localeCompare(b.produto, "pt-BR") || a.nome.localeCompare(b.nome, "pt-BR"));
  $("#paTabela").innerHTML = `<table><tr><th>Nome usado</th><th>Produto padronizado</th><th>Marca / tipo</th><th>Tamanho</th></tr>
    ${linhas.map((a) => `<tr class="clicavel" data-produto="${a.produto_id}"><td>${esc(a.nome)}</td><td><b>${esc(a.produto)}</b></td><td>${esc(a.marca)}</td><td>${esc(a.tamanho)}</td></tr>`).join("")}</table>`;
}

// ------------------------------------------------------------ navegação e eventos
const TELAS = { painel: desenharPainel, lancar: desenharLancar, compras: desenharCompras, produtos: desenharProdutos, lista: desenharLista, padronizar: desenharPadronizar };

function desenhar() {
  document.querySelectorAll("section").forEach((s) => s.classList.toggle("ativa", s.id === aba));
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("ativa", b.dataset.aba === aba));
  TELAS[aba]();
}

const acao = (metodo, url, corpo, ok) => tentar(async () => { await api(metodo, url, corpo); await carregar(); }, ok);

document.addEventListener("click", async (ev) => {
  const el = ev.target.closest("[data-aba],[data-ciclo],[data-usar],[data-novo],[data-editar],[data-excluir],[data-separar],[data-unificar],[data-excluir-produto],[data-juntar],[data-diferentes],[data-confirmar],[data-produto]");
  if (!el) return;
  const d = el.dataset;
  if (d.aba) { aba = d.aba; location.hash = aba; desenhar(); window.scrollTo(0, 0); }
  else if (d.ciclo) { $("#pCiclo").value = d.ciclo; desenharPainel(); }
  else if (d.usar) usarProduto(Number(d.usar));
  else if (d.novo !== undefined) { escolhido = { novo: true }; mostrarReconhecido(); $("#lCategoria").focus(); }
  else if (d.editar) editarCompra(Number(d.editar));
  else if (d.excluir) {
    const c = E.compras.find((x) => x.id === Number(d.excluir));
    if (confirm(`Excluir a compra de ${P.get(c.produto_id).nome} (${brl(c.valor)}, ${dataBR(c.data)})?`)) await acao("DELETE", `/api/compras/${c.id}`, null, "✓ Excluída");
  } else if (d.separar !== undefined) {
    const destino = prompt(`Para qual produto vão as compras anotadas como “${d.separar}”?\nDigite o nome de um produto existente ou de um novo.`, d.separar);
    if (destino && await acao("POST", "/api/produtos/separar", { produto_id: Number(d.pid), nome_original: d.separar, destino }, "✓ Separado")) $("#modal").close();
  } else if (d.unificar) {
    const de = Number(d.unificar), para = Number($("#mPara").value);
    if (!para) return avisar("Escolha o produto de destino.", true);
    if (confirm(`Unificar “${P.get(de).nome}” em “${P.get(para).nome}”?`) && await acao("POST", "/api/produtos/unificar", { de, para }, "✓ Unificado")) $("#modal").close();
  } else if (d.excluirProduto) {
    if (confirm("Excluir este produto?") && await acao("DELETE", `/api/produtos/${d.excluirProduto}`, null, "✓ Excluído")) $("#modal").close();
  } else if (d.juntar) {
    const [para, de] = d.juntar.split(",").map(Number);
    if (confirm(`“${P.get(de).nome}” será incorporado a “${P.get(para).nome}”. Continuar?`)) await acao("POST", "/api/produtos/unificar", { de, para }, "✓ Unificado");
  } else if (d.diferentes) {
    const [a, b] = d.diferentes.split(",").map(Number);
    await acao("POST", "/api/ignorar", { a, b }, "✓ Anotado");
  } else if (d.confirmar !== undefined) await acao("POST", "/api/ignorar", { suposicao: d.confirmar }, "✓ Confirmado");
  else if (d.produto) abrirProduto(Number(d.produto));
});

document.addEventListener("change", async (ev) => {
  const t = ev.target;
  if (t.dataset.li) {
    const valor = t.type === "checkbox" ? t.checked : t.value.trim();
    const ok = await acao("PUT", `/api/lista/${t.dataset.li}`, { [t.dataset.campo]: valor });
    if (!ok) desenharLista();
  }
});

document.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter" && ev.target.matches("tr[data-produto]")) abrirProduto(Number(ev.target.dataset.produto));
  if (ev.key === "Enter" && ev.target.closest("#modal") && ev.target.matches("input")) {
    ev.preventDefault();
    $("#fModal").requestSubmit($("#fModal button[value=salvar]"));
  }
});

document.addEventListener("mousemove", (ev) => {
  const alvo = ev.target.closest?.("[data-balao]");
  const b = $("#balao");
  if (!alvo) { b.style.display = "none"; return; }
  b.textContent = alvo.dataset.balao;
  b.style.display = "block";
  b.style.left = Math.min(ev.clientX + 12, innerWidth - b.offsetWidth - 8) + "px";
  b.style.top = ev.clientY + 14 + "px";
});

$("#pCiclo").onchange = desenharPainel;
$("#pOrcamento").onchange = (ev) => acao("PUT", "/api/orcamento", { orcamento: ev.target.value }, "✓ Orçamento gravado");
for (const id of ["#cBusca", "#cCiclo", "#cMercado", "#cCategoria"]) $(id).addEventListener("input", desenharCompras);
for (const id of ["#prBusca", "#prCategoria"]) $(id).addEventListener("input", desenharProdutos);
$("#prNovo").onclick = novoProduto;
$("#paBusca").oninput = desenharPadronizar;
$("#liCiclo").onchange = desenharLista;
$("#liTodos").onclick = () => marcarTodos(true);
$("#liNenhum").onclick = () => marcarTodos(false);
$("#liLimpar").onclick = () => { if (confirm("Zerar o estoque informado e as quantidades ajustadas?")) acao("POST", "/api/lista/limpar", {}, "✓ Zerado"); };
$("#liImprimir").onclick = () => print();
$("#liAdd").onchange = async (ev) => {
  const p = produtoPorNome(ev.target.value);
  if (!p) return avisar("Produto não encontrado. Cadastre em Produtos primeiro.", true);
  if (await acao("PUT", `/api/lista/${p.id}`, { incluir: true }, "✓ Adicionado à lista")) ev.target.value = "";
};

const form = $("#fLancar");
let tNome;
form.addEventListener("submit", adicionarItem);
form.nome.addEventListener("input", () => { clearTimeout(tNome); tNome = setTimeout(() => tentar(reconhecer), 300); });
form.nome.addEventListener("change", () => { clearTimeout(tNome); tentar(reconhecer); });
form.unidade.addEventListener("change", () => { mostrarReconhecido(); previaUnitario(); });
form.qtd.addEventListener("input", previaUnitario);
form.valor.addEventListener("input", previaUnitario);
form.mercado.addEventListener("input", itensLancamento);
form.data.addEventListener("change", itensLancamento);

if (TELAS[location.hash.slice(1)]) aba = location.hash.slice(1);
carregar().catch((e) => avisar(e.message, true));
