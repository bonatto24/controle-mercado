"""Banco de dados (SQLite) e operações do sistema."""
import datetime
import json
import os
import sqlite3
from contextlib import closing

import padronizacao as pad

BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_DADOS = os.environ.get("MERCADO_DADOS") or os.path.join(BASE, "dados")
ARQUIVO = os.path.join(PASTA_DADOS, "mercado.db")
SEMENTE = os.path.join(BASE, "dados_iniciais.json")
VERSAO = 2  # versão dos dados; ver _atualizar_para_2

ESQUEMA = """
CREATE TABLE IF NOT EXISTS produtos(
  id INTEGER PRIMARY KEY, nome TEXT NOT NULL, categoria TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS apelidos(
  id INTEGER PRIMARY KEY, chave TEXT NOT NULL UNIQUE, nome TEXT NOT NULL,
  produto_id INTEGER NOT NULL REFERENCES produtos(id), marca TEXT NOT NULL DEFAULT '',
  tamanho TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS compras(
  id INTEGER PRIMARY KEY, produto_id INTEGER NOT NULL REFERENCES produtos(id),
  mercado TEXT NOT NULL, data TEXT NOT NULL, qtd REAL, unidade TEXT NOT NULL,
  valor INTEGER NOT NULL, nome_original TEXT NOT NULL, marca TEXT NOT NULL DEFAULT '',
  tamanho TEXT NOT NULL DEFAULT '', qtd_original TEXT NOT NULL DEFAULT '',
  obs TEXT NOT NULL DEFAULT '', origem TEXT NOT NULL DEFAULT 'sistema');
CREATE TABLE IF NOT EXISTS lista(
  produto_id INTEGER PRIMARY KEY REFERENCES produtos(id), incluir INTEGER NOT NULL DEFAULT 0,
  qtd REAL, estoque REAL);
CREATE TABLE IF NOT EXISTS config(chave TEXT PRIMARY KEY, valor TEXT NOT NULL);
"""


class Erro(Exception):
    """Erro de preenchimento; a mensagem vai para a tela."""


