# usage: mkcpio.py OUT.cpio DIR... - packs the files under each DIR for the kernel to unpack over the system.
# Python files get their compiled version beside them, as in the images, so that nothing is compiled during the start.
import os, py_compile, sys, tempfile


def entry(name, mode, data=b"", number=[0]):
    number[0] += 1
    path = name.encode() + b"\0"
    fields = (number[0], mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(path), 0)
    out = b"070701" + b"".join(b"%08X" % f for f in fields) + path
    out += b"\0" * (-len(out) % 4) + data
    return out + b"\0" * (-len(out) % 4)


files = {}
for top in sys.argv[2:]:
    for folder, _, names in os.walk(top):
        for n in names:
            if n.endswith(".pyc"):
                continue
            p = os.path.join(folder, n)
            rel = os.path.relpath(p, top)
            files[rel] = (0o100755 if os.access(p, os.X_OK) else 0o100644, open(p, "rb").read())
            if n.endswith(".py"):
                with tempfile.TemporaryDirectory() as t:
                    c = py_compile.compile(p, os.path.join(t, "c"), dfile="/" + rel, doraise=True,
                                           invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
                    d, b = os.path.split(rel)
                    files[f"{d}/__pycache__/{b[:-3]}.cpython-312.pyc"] = (0o100644, open(c, "rb").read())
folders = sorted({"/".join(f.split("/")[:i]) for f in files for i in range(1, f.count("/") + 1)})
with open(sys.argv[1], "wb") as out:
    for d in folders:
        out.write(entry(d, 0o040755))
    for f in sorted(files):
        out.write(entry(f, *files[f]))
    out.write(entry("TRAILER!!!", 0))
assert sys.version_info[:2] == (3, 12), "the images use Python 3.12"
