#!/usr/bin/env python3
"""Interface gráfica (Qt / PySide6) do itr-util."""
import sys
from datetime import date

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QFormLayout, QLabel, QLineEdit, QSpinBox, QComboBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QFileDialog,
    QScrollArea, QRadioButton, QButtonGroup, QAbstractItemView,
)

import itr_core as core

ANO_ATUAL = date.today().year
ANO_PASSADO = ANO_ATUAL - 1


# ---------- utilitários ----------

def limparCpf(cpf):
    return cpf.strip().replace('.', '').replace('-', '')


def celula(valor):
    item = QTableWidgetItem()
    # números ordenam como números
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        item.setData(Qt.DisplayRole, valor)
        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
    else:
        item.setText('' if valor is None else str(valor))
    return item


def novaTabela():
    t = QTableWidget()
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setAlternatingRowColors(True)
    t.verticalHeader().setVisible(False)
    return t


def preencher(tabela, headers, linhas, ordenavel=True):
    tabela.setSortingEnabled(False)
    tabela.clear()
    tabela.setColumnCount(len(headers))
    tabela.setHorizontalHeaderLabels(headers)
    tabela.setRowCount(len(linhas))
    for i, linha in enumerate(linhas):
        for j, valor in enumerate(linha):
            tabela.setItem(i, j, celula(valor))
    tabela.resizeColumnsToContents()
    tabela.horizontalHeader().setStretchLastSection(True)
    tabela.setSortingEnabled(ordenavel)


def preencherTransposta(tabela, nomeColuna, dicionarios):
    """Campos nas linhas, uma declaração por coluna (como tabela_colunas da CLI)."""
    campos = []
    for d in dicionarios:
        for campo in d:
            if campo not in campos:
                campos.append(campo)
    headers = [nomeColuna] + [f'Dec {i + 1}' for i in range(len(dicionarios))]
    linhas = [[campo] + [d.get(campo, '') for d in dicionarios] for campo in campos]
    preencher(tabela, headers, linhas, ordenavel=False)
    tabela.setSelectionBehavior(QAbstractItemView.SelectItems)
    tabela.horizontalHeader().setStretchLastSection(False)
    ajustarAltura(tabela)


def ajustarAltura(tabela):
    altura = tabela.horizontalHeader().height() + 2 * tabela.frameWidth()
    for i in range(tabela.rowCount()):
        altura += tabela.rowHeight(i)
    if tabela.horizontalScrollBar().isVisible() or tabela.columnCount() > 6:
        altura += tabela.horizontalScrollBar().sizeHint().height()
    tabela.setMinimumHeight(altura)
    tabela.setMaximumHeight(altura)


def linhaBotoes(*widgets):
    h = QHBoxLayout()
    for w in widgets:
        h.addWidget(w)
    h.addStretch()
    return h


# ---------- abas ----------

