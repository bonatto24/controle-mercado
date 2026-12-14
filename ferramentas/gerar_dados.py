"""Gera dados_iniciais.json a partir da planilha, aplicando o de-para de nomes. Requer openpyxl."""
import collections
import datetime
import json
import re
import sys

import openpyxl

ORIGEM, DESTINO = sys.argv[1], sys.argv[2]

# nome original na planilha | produto padronizado | marca/tipo | tamanho
DE_PARA = """
CONDICIONADOR ELSEVE|Condicionador|Elseve|
CONDICIONADOR ELSEVE (400ML)|Condicionador|Elseve|400 ml
DESODORANTE MASCULINO|Desodorante masculino||
ESCOVA|Escova de dentes||
ESCOVA DENTAL|Escova de dentes||
GILETTE|Lâmina de barbear|Gillette|
GILETTE NAY|Lâmina de barbear|Gillette (Nay)|
PAPEL HIGIENICO|Papel higiênico||
PASTA DE DENTE|Pasta de dente||
PASTA DENTAL COLGATE 220G|Pasta de dente|Colgate|220 g
SABONETE LIQUIDO|Sabonete líquido||
AGUA COM GAS|Água com gás||
AGUA COM GAS CRYSTAL (1,99 CADA)|Água com gás|Crystal|
AGUA COM GAS PEDRA (1,19 CADA)|Água com gás|Da Pedra|
AGUA MINERAL C/ GAS|Água com gás||
AGUA MINERAL (0,75 CADA)|Água mineral||
AGUA S/ GAS|Água sem gás||
AGUA S/ GAS (6,29 CADA)|Água sem gás||
AGUA S/ GAS (6,49 CADA)|Água sem gás||
COCA COLA|Coca-Cola||
COCA COLA (200ML)|Coca-Cola||200 ml
COCA COLA 2L|Coca-Cola||2 L
COCA COLA 2L ZERO|Coca-Cola Zero||2 L
COCA COLA S/ ACUCAR (200ML)|Coca-Cola Zero||200 ml
COCA COLA S/ AÇUCAR|Coca-Cola Zero||
COCA COLA ZERO|Coca-Cola Zero||
REFRI SPRITE LATA|Refrigerante Sprite|Lata|300 ml
LEITE|Leite||
LEITE DALIA|Leite|Dália|
LEITE LONGA VIDA|Leite|Longa vida|
LEITE PIRACANJUBA (1,98 CADA)|Leite|Piracanjuba|
LEITE SANTA CLARA|Leite|Santa Clara|
LEITE SANTA CLARA (4,99 CADA)|Leite|Santa Clara|
LEITE DESNATADO|Leite desnatado||
LEITE INTEGRAL|Leite integral||
RACAO CACHORRO|Ração de cachorro||
RAÇÃO|Ração de cachorro||
RAÇÃO CACHORRO MONELO|Ração de cachorro|Monelo|
RAÇÃO MUSA|Ração de cachorro|Musa|
CAFE|Café||
CAFE BOM JESUS|Café|Bom Jesus|
FILTRO CAFE|Filtro de café||
FILTRO DE CAFÉ|Filtro de café||
FILTRO DE PAPEL|Filtro de café|Papel|
ALMONDEGA|Almôndega||
BACON MINI (53,90 O KG)|Bacon|Mini|
BACON SANTA CLARA|Bacon|Santa Clara|
BIFE DE PATINHO (54,90 O KG)|Patinho (bife)||
BIFE DE PATINHO (55,90 O KG)|Patinho (bife)||
BIFE PATINHO PEDACO|Patinho (bife)|Pedaço|
CARNE MOIDA|Carne moída||
CARNE MOIDA (39,98KG)|Carne moída||
CARNE MOIDA (55,90 O KG)|Carne moída||
CARNE MOIDA (59,90 O KG)|Carne moída||
COSTELA BOVINA (34,90 O KG)|Costela bovina||
COXA E SOBRECOXA|Coxa e sobrecoxa de frango||
COXA E SOBRECOXA (14,99 CADA)|Coxa e sobrecoxa de frango||
COXINHA FRANGO REFOGADA (63,90 O KG)|Coxinha de frango||
FILE DE FRANGO|Filé de frango||
FILE DE FRANGO SADIA|Filé de frango|Sadia|
FILE DE PEITO|Filé de frango|Peito|
OSSOBUCO (38,80 O KG)|Ossobuco||
PALETA BOVINA|Paleta bovina||
PALETA BOVINA (44,90 O KG)|Paleta bovina||
PEITO DE FRANGO|Filé de frango|Peito|
SALCHICHAO BORUSSIA|Salsichão|Borússia|
SALSICHAO BORRUSIA (24,90 O KG)|Salsichão|Borússia|
SALSICHAO BORRUSIA (29,49 O KG)|Salsichão|Borússia|
SOBRECOXA|Sobrecoxa de frango||
SOBRECOXA DE FRANGO|Sobrecoxa de frango||
SOBRECOXA FRANGO|Sobrecoxa de frango||
BOMBRIL|Palha de aço|Bombril|
ESPONJA|Esponja de louça||
ESPONJA CARRO|Esponja de carro||
GUARDANAPO|Guardanapo||
GARRAFA TERMICA|Garrafa térmica||
BALA HALLS|Bala|Halls|
BOMBOM LACTA|Bombom|Lacta|
BOMBOM LACTA BRANCO|Bombom|Lacta branco|
BOMBOM NESTLE|Bombom|Nestlé|
CAIXA BOMBOM|Bombom|Caixa|
CAIXA BOMBOM RAFFAELO 90G|Raffaello|Caixa|90 g
RAFFAELO|Raffaello||
CEREAL|Cereal||
CHOCOLATE|Chocolate||
KINDER BUENO|Kinder Bueno||
MERENGUE|Merengue||
SAGU|Sagu||
SORVETE DE MORANGO|Sorvete|Morango|
TORTA MARTA ROCHA (66,90 O KG)|Torta Marta Rocha||
TRIDENT|Chiclete|Trident|
BANANA|Banana||
BANANA CATURA|Banana caturra||
BANANA PRADA|Banana prata||
BANANA PRATA|Banana prata||
LARANJA|Laranja||
MAMAO|Mamão||
ARROZ|Arroz branco||
ARROZ BRANCO|Arroz branco||
ARROZ BRANCO REI ARTHUR|Arroz branco|Rei Arthur|
ARROZ TIO JOAO|Arroz branco|Tio João|
FEIJAO|Feijão||
FEIJAO 1KG|Feijão||1 kg
FEIJAO PRETO|Feijão preto||
PIPOCA|Pipoca||
PIPOCA YOKI|Pipoca|Yoki|
ACUCAR CRYSTAL|Açúcar cristal||
ACUCAR REFINADO|Açúcar refinado||
AÇUCAR REFINADO|Açúcar refinado||
AVEIA DE FLOCOS|Aveia em flocos||
BATATA PALHA|Batata palha||
BATATA PALHA (100G)|Batata palha||100 g
BATATA PALHA (140G)|Batata palha||140 g
BATATA PALHA TUTTI 100G|Batata palha|Tutti|100 g
BATATA PALHA TUTTI 140G|Batata palha|Tutti|140 g
CALDO QUINOR|Caldo|Quinor|
CREAM CHESSE|Cream cheese||
CREME DE LEITE|Creme de leite||
CREME DE LEITE TIROL|Creme de leite|Tirol|
DOCE DE LEITE|Doce de leite||
MUMU|Doce de leite|Mumu|
FARINHA DE TRIGO|Farinha de trigo||
FARINHA|Farinha de trigo||
FERMENTO|Fermento||
FERMENTO ROYAL|Fermento|Royal|
GELEIA DE MORANGO|Geleia de morango||
IOGURTE|Iogurte||
LEITE CONDENSADO|Leite condensado||
LEITE CONDENSADO ITALAC (395G)|Leite condensado|Italac|395 g
LEITE CONDESADO (395G)|Leite condensado||395 g
MARGARINA QUALY|Margarina|Qualy|
MASSA DE TOMATE|Massa de tomate||
MOLHO DE TOMATE|Molho de tomate||
MOLHO DE TOMATE GRANDE|Molho de tomate|Grande|
MORTADELA|Mortadela||
NATA|Nata||
NATA (200G)|Nata||200 g
NATA SANTA CLARA|Nata|Santa Clara|
NOZ NOSCADA|Noz-moscada||
OLEO|Óleo de soja||
OLEO DE SOJA|Óleo de soja||
OLEO SOJA COAMO|Óleo de soja|Coamo|
PEITO DE PERU|Peito de peru||
PRESUNTO|Presunto||
QUEIJO MUSSARELA|Queijo mussarela||
QUEIJO MUSSARELA (45,90KG)|Queijo mussarela||
QUEIJO MUSSARELA (53,90KG)|Queijo mussarela||
QUEIJO MUSSARELA (59 O KG)|Queijo mussarela||
QUEIJO MUSSARELA FATIADO (56,90 O KG)|Queijo mussarela|Fatiado|
QUEIJO MUSSARELA RALADO|Queijo ralado|Mussarela|
QUEIJO RALADO|Queijo ralado||
QUEIJO PARMESSAO|Queijo parmesão||
QUEIJO PARMESSAO RALADO (100G)|Queijo parmesão|Ralado|100 g
REQUEIJAO|Requeijão||
REQUEIJÃO|Requeijão||
REQUEIJAO (400G)|Requeijão||400 g
SAL MOIDO (1KG)|Sal moído||1 kg
SALAME|Salame||
TAPIOCA|Tapioca||
VINAGRE ALCOOL|Vinagre de álcool||
VINAGRE ROSANI MAÇA|Vinagre de maçã|Rosani|
ALFACE|Alface||
ALHO|Alho||
ALHO (29,90KG)|Alho||
ALHO (29,99 O KG)|Alho||
ALHO NOBRE TRITURADO|Alho triturado|Nobre|
ALHO TRITURADO|Alho triturado||
BATATA BRANCA|Batata branca||
BATATA BRANCA (4,49 O KG)|Batata branca||
BATATA BRANCA (4,99 O KG)|Batata branca||
BATATA INGLESA BRANCA|Batata branca||
CEBOLA|Cebola||
CEBOLA (6,99 O KG)|Cebola||
CEBOLA (7,59 O KG)|Cebola||
CENORA|Cenoura||
CENOURA|Cenoura||
COGUMELO|Cogumelo||
COUVE VERDE|Couve||
MILHO|Milho verde||
MILHO VERDE|Milho verde||
MORANGA|Moranga||
REPOLHO|Repolho||
TEMPERO VERDE|Tempero verde||
TOMATE|Tomate||
TOMATE ITALIANO|Tomate italiano||
TOMATE ITALIANO (10,99 O KG)|Tomate italiano||
TOMATE SALADETTE|Tomate italiano|Saladete|
TOMATE LONGA VIDA|Tomate longa vida||
TOMATE PAULISTA|Tomate paulista||
AGUA SANITARIA QBOA (6,99 CADA)|Água sanitária|Qboa|
AGUA SANITARIA YPE|Água sanitária|Ypê|
ALCOOL LIQUIDO|Álcool líquido||
AMACIANTE|Amaciante||
AMACIANTE AQUAFAST|Amaciante|Aquafast|
AMACIANTE GIRANDO SOL|Amaciante|Girando Sol|
AMACIANTE SPLENDO 1L|Amaciante|Splendo|1 L
DESINFETANTE PINHO SOL|Desinfetante|Pinho Sol|
DESINFETANTE YPE|Desinfetante|Ypê|
DETERGENTE GRANDE|Detergente|Grande|
DETERGENTE YPE|Detergente|Ypê|
LAVA ROUPA AQUAFAST|Lava-roupas|Aquafast|
LAVA ROUPA GIRANDO SOL|Lava-roupas|Girando Sol|
LAVA ROUPA PÓ SPLENDO 2.4KG|Lava-roupas em pó|Splendo|2,4 kg
LAVA ROUPA SPLENDO 2L|Lava-roupas|Splendo|2 L
LAVA ROUPAS|Lava-roupas||
LIMPADOR AQUAFAST PERFUM|Limpador perfumado|Aquafast|
TIRA MANCHAS|Tira-manchas||
CAPELETTI|Capeletti||
MASSA ESPAGUETE|Massa espaguete||
MASSA ESPAGUETE (400G)|Massa espaguete||400 g
MASSA ESPAGUETE (500G)|Massa espaguete||500 g
MIOJO|Miojo||
TORTEI|Tortéi||
CASCA PINUS ORQUIDEA|Casca de pinus (orquídea)||
ESSENCIA BAUNILHA|Essência de baunilha||
FERTILIZANTE|Fertilizante||
INSET MAT INSET REFIL|Inseticida (refil)||
MOLHO TARE|Molho tarê||
NESQUIK|Nesquik||
PAPEL ALUMINIO|Papel alumínio||
PILHA DURACELL|Pilha|Duracell|
SUCO MARACUJA PÓ|Suco em pó|Maracujá|
TERRA TURFA GARDEN|Terra turfa|Garden|
VELA 7 DIAS|Vela de 7 dias||
VELA DE 7 DIAS|Vela de 7 dias||
OVO NATUROVOS|Ovos|Naturovos|
OVOS|Ovos||
OVOS AVIMOR|Ovos|Avimor|
OVOS BAMPI|Ovos|Bampi|
OVOS BRANCO|Ovos|Brancos|
OVOS BRANCOS|Ovos|Brancos|
GROSTOLI|Grostoli||
RISOLE DE QUEIJO|Risole de queijo||
RISOLI QUEIJO|Risole de queijo||
RISSOLE QUEIJO|Risole de queijo||
RISOLI FRANGO|Risole de frango||
RISSOLE FRANGO|Risole de frango||
PAO CACETINHO|Pão francês (cacetinho)||
PAO CACETINHO (11,90 O KG)|Pão francês (cacetinho)||
PAO CACETINHO (16,90 O KG)|Pão francês (cacetinho)||
PAO FRANCES|Pão francês (cacetinho)||
PAO INTEGRAL FORMA|Pão de forma integral||
"""

