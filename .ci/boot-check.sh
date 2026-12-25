#!/bin/bash
# usage: boot-check.sh BOARD - boots the published 0.8.8 image and, if there, the new one, side by side
set -euo pipefail
export MTOOLS_SKIP_CHECK=1
board=$1; secs=$(cat .ci/seconds); run=$(cat .ci/build-run)
case "$board" in
  # the emulated Pi Zero has no power controller bridge and that driver crashes on it, so it is skipped for both images
  pi0) machine=raspi0;  dtb=bcm2708-rpi-zero.dtb; mem=0x1c000000; extra=initcall_blacklist=bcm2835_power_driver_init; sha=f5fb575c991fa5a2540615fb732846369e46171ff33dcb439d0ef00a47f8baea ;;
  pi2) machine=raspi2b; dtb=bcm2709-rpi-2-b.dtb;  mem=0x3c000000; sha=8fc49e1b2b5bf24673db58edc6fd510029747694d95038a78daddff13c520fe5 ;;
esac
mkdir -p out work
curl -fsSL -o work/before.img "https://github.com/SeedSigner/seedsigner/releases/download/0.8.8/seedsigner_os.0.8.8.$board.img"
echo "$sha  work/before.img" | sha256sum -c -
if gh run download "$run" -R "$GITHUB_REPOSITORY" -n "after-$board" -D work/after 2>/dev/null; then mv work/after/*.img work/after.img; else echo "the new $board image is not there yet"; fi
boot() {
  local n=$1 d=work/$1.d off; mkdir -p "$d"
  off=$(( $(partx -go START --nr 1 "work/$n.img") * 512 ))
  mcopy -n -i "work/$n.img@@$off" ::zImage "::$dtb" "$d/"
  qemu-system-arm -M $machine -kernel "$d/zImage" -dtb "$d/$dtb" \
    -append "spidev.bufsiz=131072 dwc_otg.fiq_fsm_enable=0 dwc_otg.lpm_enable=0 ${extra:-}" \
    -display none -serial "file:out/$n.serial.txt" -no-reboot \
    -monitor "unix:$d/mon.sock,server,nowait" > "out/$n.qemu.txt" 2>&1 &
  local q=$!
  python3 .ci/dump.py "$d/mon.sock" "$secs" "$PWD/out/$n.ppm" "$PWD/$d/mem.bin" $mem > "out/$n.monitor.txt" 2>&1 || true
  wait $q || true
  python3 .ci/bootlog.py "$d/mem.bin" > "out/$n.log.txt" 2>&1 || true
}
for n in before after; do [ -f work/$n.img ] && boot $n & done; wait
for n in before after; do [ -f out/$n.log.txt ] && { echo "################ $n"; cat out/$n.qemu.txt; cat out/$n.log.txt; }; done
ls -l out