class AbaDiff(QWidget):
    def __init__(self):
        super().__init__()
        self.ano1 = QSpinBox(minimum=1990, maximum=2100, value=ANO_PASSADO)
        self.ano2 = QSpinBox(minimum=1990, maximum=2100, value=ANO_ATUAL)
        self.ordem = QComboBox()
        self.ordem.addItem('Alfabética', 'alf')
        self.ordem.addItem('Não isentos primeiro', 'isent')
        self.base = QComboBox()
        self.base.addItem('Transmitidos', 'transmitidos')
        self.base.addItem('Todos (inclui não transmitidos)', 'todos')

        form = QFormLayout()
        form.addRow('Ano guia:', self.ano1)
        form.addRow('Ano analisado:', self.ano2)
        form.addRow('Ordem:', self.ordem)
        form.addRow('Base do ano guia:', self.base)

        btn = QPushButton('Comparar')
        btn.clicked.connect(self.executar)
        self.btnSalvar = QPushButton('Salvar relatório…')
        self.btnSalvar.setEnabled(False)
        self.btnSalvar.clicked.connect(self.salvar)
        self.total = QLabel()

        self.tabela = novaTabela()
        self.resultado = []

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel('Quem fez a declaração no ano guia e ainda não fez no ano analisado.'))
        lay.addLayout(form)
        lay.addLayout(linhaBotoes(btn, self.btnSalvar, self.total))
        lay.addWidget(self.tabela)

    def executar(self):
        self.resultado = core.diff(str(self.ano1.value()), str(self.ano2.value()),
                                   self.ordem.currentData(), self.base.currentData())
        preencher(self.tabela,
                  ['NIRF', 'Nome', 'Área', 'Isento', 'Motivo', 'Imposto', 'Valor imóvel'],
                  self.resultado, ordenavel=False)
        self.total.setText(f'Total: {len(self.resultado)}')
        self.btnSalvar.setEnabled(bool(self.resultado))

    def salvar(self):
        caminho, _ = QFileDialog.getSaveFileName(self, 'Salvar relatório', 'saida.txt',
                                                 'Texto (*.txt)')
        if not caminho:
            return
        from tabulate import tabulate
        linhas = [{'nirf': d[0], 'nome': d[1]} for d in self.resultado]
        with open(caminho, 'w') as f:
            f.write('\n\n')
            f.write(tabulate(linhas, headers={'nirf': 'nirf', 'nome': 'nome'}, tablefmt='simple'))


class AbaProcura(QWidget):
    def __init__(self):
        super().__init__()
        self.rbNirf = QRadioButton('NIRF')
        self.rbCpf = QRadioButton('CPF')
        self.rbCpf.setChecked(True)
        grupo = QButtonGroup(self)
        grupo.addButton(self.rbNirf)
        grupo.addButton(self.rbCpf)

        self.campo = QLineEdit()
        self.campo.setPlaceholderText('Digite o NIRF ou CPF')
        self.campo.returnPressed.connect(self.executar)
        btn = QPushButton('Procurar')
        btn.clicked.connect(self.executar)

        self.tabela = novaTabela()

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel('Anos em que existem declarações para o NIRF ou CPF.'))
        h = QHBoxLayout()
        h.addWidget(self.rbCpf)
        h.addWidget(self.rbNirf)
        h.addWidget(self.campo, 1)
        h.addWidget(btn)
        lay.addLayout(h)
        lay.addWidget(self.tabela)

    def executar(self):
        valor = self.campo.text().strip()
        if not valor:
            return
        dados = core.anosNirf(valor) if self.rbNirf.isChecked() else core.anosCpf(valor)
        preencher(self.tabela, ['Ano', 'Qtde'], dados)