# Linhas sem produto identificado, excluídas a pedido do dono dos dados.
EXCLUIR = {"DESCONHECIDO", "T"}

# Só para produtos que na planilha apareciam em mais de uma categoria.
CATEGORIA_UNIFICADA = {
    "Leite": "LEITE", "Leite desnatado": "LEITE", "Leite integral": "LEITE",
    "Ovos": "OVOS", "Fermento": "LATICINIOS", "Batata palha": "LATICINIOS",
    "Farinha de trigo": "LATICINIOS", "Arroz branco": "GRAOS",
    "Filtro de café": "COZINHA",
}

CATEGORIAS = {
    "BANHEIRO": "Banheiro", "BEBIDA": "Bebida", "CACHORRA": "Cachorra", "CAFE": "Café",
    "CARNE": "Carne", "COZINHA": "Cozinha", "DESCONHECIDO": "Desconhecido", "DOCE": "Doce",
    "FRUTA": "Fruta", "GRAOS": "Grãos", "LATICINIOS": "Laticínios", "LEGUME": "Legume",
    "LEITE": "Leite", "LIMPEZA": "Limpeza", "MASSA": "Massa", "OUTRO": "Outro",
    "OVOS": "Ovos", "PADARIA": "Padaria", "PAO": "Pão",
}
MERCADOS = {
    "VIA ATACADISTA": "Via Atacadista", "ZAFFARI": "Zaffari", "ANDREAZZA": "Andreazza",
    "ITALIA": "Itália", "CARREFOUR": "Carrefour", "MULTI": "Multi",
}

