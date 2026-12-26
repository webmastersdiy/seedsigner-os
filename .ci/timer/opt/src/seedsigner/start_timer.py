# Only in test images, not part of SeedSigner: shows on the home screen how many seconds the start took.
import ctypes, mmap, os, threading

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


def _draw(first: str, second: str = None):
    from seedsigner.gui.components import Fonts, GUIConstants
    from seedsigner.gui.renderer import Renderer
    renderer = Renderer.get_instance()
    name = GUIConstants.get_top_nav_title_font_name()
    with renderer.lock:
        renderer.draw.rectangle((0, 0, 195, 47), fill="black")   # over the title, left of the power button
        renderer.draw.text((8, 2), first, font=Fonts.get_font(name, 20), fill="white")
        if second:
            renderer.draw.text((8, 27), second, font=Fonts.get_font(name, 14), fill="#aaaaaa")
        renderer.show_image()


def on_wait():
    """Called whenever the app waits for a button. The first time, the home screen has just come up."""
    global _shown
    if _shown:
        return
    _shown = True
    home = since_power_on()
    try:
        import emulator_report as report   # only there in the emulator
        report.at_home()
    except ImportError:
        report = None
    _draw(f"start {home:.2f} s")

    def rest():
        # the app keeps loading in the background for a while after the home screen is there
        for t in threading.enumerate():
            if type(t).__name__ == "BackgroundImportThread":
                t.join()
        loaded = since_power_on()
        _draw(f"start {home:.2f} s", f"all loaded {loaded:.2f} s")
        if report:
            report.send(home=home, loaded=loaded)

    threading.Thread(target=rest, daemon=True).start()
