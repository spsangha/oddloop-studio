#!/usr/bin/env bash
# Optional installs; no paid or private inputs. Use absolute paths.
set -euo pipefail
kind=$1
: "${BLENDER_BIN:?Absolute path to Blender 4.2.3}"
: "${KW_SMOKE_CACHE:?Absolute path to runner tool cache}"
source_ref=838988ed13ad46114fec2168d7a94723bdfc4d9a
mkdir -p "$KW_SMOKE_CACHE"

case "$kind" in
  molecularnodes)
    zip="$KW_SMOKE_CACHE/molecularnodes-4.2.12-linux_x64.zip"
    if [[ ! -f "$zip" ]]; then
      curl -fsSL --retry 3 \
        https://github.com/BradyAJohnston/MolecularNodes/releases/download/v4.2.12/molecularnodes-4.2.12-linux_x64.zip \
        -o "$zip.tmp"
      mv "$zip.tmp" "$zip"
    fi
    printf '%s  %s\n' 6316e63d4e872b7f517f55f0676141f19be24c016c0203b1aec01be9a952ba7a "$zip" | sha256sum -c
    "$BLENDER_BIN" -b --command extension install-file -r user_default -e "$zip"
    ;;
  flip-fluids)
    out="$KW_SMOKE_CACHE/flip-$source_ref"
    if [[ ! -f "$out/flip_fluids_addon/__init__.py" ||
          ! -s "$out/flip_fluids_addon/ffengine/lib/libffengine.so" ]]; then
      work=$(mktemp -d)
      trap 'rm -rf "$work"' EXIT
      if [[ -n "${KW_FLIP_TARBALL:-}" ]]; then
        cp "$KW_FLIP_TARBALL" "$work/source.tar.gz"
      else
        curl -fsSL --retry 3 "https://codeload.github.com/rlguy/Blender-FLIP-Fluids/tar.gz/$source_ref" \
          -o "$work/source.tar.gz"
      fi
      mkdir "$work/src"
      tar -xzf "$work/source.tar.gz" -C "$work/src" --strip-components=1
      cmake -S "$work/src" -B "$work/build" -DWITH_ALEMBIC=OFF -DWITH_MIXBOX=OFF \
        -DDISTRIBUTE_SOURCE=OFF -DDISTRIBUTE_MEDIA=OFF
      cmake --build "$work/build" --parallel 2
      addon="$work/build/bl_flip_fluids/flip_fluids_addon"
      test -f "$addon/__init__.py"
      test -s "$addon/ffengine/lib/libffengine.so"
      mkdir -p "$out"
      cp -a "$addon" "$out/"
    fi
    ;;
  *)
    printf 'Unknown optional tool: %s\n' "$kind" >&2
    exit 2
    ;;
esac
