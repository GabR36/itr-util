![itr-util-logo](/packaging/itr-util.svg)

# ITR Util

# Aviso

Este programa nao possui garantia nenhuma, use por sua conta e risco.

# Descrição

Programa/Script Python que busca nos dados de declarações de Imposto
Territorial Rural (ITR), nos dados do programa desktop do governo,
feitas no seu computador e gera relatórios úteis, como relação de quem
falta fazer a declaração com base em quem fez em algum outro ano;
procura de declarações feitas com base no nirf ou cpf, quantidade de
declarações feitas, porcentagem de isentos, etc.

Testado no Fedora e Windows 7.

# Funcionalidades
```
> python3 ./itr-util.py --help
usage: itr-util.py [-h]
                   {diff,procura,info-cpf,nome-cpf,estatisticas,abandono,atualizar} ...

Ferramenta para análise de ITR.

positional arguments:
  {diff,procura,info-cpf,nome-cpf,estatisticas,abandono,atualizar}
    diff                Mostra quem falta fazer a declaração do ITR.
    procura             Mostra anos do ITR em que se tem informações
    info-cpf            Mostra as informações relevantes de todos os ITRs de
                        um ano a partir de CPF
    nome-cpf            Procura CPF na base de dados por meio do nome
    estatisticas        Mostra estatisticas do ITR
    abandono            Mostra quem fez no ano anterior mas fez em outro lugar
                        no ano informado
    atualizar           Atualiza o cache
```

# Dependências
- Python 3.8.6+
- Tabulate (Python package)
- PyQt 6

# Instalação

Pacotes para o Fedora e Debian na página de releases do Github. Mas
pode baixar o código e usar no windows também.

