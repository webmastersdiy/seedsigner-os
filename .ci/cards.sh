#!/bin/bash
# usage: cards.sh - adds the start timer to the published and the new Pi Zero image, for a test on a real one.
# Nothing in the images is replaced: one file is added, and one line in config.txt has the Pi's own loader hand it to Linux.
set -euo pipefail
export MTOOLS_SKIP_CHECK=1
mkdir -p work cards
curl -fsSL -o cards/published-with-timer.img https://github.com/SeedSigner/seedsigner/releases/download/0.8.8/seedsigner_os.0.8.8.pi0.img
echo "f5fb575c991fa5a2540615fb732846369e46171ff33dcb439d0ef00a47f8baea  cards/published-with-timer.img" | sha256sum -c -
gh run download "$(cat .ci/build-run)" -R "$GITHUB_REPOSITORY" -n after-pi0 -D work/after
mv work/after/*.img cards/without-tv-drivers-with-timer.img
python3 .ci/mkcpio.py work/timer.cpio .ci/timer
for i in cards/*.img; do
  at="$i@@$(( $(partx -go START --nr 1 "$i") * 512 ))"
  mcopy -i "$at" ::config.txt work/config.txt -n -o
  printf '\n\n# Test only: the start timer\ninitramfs timer.cpio 0x08000000\n' >> work/config.txt
  mcopy -o -i "$at" work/config.txt ::config.txt
  mcopy -i "$at" work/timer.cpio ::timer.cpio
  mdir -i "$at" ::; mtype -i "$at" ::config.txt | tail -5
done
( cd cards && sha256sum *.img | tee SHA256SUMS )
