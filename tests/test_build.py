"""Fast tests: no browser needed."""
import json
import pathlib

import pytest

from vectyo_motion.build import ScriptError, available_themes, build, font_link, render_html, resolve_theme, validate
from vectyo_motion.scenes import SCENES

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLES = sorted(p for p in (ROOT / "examples").iterdir() if (p / "video.json").exists())
SCHEMA = json.loads((ROOT / "schema" / "video.schema.json").read_text(encoding="utf-8"))


def test_six_builtin_themes():
    assert set(available_themes()) == {"vectyo", "midnight", "sunset", "neon", "paper", "mono"}


@pytest.mark.parametrize("name", list(available_themes()))
def test_themes_have_the_keys_the_engine_needs(name):
    t = resolve_theme(name, ROOT)
    for key in ("background", "text", "primary", "accent", "fontDisplay", "backdrop"):
        assert key in t, f"{name} is missing {key}"
    assert t["backdrop"] in ("beams", "aurora", "grid", "solid")


def test_vectyo_logos_are_inlined_as_data_uris():
    logo = resolve_theme("vectyo", ROOT)["brand"]["logo"]
    assert all(v.startswith("data:image/svg+xml;base64,") for v in logo.values())


def test_extends_overrides_only_what_you_set():
    t = resolve_theme({"extends": "midnight", "primary": "#FF3366"}, ROOT)
    assert t["primary"] == "#FF3366"
    assert t["background"] == available_themes()["midnight"]["background"]


def test_unknown_theme_has_a_helpful_message():
    with pytest.raises(ScriptError, match="Built-in themes"):
        resolve_theme("does-not-exist", ROOT)


def test_font_link_includes_every_family():
    url = font_link(resolve_theme("paper", ROOT))
    assert "Fraunces" in url and "Inter" in url and "JetBrains" in url


def test_unknown_scene_type_lists_valid_types():
    with pytest.raises(ScriptError, match="Valid types"):
        validate({"scenes": [{"type": "titel"}]})


def test_unknown_format_is_rejected():
    with pytest.raises(ScriptError, match="format"):
        validate({"format": "cinema", "scenes": [{"type": "title", "text": "x"}]})


def test_missing_fields_are_warnings_not_errors():
    assert validate({"scenes": [{"type": "list"}]}) == ["Scene 1 (list): missing items"]


def test_html_is_self_contained_and_escapes_script_tags(tmp_path):
    html = render_html({"scenes": [{"type": "title", "text": "</script><b>hi</b>"}]}, tmp_path)
    assert "window.vmSeek" in html and ".vm-scene" in html
    assert "</script><b>" not in html


def test_bad_json_says_where(tmp_path):
    (tmp_path / "video.json").write_text('{"scenes": [', encoding="utf-8")
    with pytest.raises(ScriptError, match="line 1"):
        build(tmp_path)


@pytest.mark.parametrize("folder", EXAMPLES, ids=[p.name for p in EXAMPLES])
def test_examples_build_without_warnings(folder, capsys):
    out = build(folder)
    assert out.exists()
    assert "warning" not in capsys.readouterr().out
    out.unlink()


def test_schema_knows_every_scene_type():
    types = set(SCHEMA["$defs"]["scene"]["properties"]["type"]["enum"])
    assert types == set(SCENES)


def test_schema_knows_every_theme():
    names = set(SCHEMA["properties"]["theme"]["anyOf"][0]["enum"])
    assert names == set(available_themes())


@pytest.mark.parametrize("folder", EXAMPLES, ids=[p.name for p in EXAMPLES])
def test_examples_match_the_schema(folder):
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(json.loads((folder / "video.json").read_text(encoding="utf-8")), SCHEMA)


def test_schema_rejects_a_typo():
    jsonschema = pytest.importorskip("jsonschema")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"scenes": [{"type": "title", "text": "x", "subtitel": "typo"}]}, SCHEMA)


def test_packaged_skill_matches_the_repo_skill():
    a = (ROOT / ".claude" / "skills" / "vectyo-motion" / "SKILL.md").read_text(encoding="utf-8")
    b = (ROOT / "vectyo_motion" / "skill" / "SKILL.md").read_text(encoding="utf-8")
    assert a == b, "copy .claude/skills/vectyo-motion/SKILL.md to vectyo_motion/skill/SKILL.md"


def test_skill_install(tmp_path):
    from vectyo_motion.cli import main
    assert main(["skill", "--project", str(tmp_path)]) == 0
    text = (tmp_path / ".claude" / "skills" / "vectyo-motion" / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---") and "name: vectyo-motion" in text


def test_showcase_carries_the_other_videos_inside(tmp_path):
    html = render_html({"scenes": [{"type": "showcase", "items": [{"video": str(ROOT / "examples" / "06-manifesto")}]}]}, tmp_path)
    assert "srcdoc" in html and "__vmPassive" in html


def test_showcase_reports_a_missing_video(tmp_path):
    with pytest.raises(ScriptError, match="No video.json"):
        render_html({"scenes": [{"type": "showcase", "items": [{"video": "nope"}]}]}, tmp_path)


def test_music_follows_the_script():
    from vectyo_motion.sound import music
    track, meta = music(12, "energetic", bpm=120, drop=4.1, end=10)
    assert meta["drop"] == 4.0 and meta["end"] == 10.0, "drop and end snap to the beat"
    assert track.shape[1] == 2 and abs(track).max() <= 1
    sr = 44100
    before, after = track[int(2 * sr):int(3.5 * sr)], track[int(5 * sr):int(6.5 * sr)]
    assert (after ** 2).mean() > 2 * (before ** 2).mean(), "the drop should be clearly louder than the intro"
