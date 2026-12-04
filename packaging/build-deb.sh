#!/bin/sh
# Gera o pacote .deb em build/deb/.
# Requer dpkg-deb (no Fedora: sudo dnf install dpkg; no Debian/Ubuntu já vem instalado).
set -e
cd "$(dirname "$0")/.."

NOME=itr-util
VERSAO=$(sed -n 's/^Version:[[:space:]]*//p' packaging/$NOME.spec)
REVISAO=1
MANTENEDOR="$(git config user.name 2>/dev/null || echo "$NOME") <$(git config user.email 2>/dev/null || echo "root@localhost")>"

SAIDA="$PWD/build/deb"
RAIZ="$SAIDA/raiz"
rm -rf "$SAIDA"
mkdir -p "$RAIZ/DEBIAN" "$RAIZ/usr/bin" "$RAIZ/usr/share/$NOME" \
         "$RAIZ/usr/share/applications" "$RAIZ/usr/share/icons/hicolor/scalable/apps" \
         "$RAIZ/usr/share/doc/$NOME"

install -m0644 itr_core.py itr-gui.py itr-util-linux.py "$RAIZ/usr/share/$NOME/"
install -m0644 packaging/$NOME.desktop "$RAIZ/usr/share/applications/"
install -m0644 packaging/$NOME.svg "$RAIZ/usr/share/icons/hicolor/scalable/apps/"

cat > "$RAIZ/usr/bin/itr-util-gui" <<EOF
#!/bin/sh
exec /usr/bin/python3 /usr/share/$NOME/itr-gui.py "\$@"
EOF
cat > "$RAIZ/usr/bin/itr-util" <<EOF
#!/bin/sh
exec /usr/bin/python3 /usr/share/$NOME/itr-util-linux.py "\$@"
EOF
chmod 0755 "$RAIZ/usr/bin/itr-util-gui" "$RAIZ/usr/bin/itr-util"

# No Debian a licença vai em /usr/share/doc/<pacote>/copyright
cat > "$RAIZ/usr/share/doc/$NOME/copyright" <<EOF
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: $NOME

Files: *
Copyright: $(date +%Y) $(git config user.name 2>/dev/null || echo "$NOME")
License: GPL-3.0+
 Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo
 sob os termos da GNU General Public License, versão 3 ou posterior.
 .
 Em sistemas Debian, o texto completo está em /usr/share/common-licenses/GPL-3.
EOF

TAMANHO=$(du -sk "$RAIZ/usr" | cut -f1)
cat > "$RAIZ/DEBIAN/control" <<EOF
Package: $NOME
Version: $VERSAO-$REVISAO
Section: utils
Priority: optional
Architecture: all
Maintainer: $MANTENEDOR
Installed-Size: $TAMANHO
Depends: python3, python3-tabulate, python3-pyside6.qtcore, python3-pyside6.qtgui, python3-pyside6.qtwidgets
Description: Ferramenta para análise de declarações do ITR
 Lê as declarações do ITR geradas pelo programa da Receita Federal
 (~/ProgramasRFB) e permite consultar quem falta declarar, procurar
 declarações por CPF, NIRF ou nome, e ver estatísticas por ano.
 Inclui interface gráfica (itr-util-gui) e linha de comando (itr-util).
EOF

ARQUIVO="$SAIDA/${NOME}_${VERSAO}-${REVISAO}_all.deb"
dpkg-deb --root-owner-group --build "$RAIZ" "$ARQUIVO"
rm -rf "$RAIZ"

echo
echo "Pacote gerado: $ARQUIVO"
echo "Instale (no Debian/Ubuntu) com: sudo apt install ./$(basename "$ARQUIVO")"
