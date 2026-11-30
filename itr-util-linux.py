import xml.etree.ElementTree as ET
import os
from datetime import date, datetime
import argparse
import sqlite3
from tabulate import tabulate
from itertools import islice
import re
import shutil
import platform
from pathlib import Path


parser = argparse.ArgumentParser(description='Ferramenta para análise de ITR.')
subparsers = parser.add_subparsers(dest='comando', required=True)

anoAtual = default=date.today().year
anoPassado = anoAtual - 1

parser_diff = subparsers.add_parser('diff', help='Mostra quem falta fazer a declaração do ITR.')
parser_diff.add_argument('--ano1', type=str, default=str(anoPassado), help='Ano do ITR a ser tomado como guia')
parser_diff.add_argument('--ano2', type=str, default=str(anoAtual), help='Ano do ITR a ser analisado')
parser_diff.add_argument('--ordem', default='alf', help='ordem: alf: alfabetica, isent: não isentos primeiro')
parser_diff.add_argument('--base', choices=['transmitidos', 'todos'], default='transmitidos', help='declarações do ano guia usadas como base: transmitidos (padrão) ou todos (inclui não transmitidos)')
parser_diff.add_argument('--saida', default='saida.txt', help='caminho do arquivo o qual será escrito o relatorio')

parser_procura = subparsers.add_parser('procura', help='Mostra anos do ITR em que se tem informações')
parser_procura.add_argument('--nirf', type=str, help='NIRF a ser pesquisado')
parser_procura.add_argument('--cpf', type=str, help='CPF a ser pesquisado')

parser_infocpf = subparsers.add_parser('info-cpf', help='Mostra as informações relevantes de todos os ITRs de um ano a partir de CPF')
parser_infocpf.add_argument('--ano', type=str, default=str(anoPassado), help='ano a ser pesquisado')
parser_infocpf.add_argument('--cpf', type=str, help='CPF a ser pesquisado')

parser_nomecpf = subparsers.add_parser('nome-cpf', help='Procura CPF na base de dados por meio do nome')
parser_nomecpf.add_argument('--nome', type=str, help='Nome a ser pesquisado')

parser_estatano = subparsers.add_parser('estatisticas', help='Mostra estatisticas do ITR')

parser_abandono = subparsers.add_parser('abandono', help='Mostra quem fez no ano anterior mas fez em outro lugar no ano informado')
parser_abandono.add_argument('--ano', type=str, default=str(anoAtual), help='ano a ser pesquisado')

parser_cache = subparsers.add_parser('atualizar', help='Atualiza o cache')

args = parser.parse_args()

installDir = 'C:'
itrDir = f'{installDir}\\Arquivos de Programas RFB'

if platform.system() == "Windows":
    itrDir = Path(r"C:\Arquivos de Programas RFB")
else:
    itrDir = Path.home() / 'ProgramasRFB'

# criar banco de dados sqlite se nao existir

# Schema padrão
SCHEMA = """
CREATE TABLE IF NOT EXISTS declaracoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mtime INTEGER,
    path TEXT,
    ano INTEGER,
    transmitido INTEGER,
    nirf TEXT,
    incra TEXT,
    isento INTEGER,
    motivo INTEGER,
    area INTEGER,
    logradouro TEXT,
    condomino INTEGER,
    cpf TEXT,
    nome TEXT,
    data_nasc TEXT,
    logradouro_cont TEXT,
    area_preservacao_permanente INTEGER,
    area_reserva_legal INTEGER,
    areaReservaParticular INTEGER,
    area_interesse_ecologico INTEGER,
    area_servidao_florestal INTEGER,
    area_florestas_nativas INTEGER,
    area_alagada INTEGER,
    area_ocupada INTEGER,
    area_produtos_vegetais INTEGER,
    area_em_descanso INTEGER,
    area_reflorestamento INTEGER,
    area_pastagens INTEGER,
    area_exploracao_extrativa INTEGER,
    area_atividade_granjeira INTEGER,
    area_frustracao_safra INTEGER,
    area_utilizada_pela_ar INTEGER,
    valor_total_imovel INTEGER,
    valor_benfeitorias INTEGER,
    valor_culturas INTEGER,
    imposto_devido INTEGER
);
CREATE TABLE IF NOT EXISTS condominos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_declaracao INTEGER,
    cpf TEXT,
    nome TEXT,
    percentual INTEGER
);
CREATE TABLE IF NOT EXISTS meta (
    chave TEXT PRIMARY KEY,
    valor TEXT
);
"""
with sqlite3.connect("itr.db") as conn:
    cursor = conn.cursor()
    cursor.executescript(SCHEMA)
    
