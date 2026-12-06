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
    types = set(SCHEMA["$defs"]["scene"]["properties"]["type"]["anyOf"][0]["enum"])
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


def test_beat_and_drop_detection(tmp_path):
    """A song's tempo and drop are found within a few hundredths of a second."""
    from vectyo_motion.audio import analyse, music_start
    from vectyo_motion.sound import _save, music
    track, meta = music(26, "energetic", bpm=120, drop=8, end=None, seed=3)
    _save(tmp_path, "song", track, .89)
    a = analyse(next(tmp_path.glob("song.*")))
    assert abs(a["bpm"] - 120) < 1
    assert a["drop"] is not None and abs(a["drop"] - meta["drop"]) < .1
    start = music_start(a, 5.5)
    assert abs((a["drop"] - start) - 5.5) < 1e-6, "the song's drop lands on the video's drop"


def test_music_voice_and_captions_are_resolved(tmp_path):
    from vectyo_motion.sound import _save, music
    track, _ = music(20, "energetic", bpm=120, drop=8, end=None, seed=3)
    _save(tmp_path, "song", track, .89)
    song = next(tmp_path.glob("song.*")).name
    (tmp_path / "voice.wav").write_bytes((tmp_path / song).read_bytes())
    (tmp_path / "captions.json").write_text(json.dumps([{"w": "Hola", "t": .5, "e": .9}]), encoding="utf-8")
    html = render_html({"bpm": "auto", "music": song, "voice": "voice.wav", "captions": "captions.json",
                        "scenes": [{"type": "title", "text": "x"}]}, tmp_path)
    data = json.loads(html.split('id="vm-script">')[1].split("</script>")[0])
    assert abs(data["bpm"] - 120) < 1 and data["_music"]["analysis"]["drop"] is not None
    assert data["_voice"]["duck"] is True and data["captions"][0]["w"] == "Hola"
    assert list((tmp_path / ".vm-cache").glob("beats-*.json")), "the analysis is cached"


def test_missing_audio_is_a_clear_error(tmp_path):
    with pytest.raises(ScriptError, match="Music not found"):
        render_html({"music": "nope.mp3", "scenes": [{"type": "title", "text": "x"}]}, tmp_path)
    with pytest.raises(ScriptError, match="vmotion captions"):
        render_html({"captions": "nope.json", "scenes": [{"type": "title", "text": "x"}]}, tmp_path)


@pytest.mark.parametrize("look", ["editorial", "brutalist", "retro", "glass", "minimal", "y2k"])
def test_looks_change_type_but_keep_colours(look, tmp_path):
    html = render_html({"theme": {"extends": "midnight", "primary": "#FF0000"}, "look": look, "scenes": [{"type": "title", "text": "x"}]}, tmp_path)
    data = json.loads(html.split('id="vm-script">')[1].split("</script>")[0])
    assert data["theme"]["primary"] == "#FF0000", "the colours you set win over the look"
    assert f"/* look: {look} */" in html


def test_unknown_look_lists_the_looks(tmp_path):
    with pytest.raises(ScriptError, match="editorial"):
        render_html({"look": "nope", "scenes": [{"type": "title", "text": "x"}]}, tmp_path)


def test_packs_build_and_use_fictional_brands(tmp_path):
    from vectyo_motion.cli import available_packs, main
    packs = available_packs()
    assert len(packs) >= 6
    for name in packs:
        assert main(["new", str(tmp_path / name), "--pack", name]) == 0
        script = json.loads((tmp_path / name / "video.json").read_text(encoding="utf-8"))
        assert "_pack" not in script and script["brand"]["signature"].startswith("A sample brand")
        assert not validate(script), name
        render_html(script, tmp_path / name)


