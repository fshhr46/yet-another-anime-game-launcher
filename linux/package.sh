#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p out
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Keep the temporary root private and set normal permissions inside the packages.
umask 022
app="$tmp/YAAGL.AppDir"
mkdir -p "$app/usr/"{bin,lib/yaagl,share/{applications,pixmaps}}
cp launch.sh yaagl.py desktop.py game.py releases.py session.py runtime.py install-ge.sh ../LICENSE "$app/usr/lib/yaagl/"
cp yaagl.desktop "$app/usr/share/applications/"
cp ../src/icons/appIcon.png "$app/usr/share/pixmaps/yaagl.png"
cat > "$app/usr/bin/yaagl" <<'EOF'
#!/bin/sh
exec "$(dirname "$(readlink -f "$0")")/../lib/yaagl/launch.sh" "$@"
EOF
chmod 755 "$app/usr/bin/yaagl"
mkdir "$app/DEBIAN"
cat > "$app/DEBIAN/control" <<'EOF'
Package: yaagl-linux
Version: 0.1.0
Architecture: amd64
Maintainer: YAAGL Linux contributors <fshhr46@users.noreply.github.com>
Depends: python3 (>= 3.10), python3-tk, curl, ca-certificates, xz-utils, xdg-utils
Recommends: wmctrl, vulkan-tools, wine, winetricks, fonts-wqy-zenhei
Description: Linux desktop launcher for Genshin Impact Global via Wine
EOF
dpkg-deb --root-owner-group --build "$app" out/yaagl-linux_0.1.0_amd64.deb
mv "$app/DEBIAN" "$tmp/"
cp yaagl.desktop "$app/"
cp ../src/icons/appIcon.png "$app/yaagl.png"
cat > "$app/AppRun" <<'EOF'
#!/bin/sh
exec "$(dirname "$0")/usr/bin/yaagl" "$@"
EOF
chmod 755 "$app/AppRun"
tool=${APPIMAGETOOL:-$tmp/appimagetool}
runtime=${APPIMAGE_RUNTIME:-$tmp/runtime}
if [ ! -f "$tool" ]; then
    curl -fLsS https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage -o "$tool"
    echo "e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03  $tool" | sha256sum -c -
    chmod +x "$tool"
fi
if [ ! -f "$runtime" ]; then
    curl -fLsS https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 -o "$runtime"
    echo "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46  $runtime" | sha256sum -c -
fi
ARCH=x86_64 "$tool" --appimage-extract-and-run --runtime-file "$runtime" \
    --mksquashfs-opt -processors --mksquashfs-opt 2 "$app" out/YAAGL-x86_64.AppImage