def numero(valor):
    valor = valor.strip()

    if ',' in valor:
        valor = valor.replace('.', '').replace(',', '.')

    elif valor.count('.') > 1:
        partes = valor.rsplit('.', 1)
        valor = partes[0].replace('.', '') + '.' + partes[1]

    return float(valor)

def extrairDec(dec, ano, itrTransmitido, nirf):
    tree = ET.parse(dec)
    root = tree.getroot()
    dic = {
        'ano': ano,
        'transmitido': itrTransmitido,
        'nirf': nirf,
        'incra': root[0].attrib['codigoIncra'],
        'isento': root[0].attrib['isento'],
        'motivo': root[0].attrib['motivoIsencao'],
        'area': root[0].attrib['areaTotal'],
        'logradouro': root[0].attrib['logradouro'],
        'condomino': root[0].attrib['pertenceCondominio'],
        'cpf': root[1].attrib['ni'].replace(".", "").replace("-", ""),
        'nome': root[1].attrib['nomeContribuinte'],
        'dataNasc': root[1].attrib['dataNascimento'],
        'logradouroCont': root[1].attrib['logradouro'],
        'demaisCondominos': [],
        # utilização
        #'areaTotalImovel': root[4][0].attrib['areaTotalImovel'],
        'areaPreservacaoPermanente': numero(root[4][0].attrib['areaPreservacaoPermanente']),
        'areaReservaLegal': numero(root[4][0].attrib['areaReservaLegal']),
        'areaReservaParticular': numero(root[4][0].attrib['areaReservaParticular']),
        'areaInteresseEcologico': numero(root[4][0].attrib['areaInteresseEcologico']),
        'areaServidaoFlorestal': numero(root[4][0].attrib['areaServidaoFlorestal']),
        'areaFlorestasNativas': numero(root[4][0].attrib['areaFlorestasNativas']),
        'areaAlagada': numero(root[4][0].attrib['areaAlagada']), 
        #'areaTributavel': root[4][0].attrib['areaTributavel'],
            'areaOcupada': numero(root[4][0].attrib['areaOcupada']),
        #'areaAproveitavel': root[4][0].attrib['areaAproveitavel'],
            'areaProdutosVegetais': numero(root[4][1].attrib['areaProdutosVegetais']),
        'areaEmDescanso': numero(root[4][1].attrib['areaEmDescanso']),
        'areaReflorestamento': numero(root[4][1].attrib['areaReflorestamento']),
        'areaPastagens': numero(root[4][1].attrib['areaPastagens']),
        'areaExploracaoExtrativa': numero(root[4][1].attrib['areaExploracaoExtrativa']),
        'AreaAtividadeGranjeira': numero(root[4][1].attrib['areaAtividadeGranjeira']),
        'areaFrustracaoSafra': numero(root[4][1].attrib['areaFrustracaoSafra']),
        'areaUtilizadaPelaAr': numero(root[4][1].attrib['areaUtilizadaPelaAR']),
        # imposto
        'valorTotalImovel': numero(root[6].attrib['valorTotalImovel']),
        'valorBenfeitorias': numero(root[6].attrib['valorBenfeitorias']),
        'valorCulturas': numero(root[6].attrib['valorCulturas']),
        #'valorTerraNua': root[6].attrib['valorTerraNua'],
        'impostoDevido': numero(root[6].attrib['impostoDevido']),
    }
    demaisCondominos = root[2]
    for item in demaisCondominos:
        dic['demaisCondominos'].append({
            'cpf': item.attrib['ni'].replace(".", "").replace("-", ""),
            'nome': item.attrib['nome'],
            'percentual': numero(item.attrib['percentual'])
        })

    return dic

