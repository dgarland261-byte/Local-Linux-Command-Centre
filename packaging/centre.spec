Name: command-centre
Version: 3.0.0
Release: 1
Summary: Local Command Centre desktop dashboard and Bash runner
License: GPL-3.0-only
BuildArch: noarch
Source0: centre.py
Source1: LICENSE
Source2: README.md
Source3: command-centre.desktop
Source4: install.sh
Requires: python3 >= 3.10, python3-tkinter, bash, procps-ng, coreutils

%description
Local Command Centre desktop dashboard and Bash runner.

%install
bash %{SOURCE4} %{buildroot} %{_sourcedir}

%files
/usr/bin/command-centre
/usr/share/applications/command-centre.desktop
/usr/share/doc/command-centre
