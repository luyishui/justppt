from __future__ import annotations

import os
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ImageTask:
    task_id: str
    slide_id: str
    layer_id: str
    image_task_type: str
    prompt: str
    negative_prompt: str | None
    target_width_px: int
    target_height_px: int
    bbox: list[int]
    expected_usage: str
    text_policy: str


@dataclass
class ImageResult:
    task_id: str
    status: str
    path: str | None
    width_px: int | None
    height_px: int | None
    provider: str
    source: str
    error: str | None = None


def png_chunk(kind: bytes, data: bytes) -> bytes:
    payload = kind + data
    return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)


def write_mock_png(path: Path, width: int, height: int, seed: int) -> None:
    width = max(64, width)
    height = max(36, height)
    rows = []
    base_r = 38 + (seed * 29) % 90
    base_g = 72 + (seed * 17) % 90
    base_b = 112 + (seed * 11) % 90
    for y in range(height):
        row = bytearray(b"\x00")
        for x in range(width):
            wave = ((x * 7 + y * 5 + seed * 13) % 96)
            stripe = 38 if ((x + seed * 31) // max(24, width // 14)) % 5 == 0 else 0
            r = min(255, base_r + wave // 3 + stripe)
            g = min(255, base_g + wave // 4 + stripe // 2)
            b = min(255, base_b + wave // 2)
            row.extend((r, g, b))
        rows.append(bytes(row))
    data = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(b"".join(rows), level=6))
        + png_chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


class ImageProvider:
    provider_name = "base"
    source = "unknown"

    def generate(self, task: ImageTask, output_dir: Path) -> ImageResult:
        raise NotImplementedError


class MockImageProvider(ImageProvider):
    provider_name = "mock"
    source = "mock_generated"

    def generate(self, task: ImageTask, output_dir: Path) -> ImageResult:
        safe_name = f"{task.slide_id}_{task.layer_id}.png"
        path = output_dir / safe_name
        seed = sum(ord(ch) for ch in task.task_id)
        write_mock_png(path, task.target_width_px, task.target_height_px, seed)
        return ImageResult(
            task_id=task.task_id,
            status="ready",
            path=str(path),
            width_px=max(64, task.target_width_px),
            height_px=max(36, task.target_height_px),
            provider=self.provider_name,
            source=self.source,
        )


class RealImageProvider(ImageProvider):
    provider_name = "real"
    source = "generated"

    def __init__(self) -> None:
        self.api_key = os.environ.get("JUSTPPT_IMAGE_API_KEY")
        if not self.api_key:
            raise SystemExit(
                "Missing JUSTPPT_IMAGE_API_KEY for --provider real. "
                "V1.5 does not silently fall back to mock."
            )

    def generate(self, task: ImageTask, output_dir: Path) -> ImageResult:
        raise SystemExit(
            "Real image provider adapter is configured but no concrete API backend is implemented yet. "
            "Use --provider mock for offline eval, or implement the API call in image_provider.py."
        )


def provider_for(mode: str) -> ImageProvider:
    if mode == "mock":
        return MockImageProvider()
    if mode == "real":
        return RealImageProvider()
    raise SystemExit(f"Unsupported image provider: {mode}")