# Vendidos em embalagem: "0,400Kg" significa 1 pacote de 400 g (compara com os "1").
EMBALADOS = {
    "Óleo de soja", "Batata palha", "Tapioca", "Café", "Margarina", "Requeijão", "Nata",
    "Doce de leite", "Fermento", "Massa espaguete", "Pipoca", "Bombom", "Raffaello",
    "Leite", "Leite desnatado", "Leite integral",
}
# Comparados por litro/quilo: "1 garrafa de 2 L" vira 2 L.
POR_MEDIDA = {"Coca-Cola", "Coca-Cola Zero", "Amaciante", "Lava-roupas", "Lava-roupas em pó"}

SUPOSICOES = [
    ("Pão francês (cacetinho)", ["PAO CACETINHO", "PAO FRANCES"], "Cacetinho é o nome gaúcho do pão francês."),
    ("Escova de dentes", ["ESCOVA"], "\"ESCOVA\" (4 unidades, categoria Banheiro) foi tratada como escova de dentes."),
    ("Farinha de trigo", ["FARINHA"], "\"FARINHA\" de 5 kg foi tratada como farinha de trigo."),
    ("Arroz branco", ["ARROZ", "ARROZ TIO JOAO"], "Arroz sem tipo informado foi tratado como branco."),
    ("Milho verde", ["MILHO"], "\"MILHO\" foi tratado como milho verde."),
    ("Filtro de café", ["FILTRO DE PAPEL"], "Filtro de papel foi tratado como filtro de café."),
    ("Queijo ralado", ["QUEIJO MUSSARELA RALADO"], "Mussarela ralada ficou junto do queijo ralado."),
    ("Tomate italiano", ["TOMATE SALADETTE"], "Saladete foi tratado como tomate italiano."),
    ("Ração de cachorro", ["RAÇÃO MUSA", "RAÇÃO CACHORRO MONELO"], "Todas as rações viraram um produto só (Musa e Monelo ficaram como tipo)."),
]
# Parecidos que NÃO juntei: aparecem como sugestão para você decidir.
DUVIDAS = [
    ("Feijão", "Feijão preto"),
    ("Água mineral", "Água com gás"), ("Banana", "Banana prata"),
    ("Leite", "Leite integral"), ("Tomate", "Tomate longa vida"),
]


