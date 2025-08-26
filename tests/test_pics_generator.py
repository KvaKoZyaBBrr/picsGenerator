import json
from pathlib import Path

import pytest
from PIL import Image

import picsGenerator as pg


@pytest.fixture()
def base_config():
    return {
        "width": 1920,
        "heigh": 1080,
        "name": "outFile",
        "wallColor": "#272b33",
        "codeColor": "#ffffff",
        "words": ["Hello", "World"],
        "percent": 1,
        "codeBorder": 0,
        "codePosition_x": 10,
        "codePosition_y": 10,
    }


def test_sanitize_filename_component():
    assert pg.sanitize_filename_component("simple") == "simple"
    assert pg.sanitize_filename_component("../../evil") == "evil"
    assert pg.sanitize_filename_component("name with spaces!") == "name_with_spaces_"
    assert pg.sanitize_filename_component(123) == "123"
    assert pg.sanitize_filename_component("") == "output"


@pytest.mark.parametrize("key", [
    "width", "heigh", "percent", "codeBorder", "codePosition_x", "codePosition_y",
    "wallColor", "codeColor", "words"
])
def test_validate_config_missing_keys(base_config, key):
    cfg = base_config.copy()
    cfg.pop(key)
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)


def test_validate_config_non_dict():
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(None)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config("not a dict")  # type: ignore[arg-type]


def test_validate_config_types_and_ranges(base_config):
    # width wrong type
    cfg = base_config.copy(); cfg["width"] = "abc"
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)

    # heigh zero
    cfg = base_config.copy(); cfg["heigh"] = 0
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)

    # negative border
    cfg = base_config.copy(); cfg["codeBorder"] = -1
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)

    # percent wrong type
    cfg = base_config.copy(); cfg["percent"] = "nope"
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)

    # percent non-positive
    cfg = base_config.copy(); cfg["percent"] = 0
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)


def test_validate_config_colors_and_words(base_config):
    # invalid hex color
    cfg = base_config.copy(); cfg["wallColor"] = "blue"
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)

    # words not list
    cfg = base_config.copy(); cfg["words"] = "hello"
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)

    # words with non-string
    cfg = base_config.copy(); cfg["words"] = ["ok", 123]
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)

    # words empty after trimming
    cfg = base_config.copy(); cfg["words"] = ["   "]
    with pytest.raises(ValueError):
        pg.validate_and_normalize_config(cfg)


def test_create_wall_and_code(base_config):
    wall = pg.create_wall(100, 50, "#000")
    assert isinstance(wall, Image.Image)
    assert wall.size == (100, 50)

    code = pg.create_code("#fff", "#000", "Hi", 2, 1)
    assert isinstance(code, Image.Image)
    wall.paste(code, (0, 0))  # should not raise


def test_generate_images_creates_files(tmp_path: Path, base_config):
    out_dir = tmp_path / "out"
    cfg = base_config.copy()
    cfg["name"] = "../../evil"

    paths = pg.generate_images(cfg, output_dir=out_dir)
    assert len(paths) == len(cfg["words"]) == 2
    for idx, p in enumerate(paths):
        assert p.exists()
        assert p.parent == out_dir
        assert p.name.startswith("evil_")
        assert p.suffix == ".jpg"


def test_generate_images_non_dict(tmp_path: Path):
    with pytest.raises(ValueError):
        pg.generate_images(None, output_dir=tmp_path)  # type: ignore[arg-type]