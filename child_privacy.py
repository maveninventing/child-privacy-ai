"""Deliberately limited local review baseline, not a trained model."""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


CHILD_HEADERS = {"criança", "menor", "adolescente", "child", "minor"}
HEADER = re.compile(r"^\s*\[([^\]\n]+)\]\s*$")
FIELD = re.compile(
    r"^\s*(nome|name|cpf|rg|documento|id|identificador|endere[cç]o|address|"
    r"escola|school|matr[ií]cula|student id|data de nascimento|date of birth|"
    r"e-?mail|telefone|phone|contato|contact)\s*[:=]\s*(.*?)\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Detection:
    start: int
    end: int
    category: str


def detect_text(text: str) -> list[Detection]:
    """Return spans in explicit child sections; no age or identity inference."""
    spans: list[Detection] = []
    offset = 0
    active = False
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        section = HEADER.fullmatch(body)
        if section:
            active = section.group(1).strip().casefold() in CHILD_HEADERS
        elif active:
            match = FIELD.fullmatch(body)
            if match and match.group(2):
                start, end = match.span(2)
                spans.append(Detection(offset + start, offset + end,
                                       match.group(1).casefold()))
        offset += len(line)
    return spans


def review_text(text: str) -> tuple[str, list[Detection]]:
    spans = detect_text(text)
    pieces = []
    cursor = 0
    for span in spans:
        pieces.extend((text[cursor:span.start], "[REDACTED]"))
        cursor = span.end
    pieces.append(text[cursor:])
    return "".join(pieces), spans


def face_proposals(path: Path) -> list[tuple[int, int, int, int]]:
    """Optional local generic face localization; NOT an age classifier."""
    import cv2
    img = cv2.imread(str(path), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    if img is None:
        raise ValueError("Could not read input image")
    classifier = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    if classifier.empty():
        raise RuntimeError("Local detector failed to load")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return [tuple(map(int, item)) for item in classifier.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(25, 25)
    )]


def redact_image(path: Path, out: Path, boxes: list, child_context: str) -> int:
    """Create a fresh local human-review image with opaque redactions."""
    if child_context != "confirmed":
        raise ValueError("Operator must confirm child-related context")
    if not isinstance(boxes, list):
        raise ValueError("Boxes must be a list")
    if out.suffix.lower() != ".png":
        raise ValueError("Review output must be PNG")
    if path.resolve() == out.resolve():
        raise ValueError("Input and output must differ")
    from PIL import Image, ImageDraw
    with Image.open(path) as img:
        if getattr(img, "n_frames", 1) != 1:
            raise ValueError("Multi-frame input is unsupported")
        if img.getexif().get(274, 1) != 1:
            raise ValueError("Normalize image orientation before selecting boxes")
        # Work from raw pixels in the same coordinate system as detector boxes.
        source = img.convert("RGB")
        clean = Image.new("RGB", source.size)
        clean.paste(source)
    width, height = clean.size
    draw = ImageDraw.Draw(clean)
    validated = []
    for box in boxes:
        if not isinstance(box, (list, tuple)) or len(box) != 4:
            raise ValueError("Each box must be [x,y,width,height]")
        if any(type(v) is not int for v in box):
            raise ValueError("Box values must be integers")
        x, y, w, h = box
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > width or y + h > height:
            raise ValueError("Invalid or out-of-bounds box")
        validated.append((x, y, x + w - 1, y + h - 1))
    for bounds in validated:
        draw.rectangle(bounds, fill="black")
    clean.save(out, format="PNG")
    return len(validated)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    text = sub.add_parser("text", help="Create a draft using explicit record sections")
    text.add_argument("input", type=Path)
    text.add_argument("--output", type=Path, required=True)
    image = sub.add_parser("image", help="Create a draft with opaque image masks")
    image.add_argument("input", type=Path)
    image.add_argument("--output", type=Path, required=True)
    image.add_argument("--child-context", choices=["confirmed"], required=True)
    group = image.add_mutually_exclusive_group(required=True)
    group.add_argument("--boxes", help="JSON array of reviewer-selected boxes")
    group.add_argument("--detect-faces", action="store_true")
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Input and output must differ")
    if args.action == "text":
        value = args.input.read_text(encoding="utf-8")
        draft, spans = review_text(value)
        args.output.write_text(draft, encoding="utf-8")
        summary = {"status": "human_review_required", "detections": [asdict(s) for s in spans]}
    else:
        boxes = face_proposals(args.input) if args.detect_faces else json.loads(args.boxes)
        count = redact_image(args.input, args.output, boxes, args.child_context)
        summary = {"status": "human_review_required", "face_boxes_masked": count}
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
