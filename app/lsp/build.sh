#!/bin/bash
# Builds app/sound/VellotoneLSP.dll from the source code of LSP Plugins. Debian/Ubuntu; downloads about 200 MB from github.com/lsp-plugins.
#
#   sudo apt install git make php-cli g++ g++-mingw-w64-x86-64-posix mingw-w64-tools libsndfile1-dev libcairo2-dev libx11-dev libxrandr-dev libfreetype-dev
#   app/lsp/build.sh [work folder]
set -euo pipefail
VERSION=1.2.38 COMMIT=173e55d6f417a004d5bf851e8477b606ce463522
here=$(cd "$(dirname "$0")" && pwd); out=$here/../sound/VellotoneLSP.dll
work=${1:-$(mktemp -d)}; mkdir -p "$work/tools"; cd "$work"; work=$PWD

[ -d src ] || git clone -q --depth 1 --branch $VERSION https://github.com/lsp-plugins/lsp-plugins.git src
cd src
[ "$(git rev-parse HEAD)" = $COMMIT ] || { echo "this is not LSP Plugins $VERSION"; exit 1; }
# only the plug-ins Vellotone uses; nothing else in the source is changed
cat > plugins.mk <<'M'
PLUGIN_PACKAGE_NAME = lsp-plugins
PLUGIN_SHARED = LSP_PLUGINS_SHARED
PLUGIN_DEPENDENCIES = LSP_PLUGINS_COMPRESSOR LSP_PLUGINS_LIMITER LSP_PLUGINS_MB_COMPRESSOR
M
# LSP's build passes Windows options to the tools it runs on this machine too: these two leave them out
cat > "$work/tools/hostcxx" <<'W'
#!/bin/bash
a=(); for x in "$@"; do case "$x" in -lmpr|-lmsacm32|-lole32|-lshlwapi|-lwindowscodecs|-lwinmm|-lgdi32|-luuid|-lopengl32|-ld2d1|-ldwrite) ;; *) a+=("$x");; esac; done
exec g++ "${a[@]}" -DUSE_LIBSNDFILE -Wl,--no-as-needed -lsndfile -ldl -lrt -lpthread
W
cat > "$work/tools/hostld" <<'W'
#!/bin/bash
a=(); skip=; for x in "$@"; do if [ -n "$skip" ]; then skip=; continue; fi; case "$x" in -m|-T) skip=1;; *) a+=("$x");; esac; done
exec ld -m elf_x86_64 "${a[@]}"
W
chmod +x "$work"/tools/*
X=x86_64-w64-mingw32
make config PLATFORM=Windows ARCHITECTURE=x86_64 PROCESSOR_ARCHITECTURE=x86_64 FEATURES='vst2 crosscompile' CC=$X-gcc CXX=$X-g++ AS=$X-as AR=$X-ar LD=$X-ld \
  HOST_CC=gcc HOST_CXX="$work/tools/hostcxx" HOST_LD="$work/tools/hostld" HOST_AR=ar HOST_AS=as PREFIX="$work/out"
make fetch
make -j"$(nproc)"

# the sound part of LSP, without its windows and its VST 2 file, plus our front (vst2.cpp)
t=.build/target
$X-g++ -std=c++11 -O2 -Wall -fno-exceptions -fno-rtti -fvisibility=hidden -fdata-sections -ffunction-sections -march=x86-64 -DWINVER=0x600 -D_WIN32_WINNT=0x600 \
  -DLSP_{COMMON_LIB,DSP_LIB,DSP_UNITS,LLTL_LIB,PLUGIN_FW,PLUGINS_SHARED,RUNTIME_LIB,AUDIO_IFACE}_BUILTIN \
  -Imodules/lsp-{common-lib,dsp-lib,dsp-units,lltl-lib,plugin-fw,plugins-shared,runtime-lib,audio-iface}/include -idirafter modules/lsp-3rd-party/include \
  -c "$here/vst2.cpp" -o "$work/vst2.o"
$X-g++ -shared -static -s -Wl,--gc-sections -Wl,--no-insert-timestamp -o "$out" "$work/vst2.o" $t/lsp-common-lib/*.o $t/lsp-dsp-lib/lsp-dsp-lib.o $t/lsp-dsp-units/lsp-dsp-units.o \
  $t/lsp-lltl-lib/lsp-lltl-lib.o $t/lsp-runtime-lib/lsp-runtime-lib.o $t/lsp-plugins-shared/lsp-plugins-shared.o $t/lsp-plugin-fw/lsp-plugin-fw-{core,meta,dsp}.o \
  $t/lsp-plugins-{compressor,limiter,mb-compressor}/lsp-plugins-*-{meta,dsp}.o -lshlwapi -lwinmm -lmsacm32 -lmpr -lole32 -lwindowscodecs -luuid
sha256sum "$out"