def quantidade(texto, produto, tamanho):
    """Devolve (quantidade, unidade, tamanho) a partir do texto da planilha."""
    t = str(texto).strip().upper()
    if t == "-":
        return None, "un", tamanho
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*(KG|G|ML|L|CACHO|CAIXAS|PC)?", t)
    if not m:
        raise ValueError(f"quantidade não reconhecida: {texto!r} ({produto})")
    n = float(m.group(1).replace(",", "."))
    u = m.group(2)
    if u in ("KG", "L"):
        qtd, un = n, "kg" if u == "KG" else "L"
    elif u in ("G", "ML"):
        qtd, un = n / 1000, "kg" if u == "G" else "L"
    else:
        qtd, un = n, "un"

    # "30" ou "50" guardanapos é o conteúdo de 1 pacote
    if produto == "Guardanapo":
        return 1.0, "un", f"{qtd:g} folhas" if qtd > 1 else tamanho

    if produto in EMBALADOS and un != "un":
        return 1.0, "un", tamanho or formata_tamanho(qtd, un)
    if produto in POR_MEDIDA and un == "un" and tamanho:
        por_un, medida = le_tamanho(tamanho)
        return round(qtd * por_un, 3), medida, tamanho
    return qtd, un, tamanho


def formata_tamanho(q, un):
    if q < 1:
        return f"{q * 1000:g} {'g' if un == 'kg' else 'ml'}"
    return f"{q:g} {un}".replace(".", ",")


