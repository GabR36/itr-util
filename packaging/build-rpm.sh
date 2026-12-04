#!/bin/sh
# Gera o pacote RPM em build/RPMS/noarch/.
# Requer: sudo dnf install rpm-build desktop-file-utils
set -e
cd "$(dirname "$0")/.."

NOME=itr-util
VERSAO=$(sed -n 's/^Version:[[:space:]]*//p' packaging/$NOME.spec)
TOP="$PWD/build"
rm -rf "$TOP"
mkdir -p "$TOP/SOURCES" "$TOP/tmp/$NOME-$VERSAO/packaging"

cp itr_core.py itr-gui.py itr-util-linux.py LICENSE "$TOP/tmp/$NOME-$VERSAO/"
cp packaging/$NOME.desktop packaging/$NOME.svg "$TOP/tmp/$NOME-$VERSAO/packaging/"
tar -czf "$TOP/SOURCES/$NOME-$VERSAO.tar.gz" -C "$TOP/tmp" "$NOME-$VERSAO"

rpmbuild --define "_topdir $TOP" -bb packaging/$NOME.spec

echo
echo "Pacote gerado:"
ls "$TOP"/RPMS/noarch/*.rpm
echo "Instale com: sudo dnf install $(ls "$TOP"/RPMS/noarch/*.rpm)"
