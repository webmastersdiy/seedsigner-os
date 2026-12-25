# finds the kernel's message buffer and the text console in a memory dump and prints both
import re, sys
m = open(sys.argv[1], "rb").read()
print("== kernel messages")
# anchor on a line whose text only exists once the kernel has really started ("CPU: %s [%08x]" in the template)
hits = [x.start() for x in re.finditer(rb"CPU: ARMv[^\x00%]{0,60}\] revision \d+ \(ARMv", m)]
if not hits: print("(none found: the kernel did not start)")
else:
    p = max(0, hits[0] - 700); w = m[p:p + 131072]; i = max(w.find(b"Booting Linux on physical CPU"), 0)
    for t in re.findall(rb"[\x20-\x7e\t]{4,}", w[i:]): print(t.decode())
print("== text console")
seen = set()
for x in re.finditer(rb"(?:[\x20-\x7e][\x07\x0f\x02]){300,}", m):
    t = x.group(0)[::2].decode(); k = t.strip()
    if k and k not in seen:
        seen.add(k); print("--"); print("\n".join(l.rstrip() for l in (t[i:i + 80] for i in range(0, len(t), 80)) if l.strip()))