def conectar():
    con = sqlite3.connect(ARQUIVO, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def preparar():
    """Na primeira execução cria o banco com os dados da planilha. Depois, nunca sobrescreve."""
    os.makedirs(PASTA_DADOS, exist_ok=True)
    existia = os.path.exists(ARQUIVO)
    with closing(conectar()) as con:
        con.executescript(ESQUEMA)
        versao = con.execute("PRAGMA user_version").fetchone()[0]
        if versao and existia:
            _copia_seguranca(con)
        if versao < VERSAO:
            with con:
                if versao == 0:
                    _carregar_semente(con)
                else:
                    _atualizar_para_2(con)
                con.execute(f"PRAGMA user_version={VERSAO}")


def _atualizar_para_2(con):
    """Ajustes em um banco criado pela primeira versão, sem perder o que foi lançado."""
    def produto(nome):
        r = con.execute("SELECT * FROM produtos WHERE nome=?", (nome,)).fetchone()
        return dict(r) if r else None

    # compras da planilha sem produto identificado (as que foram corrigidas à mão ficam)
    for nome, original in (("Não identificado", "DESCONHECIDO"), ('Item "T" (nome incompleto)', "T")):
        p = produto(nome)
        if not p:
            continue
        con.execute("DELETE FROM compras WHERE produto_id=? AND nome_original=? AND origem='planilha'",
                    (p["id"], original))
        if not con.execute("SELECT 1 FROM compras WHERE produto_id=?", (p["id"],)).fetchone():
            _apagar_produto(con, p["id"])

    peito, file_frango = produto("Peito de frango"), produto("Filé de frango")
    if peito and file_frango:
        _unificar(con, peito, file_frango)
        for tabela, coluna in (("compras", "nome_original"), ("apelidos", "nome")):
            con.execute(f"UPDATE {tabela} SET marca='Peito' WHERE {coluna}='PEITO DE FRANGO' AND marca=''")

    confirmadas = {"Doce de leite", "Filé de frango"}
    _gravar_config(con, "suposicoes",
                   [s for s in _ler_config(con, "suposicoes", []) if s["produto"] not in confirmadas])
    con.execute("UPDATE compras SET obs='Ano constava como 2028 no PDF; 2026 confirmado.'"
                " WHERE obs LIKE 'Ano consta como 2028%'")


def _copia_seguranca(con, manter=15):
    pasta = os.path.join(PASTA_DADOS, "backups")
    os.makedirs(pasta, exist_ok=True)
    nome = "mercado-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".db"
    with closing(sqlite3.connect(os.path.join(pasta, nome))) as destino:
        con.backup(destino)
    antigos = sorted(f for f in os.listdir(pasta) if f.startswith("mercado-") and f.endswith(".db"))
    for velho in antigos[:-manter]:
        os.remove(os.path.join(pasta, velho))


def _carregar_semente(con):
    with open(SEMENTE, encoding="utf-8") as f:
        d = json.load(f)
    ids = {}
    for p in d["produtos"]:
        ids[p["nome"]] = con.execute("INSERT INTO produtos(nome,categoria) VALUES(?,?)",
                                     (p["nome"], p["categoria"])).lastrowid
    for a in d["apelidos"]:
        con.execute("INSERT OR IGNORE INTO apelidos(chave,nome,produto_id,marca,tamanho) VALUES(?,?,?,?,?)",
                    (pad.bruto(a["nome"]), a["nome"], ids[a["produto"]], a["marca"], a["tamanho"]))
    for c in d["compras"]:
        con.execute(
            "INSERT INTO compras(produto_id,mercado,data,qtd,unidade,valor,nome_original,marca,tamanho,"
            "qtd_original,obs,origem) VALUES(?,?,?,?,?,?,?,?,?,?,?,'planilha')",
            (ids[c["produto"]], c["mercado"], c["data"], c["qtd"], c["unidade"], c["valor"],
             c["nome_original"], c["marca"], c["tamanho"], c["qtd_original"], c["obs"]))
    for i in d["lista"]:
        con.execute("INSERT INTO lista(produto_id,incluir,qtd,estoque) VALUES(?,?,?,?)",
                    (ids[i["produto"]], i["incluir"], i["qtd"], i["estoque"]))
    for k, v in d["config"].items():
        _gravar_config(con, k, v)
    _gravar_config(con, "suposicoes", d["suposicoes"])
    _gravar_config(con, "duvidas", d["duvidas"])
    _gravar_config(con, "ignoradas", [])


# ---------------------------------------------------------------- leitura

def _ler_config(con, chave, padrao=None):
    r = con.execute("SELECT valor FROM config WHERE chave=?", (chave,)).fetchone()
    return json.loads(r["valor"]) if r else padrao


def _gravar_config(con, chave, valor):
    con.execute("INSERT OR REPLACE INTO config VALUES(?,?)", (chave, json.dumps(valor, ensure_ascii=False)))


def _todos(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args)]


def estado():
    with closing(conectar()) as con:
        produtos = _todos(con, "SELECT * FROM produtos")
        ignoradas = set(_ler_config(con, "ignoradas", []))
        return {
            "produtos": produtos,
            "apelidos": _todos(con, "SELECT id,nome,produto_id,marca,tamanho FROM apelidos"),
            "compras": _todos(con, "SELECT * FROM compras ORDER BY data DESC, id DESC"),
            "lista": _todos(con, "SELECT * FROM lista"),
            "config": {"orcamento": _ler_config(con, "orcamento", 0),
                       "dia_inicio": _ler_config(con, "dia_inicio", 20)},
            "suposicoes": [s for s in _ler_config(con, "suposicoes", []) if "S:" + s["produto"] not in ignoradas],
            "parecidos": _parecidos(con, produtos, ignoradas),
            "pasta_dados": PASTA_DADOS,
        }


def _par(a, b):
    return "|".join(sorted([a, b]))


def _parecidos(con, produtos, ignoradas):
    por_nome = {p["nome"]: p["id"] for p in produtos}
    pares = []
    for a, b in _ler_config(con, "duvidas", []):
        if a in por_nome and b in por_nome:
            pares.append((a, b))
    chaves = [(p["nome"], pad.chave(p["nome"])) for p in produtos]
    for i, (a, ka) in enumerate(chaves):
        for b, kb in chaves[i + 1:]:
            if pad.semelhanca(ka, kb) >= 0.84:
                pares.append((a, b))
    saida, vistos = [], set()
    for a, b in pares:
        k = _par(a, b)
        if k not in vistos and k not in ignoradas:
            vistos.add(k)
            saida.append({"a": por_nome[a], "b": por_nome[b]})
    return saida


def identificar(nome):
    with closing(conectar()) as con:
        return pad.identificar(str(nome or ""), _todos(con, "SELECT id,nome FROM produtos"),
                               _todos(con, "SELECT nome,produto_id,marca,tamanho FROM apelidos"))


