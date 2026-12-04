Name:           itr-util
Version:        0.4.0
Release:        1%{?dist}
Summary:        Ferramenta para análise de declarações do ITR
License:        GPL-3.0-or-later
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  desktop-file-utils
Requires:       python3
Requires:       python3-pyside6
Requires:       python3-tabulate
Requires:       hicolor-icon-theme

%description
Lê as declarações do ITR geradas pelo programa da Receita Federal
(~/ProgramasRFB) e permite consultar quem falta declarar, procurar
declarações por CPF, NIRF ou nome, e ver estatísticas por ano.
Inclui interface gráfica (itr-util-gui) e linha de comando (itr-util).

%prep
%autosetup

%build
# nada a compilar

%install
install -Dm0644 itr_core.py         %{buildroot}%{_datadir}/%{name}/itr_core.py
install -Dm0644 itr-gui.py          %{buildroot}%{_datadir}/%{name}/itr-gui.py
install -Dm0644 itr-util-linux.py   %{buildroot}%{_datadir}/%{name}/itr-util-linux.py

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/itr-util-gui <<'EOF'
#!/bin/sh
exec /usr/bin/python3 %{_datadir}/%{name}/itr-gui.py "$@"
EOF
cat > %{buildroot}%{_bindir}/itr-util <<'EOF'
#!/bin/sh
exec /usr/bin/python3 %{_datadir}/%{name}/itr-util-linux.py "$@"
EOF
chmod 0755 %{buildroot}%{_bindir}/itr-util-gui %{buildroot}%{_bindir}/itr-util

install -Dm0644 packaging/itr-util.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/itr-util.svg
desktop-file-install --dir=%{buildroot}%{_datadir}/applications \
    packaging/itr-util.desktop

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/itr-util.desktop

%files
%license LICENSE
%{_bindir}/itr-util
%{_bindir}/itr-util-gui
%{_datadir}/%{name}/
%{_datadir}/applications/itr-util.desktop
%{_datadir}/icons/hicolor/scalable/apps/itr-util.svg

%changelog
* Fri Dec 04 2026 Gabriel Chuede - 0.4.0-1
- Primeira versão empacotada, com interface gráfica Qt
