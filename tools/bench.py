#!/usr/bin/env python3
"""A/B benchmark for the menu-latency bug.

Launches the game via tools/brun.sh, then:
  * on each of the 5 boot "press any key" screens, presses space and measures
    the time until the screen visibly changes;
  * navigates Main menu -> Options -> Control options -> Customize Keys and
    measures the time from pressing Return until the key list (with its green
    "Restore defaults" highlight) is drawn;
  * presses Escape and measures the time until the list disappears again.

usage: tools/bench.py [label]      (prints one result line per measurement)
Assumes DISPLAY=:0, a 1280x800 desktop and Wine's X11 "Managed"=N setting.
"""
import hashlib, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = dict(os.environ, DISPLAY=os.environ.get("DISPLAY", ":0"))
LABEL = sys.argv[1] if len(sys.argv) > 1 else "run"
CROP = "1280x640+0+140"  # skip MangoHud overlay in the top-left
GREEN_CROP = "400x80+440+60"  # first row of the key editor list


def grab(fmt="gray", crop=CROP):
    return subprocess.run(["import", "-window", "root", "-crop", crop, "-depth", "8", f"{fmt}:-"],
                          env=ENV, capture_output=True, check=True).stdout


def digest():
    return hashlib.sha1(grab()).hexdigest()


def green_pixels():
    """Count saturated-green pixels (the highlighted menu row of the key editor)."""
    raw = grab("rgb", GREEN_CROP)
    n = 0
    for i in range(0, len(raw) - 2, 3 * 3):  # subsample
        r, g, b = raw[i], raw[i + 1], raw[i + 2]
        if g > 90 and r < 40 and b < 40:
            n += 1
    return n


def key(k):
    subprocess.run(["xdotool", "key", k], env=ENV, check=True)


def wait(pred, timeout):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if pred():
            return time.monotonic() - t0
    return None


def report(name, dt):
    print(f"{LABEL}\t{name}\t{'TIMEOUT' if dt is None else f'{dt:.2f}'}", flush=True)


def main():
    subprocess.run(["pkill", "-x", "nocturne.exe"])
    time.sleep(2)
    log = open(os.environ.get("BENCH_LOG", os.devnull), "w")
    proc = subprocess.Popen([os.path.join(ROOT, "tools/brun.sh")], env=ENV, stdout=log, stderr=log,
                            start_new_session=True)
    try:
        # Wait for the RAM warning screen (first non-black frame).
        if wait(lambda: len(set(grab()[::997])) > 2, 120) is None:
            report("startup", None)
            return 1
        time.sleep(2)
        for i in range(5):
            before = digest()
            t0 = time.monotonic()
            key("space")
            dt = wait(lambda: digest() != before, 60)
            report(f"boot_screen_{i + 1}", dt if dt is None else time.monotonic() - t0)
            time.sleep(1.5)
        time.sleep(4)  # main menu fade-in
        for k, pause in (("Down", 0.6), ("Return", 1.5), ("Down", 0.4), ("Down", 0.4), ("Return", 1.5), ("Down", 0.6)):
            key(k)
            time.sleep(pause)
        t0 = time.monotonic()
        key("Return")
        dt = wait(lambda: green_pixels() > 50, 90)
        report("customize_keys_open", dt)
        if dt is None and os.environ.get("BENCH_SHOT"):
            subprocess.run(["import", "-window", "root", os.environ["BENCH_SHOT"]], env=ENV)
        time.sleep(1.5)
        key("Escape")
        dt = wait(lambda: green_pixels() < 5, 90)
        report("customize_keys_close", dt)
    finally:
        subprocess.run(["pkill", "-x", "nocturne.exe"])
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
