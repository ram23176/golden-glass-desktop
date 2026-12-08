"""বাংলা ও ইংরেজিতে একই key আছে কি না যাচাই — কোনো লেখা বাদ পড়লে টেস্ট ব্যর্থ হবে।"""

import re
from pathlib import Path

from app.core.i18n import STRINGS, get_strings

ROOT = Path(__file__).resolve().parents[1]


def test_same_keys_in_both_languages():
    bn, en = set(STRINGS["bn"]), set(STRINGS["en"])
    assert bn - en == set(), f"ইংরেজিতে নেই: {bn - en}"
    assert en - bn == set(), f"বাংলায় নেই: {en - bn}"


def test_no_empty_strings():
    for lang, table in STRINGS.items():
        for key, value in table.items():
            assert value.strip(), f"{lang}.{key} খালি"


def test_unknown_language_falls_back_to_bangla():
    assert get_strings("xx") is STRINGS["bn"]


def test_all_qml_string_keys_exist():
    """QML-এ ব্যবহৃত App.strings.xxx এবং navigation key-গুলো সত্যিই আছে কি না।"""
    keys = set(STRINGS["bn"])
    pattern = re.compile(r"App\.strings\.([a-z0-9_]+)|\"((?:nav|desc|qa)_[a-z_]+)\"")
    missing = set()
    for qml in (ROOT / "ui").rglob("*.qml"):
        for m in pattern.finditer(qml.read_text(encoding="utf-8")):
            key = m.group(1) or m.group(2)
            if key not in keys:
                missing.add(f"{qml.name}: {key}")
    assert not missing, f"অনুপস্থিত key: {sorted(missing)}"


def test_python_side_keys_exist():
    """Python থেকে পাঠানো Toast বার্তা, Tray মেনু ও ক্যাটাগরির নাম।"""
    from app.services.wallpaper_library import CATEGORY_KEYS
    keys = set(STRINGS["bn"])
    used = set()
    for py in (ROOT / "app").rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        used |= set(re.findall(r'notify\.emit\(\s*"([a-z_]+)"', text))
        used |= set(re.findall(r'(?<!\w)t\["([a-z]+_[a-z_]+)"\]', text))   # যেমন t["tray_open"]
        used |= set(re.findall(r'"((?:fc|fc_n|n|dr|th|ap|sc|wg|bk|st)_[a-z_]+)"', text))  # Error/বার্তার key
    from app.services.folder_icon_renderer import FOLDER_COLORS
    from app.services.theme_service import BUILTIN_THEMES, ROLES
    used |= {f"theme_{t['id']}" for t in BUILTIN_THEMES}
    used |= {f"role_{r}" for r in ROLES}
    used |= {f"bk_kind_{k}" for k in ("manual", "auto", "safety", "restore")}
    from app.services.widget_service import _preset_candidates
    used |= {f"sc_{key}" for key, _ in _preset_candidates()}
    used |= {f"cat_{k}" for k in CATEGORY_KEYS}
    used |= {f"fcolor_{k}" for k, _ in FOLDER_COLORS} | {"fcolor_custom", "fcolor_image"}
    used |= {f"res_{c}" for c in ("4k", "2k", "fhd", "hd", "low")}
    used |= {f"fit_{f}" for f in ("fill", "fit", "stretch", "center", "span", "tile")}
    used |= {f"dr_kind_{k}" for k in ("ssd", "hdd", "usb", "removable", "network", "cdrom", "ram", "fixed", "unknown")}
    used |= {f"band_{b}" for b in ("good", "warn", "low", "critical")}
    used |= {f"band_range_{b}" for b in ("good", "warn", "low", "critical")}
    from app.services.cleaner_service import CATEGORIES
    used |= {f"cl_cat_{k}" for k in CATEGORIES} | {f"cl_cat_{k}_desc" for k in CATEGORIES}
    used |= set(re.findall(r'"(cl_[a-z_]+)"', (ROOT / "app" / "controllers" / "cleaner_controller.py")
                           .read_text(encoding="utf-8")))
    assert used - keys == set(), f"অনুপস্থিত key: {sorted(used - keys)}"
