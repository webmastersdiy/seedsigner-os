# waits, then takes a screenshot and a memory dump through the emulator's monitor and stops it
import socket, sys, time
sock, secs, ppm, mem, size = sys.argv[1:6]
s = socket.socket(socket.AF_UNIX)
for _ in range(100):
    try:
        s.connect(sock); break
    except OSError:
        time.sleep(0.2)
def answer(t=90):
    s.settimeout(t); b = b""
    while not b.rstrip().endswith(b"(qemu)"):
        d = s.recv(65536)
        if not d: break
        b += d
    return b.decode(errors="replace")
answer(20); time.sleep(float(secs))
for c in ("info status", "info registers", "screendump " + ppm, f"pmemsave 0 {size} {mem}"):
    s.sendall(c.encode() + b"\n"); a = answer(); print(c, "=>", a[-1500:] if c.startswith("info") else "done")
s.sendall(b"quit\n")