def salvarCondominos(cursor, id_declaracao, condominos):
    # substitui os condôminos da declaração pelos lidos do XML
    cursor.execute("DELETE FROM condominos WHERE id_declaracao = ?", (id_declaracao,))
    for condomino in condominos:
        cursor.execute("""
            INSERT INTO condominos
            (id_declaracao, cpf, nome, percentual)
            VALUES (?, ?, ?, ?)
            """, (
                id_declaracao,
                condomino['cpf'],
                condomino['nome'],
                condomino['percentual']
                ))

# coluna no banco -> chave do dicionário retornado por extrairDec
COLUNAS_DEC = {
    'ano': 'ano',
    'transmitido': 'transmitido',
    'nirf': 'nirf',
    'incra': 'incra',
    'isento': 'isento',
    'motivo': 'motivo',
    'area': 'area',
    'logradouro': 'logradouro',
    'condomino': 'condomino',
    'cpf': 'cpf',
    'nome': 'nome',
    'data_nasc': 'dataNasc',
    'logradouro_cont': 'logradouroCont',
    'area_preservacao_permanente': 'areaPreservacaoPermanente',
    'area_reserva_legal': 'areaReservaLegal',
    'areaReservaParticular': 'areaReservaParticular',
    'area_interesse_ecologico': 'areaInteresseEcologico',
    'area_servidao_florestal': 'areaServidaoFlorestal',
    'area_florestas_nativas': 'areaFlorestasNativas',
    'area_alagada': 'areaAlagada',
    'area_ocupada': 'areaOcupada',
    'area_produtos_vegetais': 'areaProdutosVegetais',
    'area_em_descanso': 'areaEmDescanso',
    'area_reflorestamento': 'areaReflorestamento',
    'area_pastagens': 'areaPastagens',
    'area_exploracao_extrativa': 'areaExploracaoExtrativa',
    'area_atividade_granjeira': 'AreaAtividadeGranjeira',
    'area_frustracao_safra': 'areaFrustracaoSafra',
    'area_utilizada_pela_ar': 'areaUtilizadaPelaAr',
    'valor_total_imovel': 'valorTotalImovel',
    'valor_benfeitorias': 'valorBenfeitorias',
    'valor_culturas': 'valorCulturas',
    'imposto_devido': 'impostoDevido',
}