class AbaInfoCpf(QWidget):
    def __init__(self):
        super().__init__()
        self.cpf = QLineEdit()
        self.cpf.setPlaceholderText('CPF')
        self.cpf.returnPressed.connect(self.executar)
        self.ano = QSpinBox(minimum=1990, maximum=2100, value=ANO_PASSADO)
        btn = QPushButton('Pesquisar')
        btn.clicked.connect(self.executar)

        self.status = QLabel()
        self.lblGeral = QLabel('<b>Geral</b>')
        self.tGeral = novaTabela()
        self.lblCond = QLabel('<b>Demais condôminos</b>')
        self.tCond = novaTabela()
        self.lblUtil = QLabel('<b>Utilização</b>')
        self.tUtil = novaTabela()
        self.lblImp = QLabel('<b>Imposto</b>')
        self.tImp = novaTabela()

        conteudo = QWidget()
        cl = QVBoxLayout(conteudo)
        for w in (self.status, self.lblGeral, self.tGeral, self.lblCond, self.tCond,
                  self.lblUtil, self.tUtil, self.lblImp, self.tImp):
            cl.addWidget(w)
        cl.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(conteudo)

        lay = QVBoxLayout(self)
        h = QHBoxLayout()
        h.addWidget(QLabel('CPF:'))
        h.addWidget(self.cpf, 1)
        h.addWidget(QLabel('Ano:'))
        h.addWidget(self.ano)
        h.addWidget(btn)
        lay.addLayout(h)
        lay.addWidget(scroll)
        self.mostrarSecoes(False, False, False)

    def mostrarSecoes(self, geral, cond, util):
        for w in (self.lblGeral, self.tGeral):
            w.setVisible(geral)
        for w in (self.lblCond, self.tCond):
            w.setVisible(cond)
        for w in (self.lblUtil, self.tUtil, self.lblImp, self.tImp):
            w.setVisible(util)

    def pesquisar(self, cpf, ano=None):
        self.cpf.setText(cpf)
        if ano is not None:
            self.ano.setValue(int(ano))
        self.executar()

    def executar(self):
        cpf = limparCpf(self.cpf.text())
        if not cpf:
            return
        itrList = core.infoCpf(cpf, str(self.ano.value()))

        gerais, utilizacoes, impostos, condominos = [], [], [], []
        for i, itr in enumerate(itrList):
            gerais.append(core.extrair_parte(itr, 'ano', 'logradouro_cont'))
            for c in itr['condominos']:
                condominos.append([f'Dec {i + 1}', itr['nirf'], c['cpf'], c['nome'],
                                   c['percentual'], '◀' if c['cpf'] == cpf else ''])
            if str(itr['isento']) != '1':
                utilizacoes.append(core.extrair_parte(
                    itr, 'area_preservacao_permanente', 'area_utilizada_pela_ar'))
                impostos.append(core.extrair_parte(itr, 'valor_total_imovel', 'imposto_devido'))

        self.status.setText('Nenhuma declaração encontrada.' if not itrList
                            else f'{len(itrList)} declaração(ões) encontrada(s).')
        if gerais:
            preencherTransposta(self.tGeral, 'Geral', gerais)
        if condominos:
            preencher(self.tCond, ['Declaração', 'NIRF', 'CPF', 'Nome', '%', ''], condominos,
                      ordenavel=False)
            ajustarAltura(self.tCond)
        if utilizacoes:
            preencherTransposta(self.tUtil, 'Utilização', utilizacoes)
            preencherTransposta(self.tImp, 'Imposto', impostos)
        self.mostrarSecoes(bool(gerais), bool(condominos), bool(utilizacoes))


class AbaNomeCpf(QWidget):
    abrirCpf = Signal(str)

    def __init__(self):
        super().__init__()
        self.nome = QLineEdit()
        self.nome.setPlaceholderText('Parte do nome')
        self.nome.returnPressed.connect(self.executar)
        btn = QPushButton('Procurar')
        btn.clicked.connect(self.executar)
        self.total = QLabel()
        self.tabela = novaTabela()
        self.tabela.cellDoubleClicked.connect(
            lambda linha, _: self.abrirCpf.emit(self.tabela.item(linha, 0).text()))

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel('Procura CPF pelo nome. Duplo clique abre as informações do CPF.'))
        h = QHBoxLayout()
        h.addWidget(QLabel('Nome:'))
        h.addWidget(self.nome, 1)
        h.addWidget(btn)
        lay.addLayout(h)
        lay.addWidget(self.total)
        lay.addWidget(self.tabela)

    def executar(self):
        nome = self.nome.text().strip()
        if not nome:
            return
        dados = core.nomeCpf(nome)
        preencher(self.tabela, ['CPF', 'Nome', 'Como'], dados)
        self.total.setText(f'Total: {len(dados)}')


class AbaEstatisticas(QWidget):
    def __init__(self):
        super().__init__()
        btn = QPushButton('Atualizar')
        btn.clicked.connect(self.executar)
        self.tabela = novaTabela()
        lay = QVBoxLayout(self)
        lay.addLayout(linhaBotoes(btn))
        lay.addWidget(self.tabela)

    def executar(self):
        dados = core.estatisticas_todos_anos()
        preencher(self.tabela,
                  ['Ano', 'Quantidade', '% INCRA', '% isento', 'Novos', 'Abandonados'],
                  [[d['ano'], d['qtde'], d['pctg_incra'], d['pctg_isento'], d['novos'],
                    d['abandonados']] for d in dados])


