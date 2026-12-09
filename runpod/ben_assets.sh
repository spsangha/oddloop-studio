#!/bin/bash
# CC0 Poly Haven maps + HDRIs for the Ben finish (v2).  bash ben_assets.sh <tex dir> <tex res 1k|2k|4k> <hdri res 1k|2k|4k>
D=$1; R=${2:-2k}; H=${3:-4k}; mkdir -p $D; P=https://dl.polyhaven.org/file/ph-assets
for a in cotton_jersey:nor_gl,rough,disp denim_fabric_04:nor_gl,rough,diff brown_leather:nor_gl,rough large_grey_tiles:diff,nor_gl,rough wood_floor:diff,nor_gl,rough; do
  n=${a%%:*}; m=${a#*:}
  for k in ${m//,/ }; do f=${n}_${k}_$R.jpg; [ -s $D/$f ] || curl -fsSL --retry 3 -o $D/$f $P/Textures/jpg/$R/$n/$f; done
done
for h in canary_wharf cayley_interior; do f=${h}_$H.hdr; [ -s $D/$f ] || curl -fsSL --retry 3 -o $D/$f $P/HDRIs/hdr/$H/$f; done
ls $D | wc -l