def atualizarCache():
    # Usa o mtime da última declaração modificada (guardado na tabela meta) como marca:
    # só os XML modificados depois dela são lidos de novo. Declarações que ainda não
    # estão no banco são sempre lidas, e o status de transmissão é sempre conferido.
    itrAnosDir = sorted(item for item in os.listdir(itrDir) if item.startswith('ITR'))
    excludeFiles = ['iddeclaracoes.conf', 'iddeclaracoes.xml', 'release_properties.xml']
    colunas = list(COLUNAS_DEC)

    inseridas = atualizadas = transmissoes = 0

    with sqlite3.connect('itr.db') as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT valor FROM meta WHERE chave = 'ultima_mtime'")
        linha = cursor.fetchone()
        ultimaMtime = int(linha[0]) if linha else 0
        novaUltimaMtime = ultimaMtime

        cache = {
            path: (id_dec, mtime, transmitido)
            for id_dec, path, mtime, transmitido
            in cursor.execute("SELECT id, path, mtime, transmitido FROM declaracoes")
        }

        for anoDir in itrAnosDir:
            fullPath = itrDir / anoDir / 'aplicacao' / 'dados'
            transPath = itrDir / anoDir / 'transmitidas'
            ano = anoDir.replace('ITR', '')

            nirfsTransmitidos = set()
            if transPath.is_dir():
                for x in os.listdir(transPath):
                    m = re.search(r'^(\d+)-ITR', x)
                    if x.endswith('.DEC') and m:
                        nirfsTransmitidos.add(m.group(1))

            if not fullPath.is_dir():
                continue

            for nirf in os.listdir(fullPath):
                if nirf in excludeFiles:
                    continue

                dec = fullPath / nirf / f'{nirf}.xml'
                try:
                    mtime = int(os.path.getmtime(dec))
                except FileNotFoundError:
                    continue

                novaUltimaMtime = max(novaUltimaMtime, mtime)
                transmitido = nirf in nirfsTransmitidos
                registro = cache.get(str(dec))

                if registro is not None and (mtime <= ultimaMtime or mtime == registro[1]):
                    # XML não mudou: só confere se foi transmitido depois
                    if bool(registro[2]) != transmitido:
                        cursor.execute(
                            "UPDATE declaracoes SET transmitido = ? WHERE id = ?",
                            (transmitido, registro[0])
                        )
                        transmissoes += 1
                    continue

                dados = extrairDec(dec, ano, transmitido, nirf)
                valores = [dados[COLUNAS_DEC[c]] for c in colunas]

                if registro is None:
                    cursor.execute(
                        f"INSERT INTO declaracoes (path, mtime, {', '.join(colunas)}) "
                        f"VALUES ({', '.join(['?'] * (len(colunas) + 2))})",
                        [str(dec), mtime] + valores
                    )
                    id_declaracao = cursor.lastrowid
                    inseridas += 1
                else:
                    cursor.execute(
                        f"UPDATE declaracoes SET mtime = ?, {', '.join(c + ' = ?' for c in colunas)} "
                        f"WHERE id = ?",
                        [mtime] + valores + [registro[0]]
                    )
                    id_declaracao = registro[0]
                    atualizadas += 1

                salvarCondominos(cursor, id_declaracao, dados['demaisCondominos'])

        cursor.execute(
            "INSERT OR REPLACE INTO meta (chave, valor) VALUES ('ultima_mtime', ?)",
            (str(novaUltimaMtime),)
        )

    print(f'Novas: {inseridas}  Modificadas: {atualizadas}  Transmissão alterada: {transmissoes}')

# controllers

def tabela_colunas(dicionarios, nome_coluna='Declaração'):
    if not dicionarios:
        return

    largura_terminal = shutil.get_terminal_size().columns

    campos = []
    for d in dicionarios:
        for campo in d:
            if campo not in campos:
                campos.append(campo)

    largura_campo = max(
        len(str(nome_coluna)),
        *(len(str(campo)) for campo in campos)
    )

    larguras = []

    for d in dicionarios:
        largura = max(
            [len(f'Dec {dicionarios.index(d) + 1}')]
            + [len(str(d.get(campo, ''))) for campo in campos]
        )

        larguras.append(largura + 6)

    espaco_base = largura_campo + 4

    quantidade_por_tabela = 0
    espaco_usado = espaco_base

    for largura in larguras:
        if espaco_usado + largura + 1 <= largura_terminal:
            espaco_usado += largura + 1
            quantidade_por_tabela += 1
        else:
            break

    quantidade_por_tabela = max(1, quantidade_por_tabela)

    for inicio in range(0, len(dicionarios), quantidade_por_tabela):
        grupo = dicionarios[inicio:inicio + quantidade_por_tabela]

        headers = [nome_coluna] + [
            f'Dec {inicio + i + 1}'
            for i in range(len(grupo))
        ]

        linhas = []

        for campo in campos:
            linha = [campo]

            for d in grupo:
                linha.append(d.get(campo, ''))

            linhas.append(linha)

        print(tabulate(
            linhas,
            headers=headers,
            tablefmt='grid'
        ))

        if inicio + quantidade_por_tabela < len(dicionarios):
            print()

