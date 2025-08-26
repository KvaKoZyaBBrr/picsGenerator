from pathlib import Path
import json
import re
from typing import Any, Dict, List, Optional

from PIL import Image
import qrcode


def create_wall(width: int, heigh: int, color: str) -> Image.Image:
    """Create a new background image (the "wall")."""
    return Image.new(mode="RGB", size=(width, heigh), color=color)


def create_code(fill_color: str, back_color: str, word: str, box_size: int, border: int) -> Image.Image:
    """Create a QR code image for the provided word/text."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(word)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color=fill_color, back_color=back_color)
    # qrcode returns a PilImage wrapper; get the underlying PIL.Image and ensure RGB mode
    pil_img = getattr(qr_img, "get_image", lambda: qr_img)()
    if pil_img.mode != "RGB":
        pil_img = pil_img.convert("RGB")
    return pil_img


def sanitize_filename_component(component: str) -> str:
    """Sanitize user-provided file name component to prevent traversal and disallowed chars.

    Keeps alphanumerics, dash, underscore; replaces other chars with underscore.
    Drops only leading dots/underscores to avoid hidden files and traversal remnants.
    """
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", str(component))
    safe = safe.lstrip("._")
    return safe or "output"


def _validate_hex_color(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("Color must be a string")
    if not re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", value):
        raise ValueError("Color must be a hex value like #fff or #ffffff")


def validate_and_normalize_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """Validate config and coerce types where reasonable. Raises ValueError on problems."""
    if not isinstance(config, dict):
        raise ValueError("config must be a dict")

    # Integers
    for key in ["width", "heigh", "codeBorder", "codePosition_x", "codePosition_y"]:
        if key not in config:
            raise ValueError(f"Missing required config key: {key}")
        try:
            config[key] = int(config[key])
        except Exception as exc:
            raise ValueError(f"Config key {key} must be an integer") from exc

    if config["width"] <= 0 or config["heigh"] <= 0:
        raise ValueError("width and heigh must be positive integers")
    if config["codeBorder"] < 0:
        raise ValueError("codeBorder cannot be negative")

    # Percent as float multiplier
    if "percent" not in config:
        raise ValueError("Missing required config key: percent")
    try:
        config["percent"] = float(config["percent"])
    except Exception as exc:
        raise ValueError("percent must be a number") from exc
    if config["percent"] <= 0:
        raise ValueError("percent must be positive")

    # Colors
    for key in ["wallColor", "codeColor"]:
        if key not in config:
            raise ValueError(f"Missing required config key: {key}")
        _validate_hex_color(config[key])

    # Words
    if "words" not in config or not isinstance(config["words"], list):
        raise ValueError("words must be a list of strings")
    words: List[str] = []
    for item in config["words"]:
        if not isinstance(item, str):
            raise ValueError("All words must be strings")
        text = item.strip()
        if text:
            words.append(text)
    if not words:
        raise ValueError("words list cannot be empty")
    config["words"] = words

    # Name
    name = config.get("name", "output")
    config["name"] = sanitize_filename_component(name)

    return config


def generate_images(config: Dict[str, Any], output_dir: Optional[Path] = None) -> List[Path]:
    """Generate images for all words and return the list of saved paths."""
    if not isinstance(config, dict):
        raise ValueError("config must be a dict")

    cfg = validate_and_normalize_config(config.copy())

    # Compute integer QR box size (>= 1)
    code_size = max(1, int((cfg["width"] / 800) * cfg["percent"]))

    # Prepare output directory
    base_dir = Path(__file__).resolve().parent
    out_dir = output_dir or (base_dir / "pics")
    out_dir.mkdir(parents=True, exist_ok=True)

    saved_paths: List[Path] = []
    for index, word in enumerate(cfg["words"]):
        wall = create_wall(cfg["width"], cfg["heigh"], cfg["wallColor"])
        code_img = create_code(cfg["codeColor"], cfg["wallColor"], word, code_size, cfg["codeBorder"])
        wall.paste(code_img, (cfg["codePosition_x"], cfg["codePosition_y"]))
        out_path = out_dir / f"{cfg['name']}_{index}.jpg"
        wall.save(out_path)
        saved_paths.append(out_path)

    return saved_paths


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    config_path = script_dir / "config.json"
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as f:
        raw_config = json.load(f)

    generate_images(raw_config)


if __name__ == "__main__":
    main()