def test_brand_reads_a_page_and_makes_a_readable_theme():
    from vectyo_motion.brand import contrast, read_page, theme_from
    page = read_page("""<html><head><title>Kiwi Bakery | Fresh bread</title><meta name="theme-color" content="#2E7D32">
      <link rel="apple-touch-icon" href="/icon.png"><link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=Lato" rel="stylesheet">
      </head><body><img src="/img/logo.svg" alt="Kiwi logo"></body></html>""", "https://kiwi.example/")
    assert page["name"] == "Kiwi Bakery"
    assert page["logos"][0] == "https://kiwi.example/img/logo.svg"
    assert page["fonts"][:2] == ["Playfair Display", "Lato"]
    t = theme_from(page["colours"] + ["#F9A825"], page["fonts"])
    assert t["primary"] in ("#2E7D32", "#F9A825") and t["fontDisplay"] == "Playfair Display"
    assert contrast(t["text"], t["background"]) >= 7 and contrast(t["accent"], t["background"]) >= 3


PLUGIN = ROOT / "examples" / "plugins" / "countdown.js"


def test_plugins_add_scene_types_and_effects(tmp_path):
    (tmp_path / "countdown.js").write_text(PLUGIN.read_text(encoding="utf-8"), encoding="utf-8")
    script = {"plugins": ["countdown.js"], "scenes": [{"type": "countdown", "text": "Go", "fx": "hearts"}]}
    assert not validate(script, tmp_path)
    html = render_html(script, tmp_path)
    assert "/* plugin: countdown.js */" in html and html.index("VMPlugins") < html.index("Vectyo Motion — animation core")
    with pytest.raises(ScriptError, match="countdown"):
        validate(script)  # without the plugin, the type is unknown


def test_unknown_fx_is_rejected():
    with pytest.raises(ScriptError, match="confetti"):
        validate({"scenes": [{"type": "title", "text": "x", "fx": "fireworks"}]})


def test_icons_are_inlined_from_the_cache(tmp_path, monkeypatch):
    from vectyo_motion import build as b
    monkeypatch.setattr(b, "CACHE", tmp_path / "cache")
    (tmp_path / "cache" / "icons").mkdir(parents=True)
    (tmp_path / "cache" / "icons" / "mdi--scissors.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h24v24z"/></svg>', encoding="utf-8")
    html = render_html({"scenes": [{"type": "title", "text": "Cut [[icon:mdi:scissors]]"}]}, tmp_path)
    data = json.loads(html.split('id="vm-script">')[1].split("</script>")[0])
    assert data["_icons"]["mdi:scissors"].startswith("data:image/svg+xml;base64,")


def test_lottie_is_inlined(tmp_path, monkeypatch):
    from vectyo_motion import build as b
    monkeypatch.setattr(b, "CACHE", tmp_path / "cache")
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "lottie-5.12.2.min.js").write_text("window.lottie={};", encoding="utf-8")
    (tmp_path / "a.json").write_text(json.dumps({"fr": 30, "ip": 0, "op": 60, "layers": []}), encoding="utf-8")
    html = render_html({"scenes": [{"type": "lottie", "src": "a.json"}]}, tmp_path)
    assert "window.lottie={};" in html and '"_data"' in html
    with pytest.raises(ScriptError, match="Lottie file not found"):
        render_html({"scenes": [{"type": "lottie", "src": "nope.json"}]}, tmp_path)


def test_batch_makes_one_video_per_row(tmp_path):
    from vectyo_motion.cli import main
    tpl = tmp_path / "tpl"
    tpl.mkdir()
    (tpl / "video.json").write_text(json.dumps({"scenes": [{"type": "title", "text": "Hola {{name}}"}, {"type": "outro", "action": "{{offer}}"}]}), encoding="utf-8")
    (tpl / "logo.svg").write_text("<svg/>", encoding="utf-8")
    (tmp_path / "rows.csv").write_text("name,offer\nMerlo Café,2x1\nPeña Gym,Free class\n", encoding="utf-8")
    assert main(["batch", str(tpl), str(tmp_path / "rows.csv"), str(tmp_path / "out")]) == 0
    folders = sorted((tmp_path / "out").iterdir())
    assert [f.name for f in folders] == ["01-merlo-cafe", "02-pena-gym"]
    v = json.loads((folders[1] / "video.json").read_text(encoding="utf-8"))
    assert v["scenes"][0]["text"] == "Hola Peña Gym" and v["scenes"][1]["action"] == "Free class"
    assert (folders[0] / "logo.svg").exists()