def extrair_parte(dicionario, chave_inicio, chave_fim):
    """Extrai uma parte do dicionário da chave_inicio até chave_fim (inclusive)"""
    chaves = list(dicionario)
    inicio = chaves.index(chave_inicio)
    fim = chaves.index(chave_fim)
    
    fatia = chaves[inicio:fim+1]
    return {chave: dicionario[chave] for chave in fatia}
    
def anosNirf(nirf):
    with sqlite3.connect("itr.db") as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT ano, COUNT(*)
            FROM declaracoes
            WHERE nirf = ?
            GROUP BY ano
            ORDER BY CAST(ano AS INTEGER)
        """, (nirf,))

        resultado = [row for row in cursor.fetchall()]
        
    return resultado

def anosCpf (cpf):
    cpf = cpf.replace(".", "").replace("-", "")
    
    with sqlite3.connect("itr.db") as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT ano, COUNT(DISTINCT declaracoes.id)
            FROM declaracoes
            LEFT JOIN condominos
                ON condominos.id_declaracao = declaracoes.id
            WHERE declaracoes.cpf = ? OR condominos.cpf = ?
            GROUP BY ano
            ORDER BY CAST(ano AS INTEGER)
        """, (cpf, cpf))

        resultado = [row for row in cursor.fetchall()]
    
    return resultado
     
def infoCpf (cpf, ano):
    cpf = cpf.replace(".", "").replace("-", "")
    
    with sqlite3.connect("itr.db") as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT DISTINCT declaracoes.*
            FROM declaracoes
            LEFT JOIN condominos ON condominos.id_declaracao = declaracoes.id
            WHERE (declaracoes.cpf = ? OR condominos.cpf = ?) AND declaracoes.ano = ?
            ORDER BY declaracoes.nirf
        """, (cpf, cpf, ano))

        resultado = [dict(row) for row in cursor.fetchall()]

        for itr in resultado:
            cursor.execute("""
                SELECT cpf, nome, percentual
                FROM condominos
                WHERE id_declaracao = ?
                ORDER BY id
            """, (itr['id'],))
            itr['condominos'] = [dict(row) for row in cursor.fetchall()]
        
    return resultado
           
def nomeCpf (nome):
    with sqlite3.connect("itr.db") as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT cpf, nome, GROUP_CONCAT(DISTINCT tipo)
            FROM (
                SELECT cpf, nome, 'contribuinte' AS tipo
                FROM declaracoes
                WHERE nome LIKE ?
                UNION ALL
                SELECT cpf, nome, 'condômino' AS tipo
                FROM condominos
                WHERE nome LIKE ?
            )
            GROUP BY cpf, nome
            ORDER BY nome
        """, (f"%{nome}%", f"%{nome}%"))

        resultado = [row for row in cursor.fetchall()]
        
    return resultado

def diff (ano1, ano2, ordem, base='transmitidos'):
    with sqlite3.connect("itr.db") as conn:
        cursor = conn.cursor()
        
        ordemQuery = ''
        if ordem == 'alf':
            ordemQuery = 'ORDER BY d1.nome'
        elif ordem == 'isent':
            ordemQuery = 'ORDER BY d1.isento DESC, d1.nome'

        baseQuery = 'AND d1.transmitido = TRUE' if base == 'transmitidos' else ''

        query = f"""
            SELECT 
                d1.nirf,
                d1.nome,
                d1.area,
                d1.isento,
                d1.motivo,
                d1.imposto_devido,
                d1.valor_total_imovel
            FROM declaracoes d1
            WHERE 
                d1.ano = ?
                {baseQuery}
                AND NOT EXISTS (
                    SELECT 1
                    FROM declaracoes d2
                    WHERE d2.ano = ?
                    AND d2.nirf = d1.nirf
                )
            {ordemQuery}
        """

        cursor.execute(query, (ano1, ano2))
        
        resultado = [row for row in cursor.fetchall()]
    
    return resultado
    
