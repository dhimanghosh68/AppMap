from __future__ import annotations

import os
import shutil
import subprocess

from appmap.model import AppModel, Evidence, Investigation, Interface, State, stable_id, new_id


def inspect_ui(model: AppModel) -> dict[str, object]:
    tools = {name: shutil.which(name) for name in ("xprop", "wmctrl", "xdotool")}
    model.metadata["ui_tools"] = {k: bool(v) for k, v in tools.items()}
    if not any(tools.values()):
        model.add_investigation(Investigation(
            new_id("U"), "UNKNOWN", "UI inspection unavailable",
            "No supported X11 inspection utility found.",
            evidence=[Evidence("capability", "xprop/wmctrl/xdotool unavailable")],
        ))
        return {"available": False, "windows": 0}
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        model.add_investigation(Investigation(
            new_id("U"), "UNKNOWN", "UI session unavailable",
            "No DISPLAY or WAYLAND_DISPLAY environment was detected.",
            evidence=[Evidence("environment", "desktop display environment unavailable")],
        ))
        return {"available": False, "windows": 0}
    windows: list[str] = []
    if tools["wmctrl"]:
        try:
            proc = subprocess.run([tools["wmctrl"], "-l"], text=True, capture_output=True, timeout=5)
            if proc.returncode == 0:
                windows = [line for line in proc.stdout.splitlines() if line.strip()]
            else:
                model.add_investigation(Investigation(new_id("U"), "UNRESOLVED", "Window enumeration failed", proc.stderr.strip() or "wmctrl failed", evidence=[Evidence("tool", "wmctrl -l")]))
        except Exception as exc:
            model.add_investigation(Investigation(new_id("U"), "UNRESOLVED", "Window enumeration failed", str(exc), evidence=[Evidence("tool", "wmctrl -l")]))
    for index, line in enumerate(windows):
        state_id = stable_id("S", model.name, "window", index, line)
        model.add_state(State(state_id, line, "window", [Evidence("ui", "X11 window discovered", "wmctrl")]))
        interface_id = stable_id("I", model.name, "window", index, line)
        model.add_interface(Interface(interface_id, line, "window", state_id, [Evidence("ui", "X11 window discovered", "wmctrl")]))
    model.metadata["windows"] = windows
    return {"available": True, "windows": len(windows)}