# ---------------------------------------------------------------- validação

def _texto(valor, campo, obrigatorio=True, maximo=120):
    t = " ".join(str(valor or "").split())[:maximo]
    if obrigatorio and not t:
        raise Erro(f"Preencha o campo {campo}.")
    return t


def _numero(valor, campo, vazio_ok=False, minimo_exclusivo=True):
    if valor in (None, "") and vazio_ok:
        return None
    try:
        n = float(str(valor).replace(",", "."))
    except ValueError:
        raise Erro(f"{campo}: informe um número.")
    if not (0 <= n < 1_000_000) or (minimo_exclusivo and n == 0):
        raise Erro(f"{campo}: valor fora do permitido.")
    return n


def _data(valor):
    try:
        return datetime.date.fromisoformat(str(valor)).isoformat()
    except ValueError:
        raise Erro("Data inválida.")


def _produto(con, pid):
    r = con.execute("SELECT * FROM produtos WHERE id=?", (pid,)).fetchone()
    if not r:
        raise Erro("Produto não encontrado.")
    return dict(r)


def _nome_livre(con, nome, exceto=None):
    k = pad.chave(nome)
    if not k:
        raise Erro("O nome do produto precisa ter letras ou números.")
    for p in con.execute("SELECT id,nome FROM produtos"):
        if p["id"] != exceto and pad.chave(p["nome"]) == k:
            raise Erro(f"Já existe o produto “{p['nome']}”.")


def _lembrar_nome(con, nome, pid, marca="", tamanho=""):
    """Guarda a grafia usada, para ser reconhecida da próxima vez."""
    con.execute("INSERT OR IGNORE INTO apelidos(chave,nome,produto_id,marca,tamanho) VALUES(?,?,?,?,?)",
                (pad.bruto(nome), nome, pid, marca, tamanho))


def _criar_produto(con, nome, categoria):
    nome = _texto(nome, "nome do produto")
    nome = nome[0].upper() + nome[1:]
    categoria = _texto(categoria, "categoria", maximo=40)
    _nome_livre(con, nome)
    pid = con.execute("INSERT INTO produtos(nome,categoria) VALUES(?,?)", (nome, categoria)).lastrowid
    _lembrar_nome(con, nome, pid)
    return pid


# ---------------------------------------------------------------- operações

def _dados_compra(d):
    unidade = d.get("unidade")
    if unidade not in ("un", "kg", "L"):
        raise Erro("Unidade inválida.")
    return {
        "mercado": _texto(d.get("mercado"), "mercado", maximo=60),
        "data": _data(d.get("data")),
        "qtd": _numero(d.get("qtd"), "Quantidade", vazio_ok=True),
        "unidade": unidade,
        "valor": round(_numero(d.get("valor"), "Valor") * 100),
        "marca": _texto(d.get("marca"), "marca", False, 60),
        "tamanho": _texto(d.get("tamanho"), "tamanho", False, 30),
        "obs": _texto(d.get("obs"), "observação", False, 300),
    }


def nova_compra(d):
    c = _dados_compra(d)
    if c["qtd"] is None:
        raise Erro("Preencha a quantidade.")
    with closing(conectar()) as con, con:
        digitado = _texto(d.get("nome"), "produto")
        if d.get("produto_id"):
            pid = _produto(con, d["produto_id"])["id"]
        else:
            limpo, tamanho = pad.extrair_tamanho(digitado)
            c["tamanho"] = c["tamanho"] or tamanho
            pid = _criar_produto(con, limpo, d.get("categoria"))
        _lembrar_nome(con, digitado, pid, c["marca"], c["tamanho"])
        cur = con.execute(
            "INSERT INTO compras(produto_id,mercado,data,qtd,unidade,valor,nome_original,marca,tamanho,obs)"
            " VALUES(:pid,:mercado,:data,:qtd,:unidade,:valor,:nome,:marca,:tamanho,:obs)",
            dict(c, pid=pid, nome=digitado))
        return {"id": cur.lastrowid, "produto_id": pid}