def abandono(ano):
    with sqlite3.connect("itr.db") as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT DISTINCT atual.nome, atual.cpf
            FROM declaracoes atual
            INNER JOIN declaracoes anterior
                ON anterior.cpf = atual.cpf
                AND anterior.ano = ?
                AND anterior.transmitido = 1
            WHERE atual.ano = ?
              AND atual.transmitido = 0
              AND atual.cpf IS NOT NULL
            ORDER BY atual.nome
        """, (ano - 1, ano))

        return [
            {
                'nome': row[0],
                'cpf': row[1]
            }
            for row in cursor.fetchall()
        ]


    
def estatisticas_todos_anos():
    with sqlite3.connect("itr.db") as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT ano, nirf, nome, cpf, incra, isento, transmitido
            FROM declaracoes
            ORDER BY ano
        """)

        registros = cursor.fetchall()

    estatisticas = {}
    transmitidos_por_ano = {}
    nao_transmitidos_por_ano = {}
    nirfs_transmitidos_por_ano = {}

    for registro in registros:
        ano = registro['ano']

        if ano not in estatisticas:
            estatisticas[ano] = {
                'qtde': 0,
                'com_incra': 0,
                'isento': 0,
                'abandonados': 0
            }

        cpf = registro['cpf']
        nome = registro['nome']

        if registro['transmitido'] == 1:
            estatisticas[ano]['qtde'] += 1

            if registro['incra'] and registro['incra'].strip() != '':
                estatisticas[ano]['com_incra'] += 1

            if registro['isento'] == 1:
                estatisticas[ano]['isento'] += 1

            if ano not in transmitidos_por_ano:
                transmitidos_por_ano[ano] = {}

            nirfs_transmitidos_por_ano.setdefault(ano, set()).add(registro['nirf'])

            if cpf:
                transmitidos_por_ano[ano][cpf] = nome

        else:
            if ano not in nao_transmitidos_por_ano:
                nao_transmitidos_por_ano[ano] = {}

            if cpf:
                nao_transmitidos_por_ano[ano][cpf] = nome

    anos = sorted(estatisticas.keys())

    resultado = []

    for i, ano in enumerate(anos):
        dados = estatisticas[ano]
        qtde = dados['qtde']

        pctg_incra = round(dados['com_incra'] / qtde * 100, 2) if qtde else 0
        pctg_isento = round(dados['isento'] / qtde * 100, 2) if qtde else 0

        abandonados = 0
        novos = 0

        if i > 0:
            ano_anterior = anos[i - 1]

            pessoas_ano_anterior = transmitidos_por_ano.get(
                ano_anterior, {}
            )

            pessoas_ano_atual = nao_transmitidos_por_ano.get(
                ano, {}
            )

            abandonados = sum(
                1
                for cpf in pessoas_ano_atual
                if cpf in pessoas_ano_anterior
            )

            # imóveis (NIRF) transmitidos neste ano que não foram transmitidos no ano anterior
            novos = len(
                nirfs_transmitidos_por_ano.get(ano, set())
                - nirfs_transmitidos_por_ano.get(ano_anterior, set())
            )

        resultado.append({
            'ano': ano,
            'qtde': qtde,
            'pctg_incra': pctg_incra,
            'pctg_isento': pctg_isento,
            'novos': novos,
            'abandonados': abandonados
        })

    return resultado



    

    
# views

