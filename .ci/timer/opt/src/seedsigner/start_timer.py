# Only in test images, not part of SeedSigner: shows on the home screen how many seconds the start took.
import ctypes, mmap, os, threading, time

_shown = False


def since_power_on() -> float:
    """The chip's own counter starts when the power comes on, so it also covers the time before Linux runs."""
    fd = os.open("/dev/mem", os.O_RDWR | os.O_SYNC)
    try:
        page = mmap.mmap(fd, 4096, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=0x20003000)
    finally:
        os.close(fd)
    low = ctypes.c_uint32.from_buffer(page, 4)
    return sorted(low.value for _ in range(3))[1] / 1e6


def _random_ready():
    """When the kernel's random number generator was ready, on the kernel's clock. The app waits for it while loading."""
    fd = os.open("/dev/kmsg", os.O_RDONLY | os.O_NONBLOCK)
    try:
        while True:
            try:
                head, _, text = os.read(fd, 8192).decode("ascii", "replace").partition(";")
            except BrokenPipeError:   # older messages are gone, go on with the next
                continue
            if text.startswith("random: crng init done"):
                return int(head.split(",")[2]) / 1e6
    except BlockingIOError:   # no more messages
        return None
    finally:
        os.close(fd)


def _draw(lines):
    from seedsigner.gui.components import Fonts, GUIConstants
    from seedsigner.gui.renderer import Renderer
    renderer = Renderer.get_instance()
    name = GUIConstants.get_top_nav_title_font_name()
    with renderer.lock:
        renderer.draw.rectangle((0, 0, 197, 47), fill="black")   # over the title, left of the power button
        for (y, size), text in zip(((-2, 19), (21, 11), (33, 11)), lines):
            renderer.draw.text((5, y), text, font=Fonts.get_font(name, size), fill="white")
        renderer.show_image()


def on_wait():
    """Called whenever the app waits for a button. The first time, the home screen has just come up."""
    global _shown
    if _shown:
        return
    _shown = True
    try:
        _show()
    except Exception as e:   # whatever goes wrong with the timer must not get in the way of the app
        print("start timer:", repr(e))


def _show():
    home, work = since_power_on(), time.process_time()
    try:
        import emulator_report as report   # only there in the emulator
        report.at_home()
    except ImportError:
        report = None
    before_linux = since_power_on() - time.clock_gettime(time.CLOCK_BOOTTIME)
    with open("/proc/self/stat") as f:
        app = before_linux + int(f.read().rsplit(")", 1)[1].split()[19]) / os.sysconf("SC_CLK_TCK")
    ready = _random_ready()
    ready = "?" if ready is None else f"{before_linux + ready:.2f}"
    lines = [f"start {home:.2f} s", f"linux {before_linux:.2f}  app {app:.2f}  random {ready}", f"work {work:.2f}"]
    _draw(lines)

    def rest():
        # the app keeps loading in the background for a while after the home screen is there
        for t in threading.enumerate():
            if type(t).__name__ == "BackgroundImportThread":
                t.join()
        loaded = since_power_on()
        lines[2] += f"  all loaded {loaded:.2f}"
        _draw(lines)
        if report:
            report.send(home=home, loaded=loaded, lines=lines)

    threading.Thread(target=rest, daemon=True).start()
