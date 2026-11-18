"""Theme Manager ও Appearance-এর টেস্ট।"""

import json

import pytest

from app.database.connection import Database
from app.database.migrations import run_migrations
from app.services.settings_service import SettingsService
from app.services.theme_service import (
    BUILTIN_THEMES, DEFAULT_APPEARANCE, EXPORT_FORMAT, ROLES, ThemeService, clamp_appearance,
    luminance, resolve,
)

REQUIRED_KEYS = {
    "dark", "background", "accent", "accent2", "accentLight", "accentSoft", "accentEdge", "glow",
    "buttonTop", "buttonBottom", "onAccent", "text", "textMuted", "accentText", "overlayTop",
    "overlayBottom", "glass", "glassHover", "glassStrong", "glassInput", "popupFill", "sheen",
    "border", "borderHover", "divider", "track", "bgGradA", "bgGradB", "bgGradC",
}


@pytest.fixture
def db(qapp):
    d = Database(":memory:")
    run_migrations(d)
    return d


# ---------------- রঙের হিসাব ----------------
def test_spec_themes_exist():
    ids = [t["id"] for t in BUILTIN_THEMES]
    assert ids == ["golden_glass", "royal_purple", "ocean_blue", "emerald_green",
                   "rose_pink", "dark_glass", "light_glass"]
    for t in BUILTIN_THEMES:
        assert set(t["colors"]) == set(ROLES)


@pytest.mark.parametrize("theme", BUILTIN_THEMES, ids=lambda t: t["id"])
@pytest.mark.parametrize("dark", [True, False], ids=["dark", "light"])
def test_resolve_complete_and_readable(theme, dark):
    p = resolve(theme, dark, DEFAULT_APPEARANCE)
    assert REQUIRED_KEYS <= set(p)
    assert p["dark"] is dark
    # লেখা ও পটভূমির উজ্জ্বলতার পার্থক্য যথেষ্ট — যেকোনো থিমে লেখা পড়া যায়
    assert abs(luminance(p["text"]) - luminance(p["background"])) > 0.6
    # বাটনের ওপরের লেখাও পড়া যায়
    assert abs(luminance(p["onAccent"]) - luminance(p["buttonTop"])) > 0.4


def test_golden_glass_keeps_original_look():
    p = resolve(BUILTIN_THEMES[0], True, DEFAULT_APPEARANCE)
    assert p["background"] == "#14101F" and p["accent"] == "#FFB800" and p["text"] == "#FFF7E8"
    light = resolve(BUILTIN_THEMES[0], False, DEFAULT_APPEARANCE)
    assert light["background"] == "#F4ECE2" and light["text"] == "#2A1E12"


def test_card_opacity_changes_glass_alpha():
    low = resolve(BUILTIN_THEMES[0], True, clamp_appearance({"cardOpacity": 0.3}))
    high = resolve(BUILTIN_THEMES[0], True, clamp_appearance({"cardOpacity": 0.95}))
    assert int(low["glass"][1:3], 16) < int(high["glass"][1:3], 16)


def test_clamp_appearance():
    a = clamp_appearance({"cardOpacity": 5, "radius": 1, "glow": -1, "animSpeed": "x",
                          "blur": 63.6, "wallpaperBackground": 0, "unknown": 1})
    assert a == {"cardOpacity": 0.95, "radius": 6, "glow": 0.0, "animSpeed": 1.0,
                 "blur": 64, "wallpaperBackground": False}
    assert clamp_appearance(None) == DEFAULT_APPEARANCE


# ---------------- কাস্টম থিম সংরক্ষণ ----------------
def test_custom_theme_crud(db):
    svc = ThemeService(db)
    colors = dict(BUILTIN_THEMES[2]["colors"], accent="#123456")
    tid = svc.save_custom(None, "My Blue", "dark", colors)
    t = svc.get(tid)
    assert t["name"] == "My Blue" and t["colors"]["accent"] == "#123456" and not t["builtin"]
    svc.save_custom(tid, "Renamed", "light", dict(colors, text="#000000"))
    assert svc.get(tid)["name"] == "Renamed" and svc.get(tid)["mode"] == "light"
    assert svc.delete_custom("golden_glass") is False
    assert svc.delete_custom(tid) is True and svc.get(tid) is None


def test_unique_name(db):
    svc = ThemeService(db)
    assert svc.unique_name("A", ["B"]) == "A"
    assert svc.unique_name("A", ["A", "A (2)"]) == "A (3)"


