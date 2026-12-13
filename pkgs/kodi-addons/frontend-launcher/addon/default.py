import json
import os
import re
import subprocess
import tempfile

import xbmc
import xbmcgui


MANIFEST = "/etc/nixos-tvbox/frontend-launchers.json"
REQUEST_DIRECTORY = "/run/tvbox-frontend"
REQUEST = os.path.join(REQUEST_DIRECTORY, "request")


def notify(message, level=xbmcgui.NOTIFICATION_ERROR):
    xbmcgui.Dialog().notification(
        "External frontends", message, level
    )


def preflight(launcher):
    command = launcher.get("checkCommand")
    if command is None:
        return ""

    dialog = xbmcgui.DialogProgress()
    dialog.create("External frontends", f"Checking {launcher['label']}…")
    try:
        result = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            timeout=launcher.get("checkTimeout", 10),
            check=False,
        )
    except subprocess.TimeoutExpired:
        notify("Sunshine discovery or connection timed out")
        return None
    except OSError as error:
        notify(str(error))
        return None
    finally:
        dialog.close()

    if result.returncode == 0:
        return result.stdout

    output = result.stdout.strip().splitlines()
    notify(output[-1][:240] if output else "Moonlight preflight failed")
    return None


def main():
    with open(MANIFEST, "r", encoding="utf-8") as manifest_file:
        launchers = json.load(manifest_file)

    if not launchers:
        notify("No frontends are configured")
        return

    if len(launchers) == 1:
        launcher = launchers[0]
    else:
        selected = xbmcgui.Dialog().select(
            "Launch frontend", [launcher["label"] for launcher in launchers]
        )
        if selected < 0:
            return
        launcher = launchers[selected]
    output = preflight(launcher)
    if output is None:
        return

    request = launcher["id"] + "\n"
    if launcher.get("moonlightAppPicker"):
        # Moonlight list prints numbered titles alongside connection diagnostics.
        apps = re.findall(r"^[0-9]+\. ([^\r\n]+)$", output, re.MULTILINE)
        if not apps:
            notify("Sunshine returned no applications")
            return
        index = xbmcgui.Dialog().select("Choose a Sunshine app", apps)
        if index < 0:
            return
        request += apps[index] + "\n"

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=REQUEST_DIRECTORY, delete=False
    ) as request_file:
        request_file.write(request)
        request_file.flush()
        os.fsync(request_file.fileno())
    os.replace(request_file.name, REQUEST)
    xbmc.executebuiltin("Quit")


try:
    main()
except (OSError, ValueError, KeyError, TypeError) as error:
    notify(str(error))