def editar_compra(cid, d):
    c = _dados_compra(d)
    with closing(conectar()) as con, con:
        pid = _produto(con, d.get("produto_id"))["id"]
        antes = con.execute("SELECT * FROM compras WHERE id=?", (cid,)).fetchone()
        if antes and antes["produto_id"] != pid and _nome_sem_uso(con, antes):
            con.execute("UPDATE apelidos SET produto_id=? WHERE chave=?",
                        (pid, pad.bruto(antes["nome_original"])))
        cur = con.execute(
            "UPDATE compras SET produto_id=:pid,mercado=:mercado,data=:data,qtd=:qtd,unidade=:unidade,"
            "valor=:valor,marca=:marca,tamanho=:tamanho,obs=:obs WHERE id=:id", dict(c, pid=pid, id=cid))
        if not cur.rowcount:
            raise Erro("Compra não encontrada.")


def _nome_sem_uso(con, compra):
    """Verdadeiro se esta compra, lançada no sistema, é a única a usar aquela grafia."""
    if compra["origem"] != "sistema":
        return False
    if con.execute("SELECT 1 FROM compras WHERE nome_original=? AND id<>?",
                   (compra["nome_original"], compra["id"])).fetchone():
        return False
    k = pad.bruto(compra["nome_original"])
    return not any(pad.bruto(p["nome"]) == k for p in con.execute("SELECT nome FROM produtos"))


def excluir_compra(cid):
    with closing(conectar()) as con, con:
        c = con.execute("SELECT * FROM compras WHERE id=?", (cid,)).fetchone()
        if not c:
            return
        # um lançamento desfeito não deve ensinar um nome errado ao sistema
        if _nome_sem_uso(con, c):
            con.execute("DELETE FROM apelidos WHERE chave=?", (pad.bruto(c["nome_original"]),))
        con.execute("DELETE FROM compras WHERE id=?", (cid,))


def novo_produto(d):
    with closing(conectar()) as con, con:
        limpo, _ = pad.extrair_tamanho(str(d.get("nome") or ""))
        return {"id": _criar_produto(con, limpo, d.get("categoria"))}


def editar_produto(pid, d):
    with closing(conectar()) as con, con:
        antigo = _produto(con, pid)
        nome = _texto(d.get("nome"), "nome do produto")
        categoria = _texto(d.get("categoria"), "categoria", maximo=40)
        _nome_livre(con, nome, exceto=pid)
        con.execute("UPDATE produtos SET nome=?,categoria=? WHERE id=?", (nome, categoria, pid))
        _lembrar_nome(con, antigo["nome"], pid)
        _lembrar_nome(con, nome, pid)
        _renomear_referencias(con, antigo["nome"], nome)


def _renomear_referencias(con, antigo, novo):
    sup = _ler_config(con, "suposicoes", [])
    for s in sup:
        if s["produto"] == antigo:
            s["produto"] = novo
    _gravar_config(con, "suposicoes", sup)
    duv = [[novo if x == antigo else x for x in par] for par in _ler_config(con, "duvidas", [])]
    _gravar_config(con, "duvidas", [p for p in duv if p[0] != p[1]])


def excluir_produto(pid):
    with closing(conectar()) as con, con:
        _produto(con, pid)
        if con.execute("SELECT 1 FROM compras WHERE produto_id=?", (pid,)).fetchone():
            raise Erro("Este produto tem compras. Use “Unificar” em vez de excluir.")
        _apagar_produto(con, pid)


def _apagar_produto(con, pid):
    for tabela, coluna in (("lista", "produto_id"), ("apelidos", "produto_id"), ("produtos", "id")):
        con.execute(f"DELETE FROM {tabela} WHERE {coluna}=?", (pid,))


def unificar(d):
    """Junta o produto 'de' dentro do produto 'para'."""
    with closing(conectar()) as con, con:
        de, para = _produto(con, d.get("de")), _produto(con, d.get("para"))
        if de["id"] == para["id"]:
            raise Erro("Escolha dois produtos diferentes.")
        _unificar(con, de, para)


def _unificar(con, de, para):
    con.execute("UPDATE compras SET produto_id=? WHERE produto_id=?", (para["id"], de["id"]))
    con.execute("UPDATE apelidos SET produto_id=? WHERE produto_id=?", (para["id"], de["id"]))
    _lembrar_nome(con, de["nome"], para["id"])
    a = con.execute("SELECT * FROM lista WHERE produto_id=?", (de["id"],)).fetchone()
    if a:
        b = con.execute("SELECT * FROM lista WHERE produto_id=?", (para["id"],)).fetchone()
        incluir = max(a["incluir"], b["incluir"] if b else 0)
        estoques = [x["estoque"] for x in (a, b) if x and x["estoque"] is not None]
        con.execute("INSERT OR REPLACE INTO lista(produto_id,incluir,estoque) VALUES(?,?,?)",
                    (para["id"], incluir, sum(estoques) if estoques else None))
        con.execute("DELETE FROM lista WHERE produto_id=?", (de["id"],))
    con.execute("DELETE FROM produtos WHERE id=?", (de["id"],))
    _renomear_referencias(con, de["nome"], para["nome"])