# ---------------- Import / Export ----------------
def test_export_import_roundtrip(db, tmp_path):
    svc = ThemeService(db)
    text = svc.export_json(svc.get("rose_pink"), "Rose Pink")
    data = json.loads(text)
    assert data["format"] == EXPORT_FORMAT and set(data["colors"]) == set(ROLES)
    f = tmp_path / "t.json"
    f.write_text(text, encoding="utf-8")
    parsed = svc.parse_import(f)
    assert parsed["name"] == "Rose Pink" and parsed["colors"] == svc.get("rose_pink")["colors"]


@pytest.mark.parametrize("content,error", [
    ("not json", "th_err_file"),
    ('{"format": "other", "colors": {}}', "th_err_format"),
    ('{"format": "golden-glass-theme", "colors": {"text": "#FFFFFF"}}', "th_err_format"),  # accent নেই
    ('[1, 2, 3]', "th_err_format"),
])
def test_import_rejects_bad_files(db, tmp_path, content, error):
    f = tmp_path / "bad.json"
    f.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError) as exc:
        ThemeService(db).parse_import(f)
    assert str(exc.value) == error


def test_import_ignores_invalid_values_and_huge_files(db, tmp_path):
    svc = ThemeService(db)
    f = tmp_path / "x.json"
    f.write_text(json.dumps({"format": EXPORT_FORMAT, "name": "X\u0000Y" * 30, "mode": "weird",
                             "colors": {"accent": "#00ff00", "text": "red; drop table", "glow": 5}}),
                 encoding="utf-8")
    parsed = svc.parse_import(f)
    assert parsed["colors"]["accent"] == "#00FF00"
    assert parsed["colors"]["text"] == BUILTIN_THEMES[0]["colors"]["text"]     # ভুল মান বাদ
    assert parsed["mode"] == "dark" and len(parsed["name"]) <= 40 and "\u0000" not in parsed["name"]
    big = tmp_path / "big.json"
    big.write_text(" " * (70 * 1024), encoding="utf-8")
    with pytest.raises(ValueError):
        svc.parse_import(big)


# ---------------- Controller ----------------
@pytest.fixture
def ctrl(db):
    from app.controllers.app_controller import AppController
    from app.controllers.theme_controller import ThemeController
    settings = SettingsService(db)
    app_ctrl = AppController(settings)
    return ThemeController(ThemeService(db), settings, app_ctrl), settings, app_ctrl


def test_preview_then_cancel_restores(ctrl):
    c, settings, _ = ctrl
    c.previewTheme("ocean_blue")
    assert c.previewId == "ocean_blue" and c.palette["accent"] == "#38BDF8"
    assert settings.get("current_theme") == "golden_glass"          # প্রিভিউ সংরক্ষিত হয় না
    c.cancelPreview()
    assert c.previewId == "" and c.palette["accent"] == "#FFB800"


def test_apply_persists_and_forces_mode(ctrl):
    c, settings, app_ctrl = ctrl
    c.applyTheme("light_glass")
    assert settings.get("current_theme") == "light_glass"
    assert app_ctrl.darkMode is False and c.palette["dark"] is False
    c.applyTheme("royal_purple")                                     # সাধারণ থিম মোড বদলায় না
    assert app_ctrl.darkMode is False and c.palette["accent"] == "#A855F7"


def test_custom_draft_save_and_delete(ctrl):
    c, settings, _ = ctrl
    c.startCustom("emerald_green")
    assert c.editing
    c.setDraftColor("accent", "#f59e0b")
    c.setDraftColor("accent", "not-a-color")                        # উপেক্ষিত
    assert c.palette["accent"] == "#F59E0B"
    c.saveDraft()
    assert not c.editing
    custom_id = c.activeId
    assert custom_id.startswith("custom_") and settings.get("current_theme") == custom_id
    c.deleteTheme(custom_id)
    assert c.activeId == "golden_glass"


def test_cancel_draft_changes_nothing(ctrl):
    c, settings, _ = ctrl
    before = len(c.themes)
    c.startCustom("golden_glass")
    c.setDraftColor("background", "#000000")
    c.cancelDraft()
    assert len(c.themes) == before and c.palette["background"] == "#14101F"


def test_appearance_persist_and_reset(ctrl):
    c, settings, _ = ctrl
    c.setAppearance("radius", 26)
    c.setAppearance("cardOpacity", 2.0)
    assert settings.get("appearance")["radius"] == 26
    assert c.look["cardOpacity"] == 0.95
    c.resetAppearance()
    assert c.look == DEFAULT_APPEARANCE
