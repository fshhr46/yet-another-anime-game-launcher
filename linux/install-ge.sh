#!/bin/sh
set -eu
root="${YAAGL_PROFILE:-${XDG_DATA_HOME:-$HOME/.local/share}/yaagl}/runners"
mkdir -p "$root"
dir=$(mktemp -d "$root/.download.XXXXXX")
trap 'rm -rf "$dir"' EXIT
cd "$dir"
name=lutris-GE-Proton8-26-x86_64
file=wine-$name.tar.xz
curl -fL --retry 2 "https://github.com/GloriousEggroll/wine-ge-custom/releases/download/GE-Proton8-26/$file" -o "$file"
echo "3abd578ed45a16096843936e0258799450e6a5751bc67afaf8c58cd245c40e62794a89af25ae482d74d5ca2b7527d17ff77232781c6d9cf97bc02976c2f960bd  $file" | sha512sum -c -
tar -xf "$file"
"$name/bin/wine64" --version
mv -T "$name" "$root/$name"