def separar(d):
    """Tira de um produto as compras anotadas com um certo nome e leva para outro."""
    with closing(conectar()) as con, con:
        origem = _produto(con, d.get("produto_id"))
        nome = _texto(d.get("nome_original"), "nome original")
        destino_nome = _texto(d.get("destino"), "produto de destino")
        k = pad.chave(destino_nome)
        destino = next((p["id"] for p in con.execute("SELECT id,nome FROM produtos")
                        if pad.chave(p["nome"]) == k), None)
        if destino == origem["id"]:
            raise Erro("O destino é o próprio produto. Escreva um nome diferente.")
        if destino is None:
            destino = con.execute("INSERT INTO produtos(nome,categoria) VALUES(?,?)",
                                  (destino_nome, origem["categoria"])).lastrowid
            _lembrar_nome(con, destino_nome, destino)
        con.execute("UPDATE compras SET produto_id=? WHERE produto_id=? AND nome_original=?",
                    (destino, origem["id"], nome))
        con.execute("UPDATE apelidos SET produto_id=? WHERE chave=?", (destino, pad.bruto(nome)))


def ignorar(d):
    with closing(conectar()) as con, con:
        itens = _ler_config(con, "ignoradas", [])
        if d.get("suposicao"):
            itens.append("S:" + str(d["suposicao"]))
        else:
            itens.append(_par(_produto(con, d.get("a"))["nome"], _produto(con, d.get("b"))["nome"]))
        _gravar_config(con, "ignoradas", itens)


def gravar_lista(pid, d):
    with closing(conectar()) as con, con:
        _produto(con, pid)
        atual = con.execute("SELECT * FROM lista WHERE produto_id=?", (pid,)).fetchone()
        v = dict(atual) if atual else {"incluir": 0, "qtd": None, "estoque": None}
        if "incluir" in d:
            v["incluir"] = 1 if d["incluir"] else 0
        for campo, rotulo in (("qtd", "Quantidade"), ("estoque", "Estoque")):
            if campo in d:
                v[campo] = _numero(d[campo], rotulo, vazio_ok=True, minimo_exclusivo=False)
        con.execute("INSERT OR REPLACE INTO lista VALUES(?,?,?,?)", (pid, v["incluir"], v["qtd"], v["estoque"]))


def limpar_ajustes_lista():
    with closing(conectar()) as con, con:
        con.execute("UPDATE lista SET qtd=NULL, estoque=NULL")


def gravar_orcamento(d):
    with closing(conectar()) as con, con:
        _gravar_config(con, "orcamento", round(_numero(d.get("orcamento"), "Orçamento", minimo_exclusivo=False) * 100))


def exportar_csv():
    """CSV no formato que o Excel em português abre direto (ponto e vírgula, vírgula decimal)."""
    def cel(v):
        s = "" if v is None else str(v)
        if s[:1] in ("=", "+", "-", "@") and len(s) > 1:
            s = "'" + s
        return '"' + s.replace('"', '""') + '"'

    def num(v, casas=None):
        if v is None:
            return ""
        return (f"{v:.{casas}f}" if casas is not None else f"{v:g}").replace(".", ",")

    linhas = [";".join(["Data", "Mercado", "Produto", "Categoria", "Marca/tipo", "Tamanho",
                        "Quantidade", "Unidade", "Valor (R$)", "Nome original", "Observação"])]
    with closing(conectar()) as con:
        sql = ("SELECT c.*, p.nome AS produto, p.categoria FROM compras c JOIN produtos p ON p.id=c.produto_id"
               " ORDER BY c.data, c.id")
        for c in con.execute(sql):
            data = datetime.date.fromisoformat(c["data"]).strftime("%d/%m/%Y")
            linhas.append(";".join([
                data, cel(c["mercado"]), cel(c["produto"]), cel(c["categoria"]), cel(c["marca"]),
                cel(c["tamanho"]), num(c["qtd"]), c["unidade"], num(c["valor"] / 100, 2),
                cel(c["nome_original"]), cel(c["obs"])]))
    return ("\r\n".join(linhas) + "\r\n").encode("utf-8-sig")