class AbaAbandono(QWidget):
    abrirCpf = Signal(str)

    def __init__(self):
        super().__init__()
        self.ano = QSpinBox(minimum=1990, maximum=2100, value=ANO_ATUAL)
        btn = QPushButton('Pesquisar')
        btn.clicked.connect(self.executar)
        self.total = QLabel()
        self.tabela = novaTabela()
        self.tabela.cellDoubleClicked.connect(
            lambda linha, _: self.abrirCpf.emit(self.tabela.item(linha, 1).text()))

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel('Quem transmitiu aqui no ano anterior, mas neste ano não '
                             'transmitiu (fez em outro lugar).'))
        h = QHBoxLayout()
        h.addWidget(QLabel('Ano:'))
        h.addWidget(self.ano)
        h.addWidget(btn)
        h.addWidget(self.total)
        h.addStretch()
        lay.addLayout(h)
        lay.addWidget(self.tabela)

    def executar(self):
        dados = core.abandono(self.ano.value())
        preencher(self.tabela, ['Nome', 'CPF'], [[d['nome'], d['cpf']] for d in dados])
        self.total.setText(f'Total: {len(dados)}')


# ---------- atualização do cache em segundo plano ----------

class TrabalhoCache(QThread):
    concluido = Signal(object)
    falhou = Signal(str)

    def run(self):
        try:
            self.concluido.emit(core.atualizarCache())
        except Exception as e:
            self.falhou.emit(f'{type(e).__name__}: {e}')


class Janela(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('ITR Util')
        self.resize(1100, 700)

        self.abas = QTabWidget()
        self.diff = AbaDiff()
        self.procura = AbaProcura()
        self.info = AbaInfoCpf()
        self.nome = AbaNomeCpf()
        self.estat = AbaEstatisticas()
        self.aband = AbaAbandono()
        self.abas.addTab(self.diff, 'Faltam declarar')
        self.abas.addTab(self.procura, 'Procurar anos')
        self.abas.addTab(self.info, 'Informações do CPF')
        self.abas.addTab(self.nome, 'Nome → CPF')
        self.abas.addTab(self.estat, 'Estatísticas')
        self.abas.addTab(self.aband, 'Abandono')

        self.nome.abrirCpf.connect(self.abrirInfoCpf)
        self.aband.abrirCpf.connect(self.abrirInfoCpf)

        self.btnCache = QPushButton('Atualizar cache')
        self.btnCache.setToolTip(f'Lê as declarações em {core.itrDir}')
        self.btnCache.clicked.connect(self.atualizarCache)
        barra = self.addToolBar('Ferramentas')
        barra.setMovable(False)
        barra.addWidget(self.btnCache)

        self.setCentralWidget(self.abas)
        self.statusBar().showMessage(f'Banco de dados: {core.DB_PATH}')
        self.estat.executar()

    def abrirInfoCpf(self, cpf):
        self.abas.setCurrentWidget(self.info)
        self.info.pesquisar(cpf)

    def atualizarCache(self):
        self.btnCache.setEnabled(False)
        self.statusBar().showMessage('Atualizando cache…')
        self.trabalho = TrabalhoCache()
        self.trabalho.concluido.connect(self.cacheConcluido)
        self.trabalho.falhou.connect(self.cacheFalhou)
        self.trabalho.finished.connect(lambda: self.btnCache.setEnabled(True))
        self.trabalho.start()

    def cacheConcluido(self, contagens):
        inseridas, atualizadas, transmissoes = contagens
        msg = (f'Cache atualizado! Novas: {inseridas}  Modificadas: {atualizadas}  '
               f'Transmissão alterada: {transmissoes}')
        self.statusBar().showMessage(msg)
        self.estat.executar()

    def cacheFalhou(self, erro):
        self.statusBar().showMessage('Falha ao atualizar o cache.')
        QMessageBox.critical(self, 'Erro ao atualizar cache', erro)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('ITR Util')
    janela = Janela()
    janela.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
