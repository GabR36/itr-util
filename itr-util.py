from datetime import date, datetime
import argparse
from tabulate import tabulate
from itertools import islice
from itr_core import *
import shutil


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
    inseridas, atualizadas, transmissoes = atualizarCache()
    print(f'Novas: {inseridas}  Modificadas: {atualizadas}  Transmissão alterada: {transmissoes}')
    print('Cache atualizado!')
