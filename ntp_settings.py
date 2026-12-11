import json
import math
import os
import tempfile


DEFAULT_SETTINGS = {
    "percentile": 95.0,
    "headroom": 1.25,
    "method": "udp",
}


def validate_settings(settings):
    if not isinstance(settings, dict):
        raise ValueError("settings must be a JSON object")

    percentile = settings.get("percentile")
    headroom = settings.get("headroom")
    method = settings.get("method")

    def finite_number(value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        try:
            return math.isfinite(value)
        except OverflowError:
            return False

    if (
        not finite_number(percentile)
        or not 0 < percentile <= 100
    ):
        raise ValueError("percentile must be a finite number in (0, 100]")
    if (
        not finite_number(headroom)
        or headroom <= 0
    ):
        raise ValueError("headroom must be a finite number greater than 0")
    if method not in ("udp", "w32tm"):
        raise ValueError('method must be "udp" or "w32tm"')
    if method == "w32tm" and os.name != "nt":
        raise ValueError('method "w32tm" is only available on Windows')
    return {"percentile": percentile, "headroom": headroom, "method": method}


def load_settings(path):
    try:
        with open(path, "r", encoding="utf-8") as settings_file:
            settings = json.load(settings_file)
    except FileNotFoundError:
        return DEFAULT_SETTINGS.copy()
    return validate_settings(settings)


def save_settings(path, settings):
    settings = validate_settings(settings)
    directory = os.path.dirname(os.path.abspath(path))
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=directory, delete=False
        ) as settings_file:
            temporary_path = settings_file.name
            json.dump(settings, settings_file, allow_nan=False, indent=2)
            settings_file.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and os.path.exists(temporary_path):
            os.remove(temporary_path)