if args.comando == 'diff':
    ano1 = args.ano1
    ano2 = args.ano2
    ordem = args.ordem
    saida = args.saida
    itrList = diff(ano1, ano2, ordem, args.base)
    campos = ['nirf', 'nome', 'area']
    
    itrListTxt = [
        {
            'nirf': d[0],
            'nome': d[1],
            'area': d[2]
        }
        for d in itrList
    ]
    
    headers = {
        "nirf": "nirf", 
        "nome": "nome", 
        "area": "area", 
        "isento": "isento", 
        "motivo": "motivo", 
        "impostoDevido": "imposto", 
        "valorImovel": "valor Imovel"
    }
    headersTxt = {
        "nirf": "nirf", 
        "nome": "nome"
    }
    headersStats = {
        "ano": "ano",
        "qtde": "Quantidade",
        "pctg_incra": "% incra",
        "pctg_isento": "% isento"
    }
    tabelaConsole = tabulate(itrList, headers=headers, tablefmt="simple")
    tabelaTxt = tabulate(itrListTxt, headers=headersTxt, tablefmt="simple")
    with open(saida, 'w') as saida:
        saida.write('\n\n')
        saida.write(tabelaTxt)
    print(tabelaConsole)

elif args.comando == 'procura':
    if args.nirf:
        nirf = args.nirf
        anosList = anosNirf(nirf)
        tabela = [valor for valor in anosList]
        print(tabulate(tabela, headers=["Ano", "Qtde"], tablefmt="simple"))
    elif args.cpf:
        cpf = args.cpf
        anosList = anosCpf(cpf)
        tabela = [valor for valor in anosList]
        print(tabulate(tabela, headers=["Ano", "Qtde"], tablefmt="simple"))
       
elif args.comando == 'info-cpf':
    ano = args.ano
    cpf = args.cpf
    itrList = infoCpf(cpf, ano)

    gerais = []
    utilizacoes = []
    impostos = []

    condominos = []

    for i, itr in enumerate(itrList):
        geral = extrair_parte(itr, 'ano', 'logradouro_cont')
        gerais.append(geral)

        for c in itr['condominos']:
            condominos.append([
                f'Dec {i + 1}',
                itr['nirf'],
                c['cpf'],
                c['nome'],
                c['percentual'],
                '<--' if c['cpf'] == cpf.replace(".", "").replace("-", "") else ''
            ])

        if str(itr['isento']) != '1':
            utilizacao = extrair_parte(
                itr,
                'area_preservacao_permanente',
                'area_utilizada_pela_ar'
            )

            imposto = extrair_parte(
                itr,
                'valor_total_imovel',
                'imposto_devido'
            )

            utilizacoes.append(utilizacao)
            impostos.append(imposto)

    if not itrList:
        print('Nenhuma declaração encontrada.')

    tabela_colunas(gerais, 'Geral')

    if condominos:
        print()
        print('Demais condôminos')
        print(tabulate(
            condominos,
            headers=['Declaração', 'NIRF', 'CPF', 'Nome', '%', ''],
            tablefmt='grid'
        ))

    if utilizacoes:
        tabela_colunas(utilizacoes, 'Utilização')

    if impostos:
        tabela_colunas(impostos, 'Imposto')



elif args.comando == 'nome-cpf':
    nome = args.nome
    cpfList = nomeCpf(nome)
    tabela = [valor for valor in cpfList]
    print(tabulate(tabela, headers=["CPF", 'Nome', 'Como'], tablefmt="simple"))
    
elif args.comando == 'estatisticas':
    dados = estatisticas_todos_anos()

    print(tabulate(
        dados,
        headers='keys',
        tablefmt='grid'
    ))
    
elif args.comando == 'abandono':
    ano = int(args.ano)
    dados = abandono(ano)
    
    print('total: ' + str(len(dados)))

    print(tabulate(
        dados,
        headers='keys',
        tablefmt='grid'
    ))
    
elif args.comando == 'atualizar':
    atualizarCache()
    print('Cache atualizado!')
