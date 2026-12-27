#!/bin/bash
# Builds gbrun from ../libretro-mgba (or $MGBA), with the defines of that repo's own host tests.
# usage: build.sh [link]   link: only gbrun.c, with the core built before
set -euo pipefail
cd "$(dirname "$0")"
M=$(cd "${MGBA:-../../../../libretro-mgba}" && pwd)
grep -q GXA_GB_INDEX "$M/include/mgba/internal/gba/gxa.h" || {
	echo "$M has no GXA for Game Boy games: set MGBA to a checkout with it (branch gxa-gb)" >&2
	exit 1
}
DEFS=$(sed -n '/^DEFINES=(/,/^)/p' "$M/libretro-build/run_tests.sh" | grep -o '\-D[A-Za-z_0-9=]*' | sort -u | tr '\n' ' ')
FLAGS="-O2 -w -DINLINE=inline -DCOLOR_16_BIT -DRESAMPLE_LIBRARY=2 -DM_PI=3.14159265358979323846 -DMGBA_STANDALONE
-DPATH_MAX=1024 -fwrapv -D__LIBRETRO__ -DMINIMAL_CORE=2 -DM_CORE_GB -DM_CORE_GBA -DENABLE_VFS -DENABLE_VFS_FILE
-DENABLE_DIRECTORIES -DDISABLE_THREADING -DHAVE_STRLCPY -DHAVE_STDINT_H -DHAVE_INTTYPES_H -DHAVE_LOCALTIME_R
-DHAVE_LOCALE -DHAVE_XLOCALE -DHAVE_STRTOF_L $DEFS -I$M/include -I$M/src -I$M -I$M/src/platform/libretro"
L=src/platform/libretro
SRC=$(cd "$M" && ls $L/test/link-libretro-stubs.c src/third-party/inih/ini.c $L/realtime-bgm*.c $L/cheat-split.c \
	$L/link.c $L/aux-core.c $L/rewind.c src/core/*.c src/gba/*.c src/gba/renderers/*.c src/gba/cheats/*.c \
	src/gba/cart/*.c src/gba/sio/*.c src/arm/*.c src/gb/*.c src/gb/mbc/*.c src/gb/sio/*.c src/gb/renderers/*.c \
	src/sm83/*.c src/util/*.c src/util/vfs/vfs-file.c src/util/vfs/vfs-mem.c)
if [ "${1:-}" != link ]; then
rm -rf obj && mkdir obj
export M FLAGS
echo "$SRC" | xargs -P 6 -I{} bash -c 'cc $FLAGS -c "$M/{}" -o "obj/$(echo "{}" | tr / _).o"'
fi
cc $FLAGS -o gbrun gbrun.c obj/*.o
echo "built $PWD/gbrun"
