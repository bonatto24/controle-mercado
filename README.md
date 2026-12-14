# Controle de Mercado

Sistema para controlar as compras de mercado no próprio computador, no lugar de uma planilha.
Feito em Python com SQLite: não precisa instalar pacotes, servidor de banco nem ter internet para usar.

- [Como rodar](#como-rodar)
- [Como usar](#como-usar)
- [Onde ficam os dados](#onde-ficam-os-dados)
- [Padronização dos nomes](#padronização-dos-nomes)
- [Perguntas e respostas](#perguntas-e-respostas)
- [Estrutura do projeto](#estrutura-do-projeto)

## Como rodar

**Requisito:** [Python](https://www.python.org/downloads/) 3.8 ou mais novo.

### Windows

1. Baixe o projeto (botão **Code → Download ZIP**, ou `git clone`).
2. Se baixou o ZIP, **extraia** para uma pasta sua. Não abra de dentro do ZIP.
3. Dê dois cliques em `iniciar.bat`.
4. O navegador abre em <http://127.0.0.1:8765>.
5. Para encerrar, feche a janela preta.

Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações → Executar assim mesmo**.
Ao instalar o Python, marque a opção **Add python.exe to PATH**.

### Linux ou macOS

```bash
python3 app.py
```

## Como usar

### Lançar uma compra

1. Abra **Lançar compra** e informe o mercado e a data.
2. Digite o produto como está na nota. O sistema reconhece o produto ou sugere os parecidos.
3. Se for realmente novo, escolha **é produto novo** e a categoria.
4. Informe quantidade, unidade (`un`, `kg` ou `L`) e o **valor total** do item.
5. **Adicionar item** já grava. Não existe botão "salvar" no final.

### Telas

| Tela | Para que serve |
|---|---|
| Painel | Gasto por ciclo, por categoria e por mercado, e orçamento |
| Lançar compra | Entrada dos itens da nota |
| Compras | Buscar, editar, excluir e exportar para o Excel (CSV) |
| Produtos | Incluir, renomear, mudar categoria, unificar e ver o menor preço por mercado |
| Lista de compras | O que comprar, descontando o que há em casa, com custo estimado e impressão |
| Padronização | Junções a confirmar, produtos parecidos e a tabela "nome usado → produto" |

### O que é um ciclo

Cada ciclo vai do **dia 20 ao dia 19** do mês seguinte, como na planilha original.
Uma compra feita no dia 20 já entra no ciclo novo.

## Onde ficam os dados

| Arquivo | O que é |
|---|---|
| `dados_iniciais.json` | Histórico que veio da planilha. Usado **só na primeira vez** que o sistema abre |
| `dados/mercado.db` | O seu banco. Tudo o que você grava fica aqui |
| `dados/backups/` | Cópia automática a cada vez que o sistema abre (guarda as últimas 15) |

- A pasta `dados/` está no `.gitignore`: **o que você lançar não é enviado ao GitHub**.
- Já o `dados_iniciais.json` faz parte do repositório, então o histórico inicial (mercados, datas e valores) é visível a quem acessar o projeto.
- **Para atualizar o sistema ou trocar de computador**, preserve ou copie a pasta `dados/`.
- **Para voltar um backup:** feche o sistema, apague `dados/mercado.db` e copie um arquivo de `dados/backups/` com esse nome.
- **Vindo da primeira versão (ZIP):** copie a sua pasta `dados/` para dentro da nova antes de abrir.
  Os ajustes abaixo são aplicados sozinhos e os seus lançamentos são mantidos.

## Padronização dos nomes

**Por quê:** na planilha, o mesmo produto aparecia escrito de várias formas. Isso dividia o histórico
e impedia comparar preços. Foram **242 nomes** que viraram **133 produtos**.

| Situação | Exemplo | Como ficou |
|---|---|---|
| Erro de digitação | `LEITE CONDESADO`, `CENORA` | Leite condensado, Cenoura |
| Preço anotado no nome | `CARNE MOIDA (59,90 O KG)` | Carne moída |
| Tamanho no nome | `NATA (200G)` | Nata, tamanho `200 g` |
| Marca no nome | `OVOS BAMPI` | Ovos, marca `Bampi` |
| Abreviação | `AGUA MINERAL C/ GAS` | Água com gás |
| Outro jeito de dizer | `COCA COLA S/ AÇUCAR` | Coca-Cola Zero |
| Nome regional | `PAO CACETINHO`, `MUMU` | Pão francês, Doce de leite |
| Mesmo corte | `PEITO DE FRANGO`, `FILE DE PEITO` | Filé de frango |

**O que não é juntado:** itens que são de fato diferentes, como com gás e sem gás, normal e zero,
integral e desnatado, banana prata e caturra.

### Decisões confirmadas

- **Mumu** é doce de leite.
- **Peito de frango** é filé de frango.
- **Compras sem identificação** (`DESCONHECIDO` e `T`, 20 itens) foram excluídas.
- **A data de 2028** em uma compra de pão foi mantida como 2026.

### Suposições ainda em aberto

Aparecem na tela **Padronização**, onde dá para confirmar ou desfazer:

- `ESCOVA` (4 unidades, Banheiro) → escova de dentes
- `FARINHA` (5 kg) → farinha de trigo
- `ARROZ` e `ARROZ TIO JOAO` → arroz branco
- `MILHO` → milho verde
- `FILTRO DE PAPEL` → filtro de café
- `QUEIJO MUSSARELA RALADO` → queijo ralado
- `TOMATE SALADETTE` → tomate italiano
- `RAÇÃO MUSA` e `RAÇÃO CACHORRO MONELO` → ração de cachorro
- `PAO CACETINHO` e `PAO FRANCES` → o mesmo pão

### Como um nome novo é reconhecido

1. Se essa grafia já foi usada, vai para o mesmo produto.
2. Senão, aplica as regras (acentos, plural, abreviações, erros comuns, nomes regionais).
3. Senão, tenta separar uma marca conhecida ("leite condensado tirol").
4. Senão, **apenas sugere** os parecidos e espera você decidir.

O sistema não junta por semelhança sozinho porque nomes parecidos podem ser produtos diferentes
("leite de coco" e "doce de leite", por exemplo), e uma junção errada distorce os preços.

Para ensinar uma regra nova, acrescente uma linha na lista `SINONIMOS` em `padronizacao.py`.

## Perguntas e respostas

**Por que o total é menor que o da planilha?**
Por causa da exclusão das 20 compras sem identificação (R$ 332,38).

| Ciclo (2026) | Planilha | Sistema |
|---|---:|---:|
| 20/07 a 19/08 | R$ 2.438,01 | R$ 2.295,97 |
| 20/08 a 19/09 | R$ 2.707,88 | R$ 2.644,08 |
| 20/09 a 19/10 | R$ 2.058,07 | R$ 1.943,52 |
| 20/10 a 19/11 | R$ 350,77 | R$ 338,78 |
| **Total** | **R$ 7.554,73** | **R$ 7.222,35** |

**Por que o ciclo de 20/10 a 19/11 tem tão pouco?**
Os registros da planilha param em 21/10/2026. Por isso ele não entra na média nem serve de base para a lista.

**Por que a lista de compras estima um valor diferente da planilha?**
Com os nomes unificados, cada produto usa o menor preço entre todas as grafias
(R$ 979,69 no sistema e R$ 987,31 na planilha).

**O preço mostrado é o de hoje?**
Não. É o menor preço já pago. Confira marca e embalagem na hora da compra.

**Por que aparecem unidades diferentes para um produto?**
A planilha misturava contagem, peso e volume. O sistema só compara preços dentro da mesma unidade.

**Por que Python e SQLite?**
Os dados ficam em um arquivo no seu computador, sem instalar mais nada. O navegador é só a tela.

**Dá para acessar pelo celular ou por outro computador?**
Não. O sistema só aceita acesso da própria máquina, porque não tem login.

**A porta 8765 está ocupada. E agora?**
O sistema tenta as seguintes sozinho. O endereço certo aparece na janela.

## Estrutura do projeto

```
iniciar.bat               atalho para Windows
app.py                    servidor local
banco.py                  banco de dados e regras de gravação
padronizacao.py           reconhecimento de nomes
static/                   telas (HTML, CSS e JavaScript)
dados_iniciais.json       histórico inicial
ferramentas/gerar_dados.py  como o histórico inicial foi gerado a partir da planilha
```

`ferramentas/gerar_dados.py` só é necessário para refazer o `dados_iniciais.json`. Ele usa o pacote
`openpyxl` e a planilha original, que não está no repositório:

```bash
python ferramentas/gerar_dados.py planilha.xlsx dados_iniciais.json
```

## Limitações

- Um usuário, no próprio computador, sem login.
- Testado em Linux com Chrome. O `iniciar.bat` ainda não foi testado em um Windows.