def le_tamanho(t):
    n, u = t.split()
    n = float(n.replace(",", "."))
    return {"g": (n / 1000, "kg"), "ml": (n / 1000, "L"), "kg": (n, "kg"), "L": (n, "L")}[u]


mapa = {}
for linha in DE_PARA.strip().splitlines():
    orig, prod, marca, tam = linha.split("|")
    assert orig not in mapa, orig
    mapa[orig] = (prod, marca, tam)

wb = openpyxl.load_workbook(ORIGEM, data_only=True)
linhas = [r for r in wb["Compras"].iter_rows(min_row=2, values_only=True)
          if any(v is not None for v in r) and r[1] not in EXCLUIR]

faltando = sorted({r[1] for r in linhas} - set(mapa))
sobrando = sorted(set(mapa) - {r[1] for r in linhas})
assert not faltando and not sobrando, (faltando, sobrando)

compras, categorias_vistas = [], collections.defaultdict(collections.Counter)
apelidos = {}
for r in linhas:
    mercado, nome, cat, qtd_txt, qtd_num, valor, data_orig, data_ciclo, _, _, obs = r
    prod, marca, tam = mapa[nome]
    categorias_vistas[prod][cat] += 1
    qtd, un, tam_final = quantidade(qtd_txt, prod, tam)
    # confere a leitura da quantidade contra a coluna numérica da própria planilha
    if qtd_num is not None:
        bruto = float(re.match(r"[\d.,]+", str(qtd_txt)).group().replace(",", "."))
        assert abs(bruto - qtd_num) < 1e-9 or str(qtd_txt).upper().endswith(("G", "ML")), (r,)
    assert abs(valor * 100 - round(valor * 100)) < 1e-6, ("mais de 2 casas", r)
    if obs and "2028" in obs:
        obs = "Ano constava como 2028 no PDF; 2026 confirmado."
    compras.append({
        "produto": prod, "mercado": MERCADOS[mercado], "data": data_ciclo.date().isoformat(),
        "qtd": qtd, "unidade": un, "valor": round(valor * 100), "nome_original": nome,
        "marca": marca, "tamanho": tam_final, "qtd_original": str(qtd_txt), "obs": obs or "",
    })
    apelidos.setdefault(nome, {"nome": nome, "produto": prod, "marca": marca, "tamanho": tam})

