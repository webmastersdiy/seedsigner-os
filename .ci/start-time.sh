#!/bin/bash
# usage: start-time.sh VARIANT - starts a Pi Zero image three times in the emulator and saves what the start timer reports.
# The emulator's clock counts instructions (2 ns each), so the result does not depend on how busy this machine is.
set -euo pipefail
export MTOOLS_SKIP_CHECK=1
variant=$1; run=$(cat .ci/build-run); extra=""; parts=(.ci/emulator)
mkdir -p work out
case "$variant" in
  published*)
    curl -fsSL -o work/pi0.img https://github.com/SeedSigner/seedsigner/releases/download/0.8.8/seedsigner_os.0.8.8.pi0.img
    echo "f5fb575c991fa5a2540615fb732846369e46171ff33dcb439d0ef00a47f8baea  work/pi0.img" | sha256sum -c - ;;
  *)
    gh run download "$run" -R "$GITHUB_REPOSITORY" -n after-pi0 -D work/after && mv work/after/*.img work/pi0.img ;;
esac
case "$variant" in *imports*) parts+=(.ci/imports);; esac
case "$variant" in *nonumpy*) parts+=(.ci/nonumpy);; esac
case "$variant" in *steps*) extra="initcall_debug initramfs_async=0 log_buf_len=4M";; esac
off=$(( $(partx -go START --nr 1 work/pi0.img) * 512 ))
mcopy -n -i "work/pi0.img@@$off" ::zImage ::bcm2708-rpi-zero.dtb work/
python3 .ci/mkcpio.py work/timer.cpio .ci/timer   # exactly what the test cards get
if [[ $variant == *brokentimer* ]]; then   # the app has to come up as usual even if the timer cannot read the counter
  cp -r .ci/timer work/broken && sed -i 's/^    fd = os.open("\/dev\/mem".*/    raise OSError("made to fail")/' work/broken/opt/src/seedsigner/start_timer.py
  grep -c 'made to fail' work/broken/opt/src/seedsigner/start_timer.py && python3 .ci/mkcpio.py work/timer.cpio work/broken
fi
python3 .ci/mkcpio.py work/emulator.cpio "${parts[@]}"
cat work/timer.cpio work/emulator.cpio > work/overlay.cpio
start() {
  local out="out/$variant-$1.txt" q n
  # default_quality: an emulator has too little randomness of its own, and the app would wait for it for a long time
  # left out for every variant: the power controller and the link to the graphics chip, which the emulator doesn't have
  timeout -k 5 560 qemu-system-arm -M raspi0 -kernel work/zImage -dtb work/bcm2708-rpi-zero.dtb -initrd work/overlay.cpio \
    -append "spidev.bufsiz=131072 initcall_blacklist=bcm2835_power_driver_init,vchiq_driver_init rng_core.default_quality=1000 $extra" \
    -icount shift=1,align=off,sleep=off -seed "$1" -display none -monitor none -serial "file:$out" -no-reboot > "$out.qemu" 2>&1 &
  q=$!
  for n in $(seq 1 275); do
    grep -aq '^TIMER-END' "$out" 2>/dev/null && break
    kill -0 $q 2>/dev/null || break
    sleep 2
  done
  kill $q 2>/dev/null || true; wait $q 2>/dev/null || true
  echo "$variant $1: $(grep -ac '^TIMER {' "$out" || true) report(s) after about $((n * 2)) s, $(stat -c %s "$out") bytes"; cat "$out.qemu"
}
for seed in 1 2 3; do start $seed & done; wait