produtos = []
for prod, cats in sorted(categorias_vistas.items()):
    if prod in CATEGORIA_UNIFICADA:
        cat = CATEGORIA_UNIFICADA[prod]
    else:
        assert len(cats) == 1, ("categoria em conflito", prod, cats)
        cat = next(iter(cats))
    produtos.append({"nome": prod, "categoria": CATEGORIAS[cat]})

# Seleção e estoque que já estavam na aba Projeção
lista = {}
marcadas = collections.defaultdict(list)  # produto -> [(marcada?, quantidade)]
for r in wb["Projeção"].iter_rows(min_row=2, max_col=14, values_only=True):
    if r[0] in mapa and r[10] in ("Sim", "Não"):
        prod = mapa[r[0]][0]
        item = lista.setdefault(prod, {"produto": prod, "incluir": 0, "estoque": None, "qtd": None})
        marcadas[prod].append((r[10] == "Sim", r[3]))
        if r[10] == "Sim":
            item["incluir"] = 1
        if r[11] not in (None, ""):
            item["estoque"] = (item["estoque"] or 0) + float(r[11])

# Se só parte dos nomes juntados estava "Sim", mantém a quantidade só dessa parte.
for prod, linhas_prod in marcadas.items():
    if len({sim for sim, _ in linhas_prod}) > 1:
        lista[prod]["qtd"] = round(sum(q for sim, q in linhas_prod if sim), 3)

orcamento = wb["Painel"]["B34"].value
dados = {
    "produtos": produtos,
    "apelidos": list(apelidos.values()),
    "compras": compras,
    "lista": list(lista.values()),
    "suposicoes": [{"produto": p, "nomes": n, "motivo": m} for p, n, m in SUPOSICOES],
    "duvidas": DUVIDAS,
    "config": {"orcamento": round(float(orcamento) * 100), "dia_inicio": 20},
}
with open(DESTINO, "w", encoding="utf-8") as f:
    json.dump(dados, f, ensure_ascii=False, indent=1)

print("compras", len(compras), "total", sum(c["valor"] for c in compras) / 100)
print("nomes originais", len(apelidos), "-> produtos", len(produtos))
print("lista: itens", len(lista), "marcados", sum(i["incluir"] for i in lista.values()))
