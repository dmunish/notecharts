"""Encode a chart's frames, PNGs, into a GIF, MP4 or WebP with ffmpeg."""

from __future__ import annotations

import functools
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

from ._assets import TROUBLESHOOTING

_ARGUMENTS = {
    'mp4': ['-vf', 'crop=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
            '-crf', '18', '-tune', 'animation', '-movflags', '+faststart'],
    'webp': ['-c:v', 'libwebp_anim', '-lossless', '1', '-compression_level', '2', '-loop', '0'],
}
_ENCODERS = {'gif': 'gif', 'mp4': 'libx264', 'webp': 'libwebp_anim'}


def find_ffmpeg(format: str) -> str:
    """The first ffmpeg that has *format*'s encoder: on ``PATH``, then the one the ``imageio-ffmpeg``
    package ships. Minimal builds (Fedora's ffmpeg-free, slim Docker images) lack libx264."""
    candidates = [path for path in (shutil.which('ffmpeg'), _bundled_ffmpeg()) if path]
    encoder = _ENCODERS[format]
    for path in candidates:
        if encoder in _encoders(path):
            return path
    lacking = ''.join(f'\n  {path} has no {encoder} encoder' for path in candidates)
    raise RuntimeError(f'Exporting {format.upper()} needs ffmpeg with the {encoder} encoder: '
                       f'pip install "notecharts[video]", or put such an ffmpeg on PATH.{lacking}'
                       f'\nSee {TROUBLESHOOTING}a-video-needs-ffmpeg')


def _bundled_ffmpeg() -> str | None:
    try:
        import imageio_ffmpeg
    except ImportError:
        return None
    return imageio_ffmpeg.get_ffmpeg_exe()


@functools.cache
def _encoders(path: str) -> set[str]:
    """The encoders an ffmpeg lists, read once per process."""
    try:
        listing = subprocess.run([path, '-hide_banner', '-encoders'], capture_output=True, text=True,
                                 encoding='utf-8', errors='replace', timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return set()
    return {words[1] for line in listing.splitlines() if len(words := line.split()) > 1}


def encode(format: str, fps: float, record: Callable[[], list[bytes]]) -> bytes:
    """The video of the frames *record* returns, once a capable ffmpeg is known to be there.

    The frames are piped to ffmpeg, which read them 3 times slower from files on Windows. A GIF
    takes two passes, because it needs one palette for all its frames: a palette per frame made it
    3.5 times larger and slower, and one generated while the frames stream in keeps them all in
    memory, decoded."""
    ffmpeg = find_ffmpeg(format)
    frames = b''.join(record())
    with tempfile.TemporaryDirectory() as folder:
        path, palette = Path(folder, f'video.{format}'), Path(folder, 'palette.png')
        if format == 'gif':
            _run(ffmpeg, format, fps, frames, '-vf', 'palettegen', palette)
            # diff_mode=rectangle dithers only what changed, so still areas don't shimmer
            _run(ffmpeg, format, fps, frames, '-i', palette, '-lavfi', 'paletteuse=diff_mode=rectangle',
                 '-loop', '0', path)
        else:
            _run(ffmpeg, format, fps, frames, *_ARGUMENTS[format], path)
        return path.read_bytes()


def _run(ffmpeg: str, format: str, fps: float, frames: bytes, *arguments: str | Path) -> None:
    done = subprocess.run(
        [ffmpeg, '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', str(fps), '-c:v', 'png', '-i', '-',
         *map(str, arguments)],
        input=frames, capture_output=True,
    )
    if done.returncode:
        raise RuntimeError(f'ffmpeg could not encode the {format}: '
                           f'{done.stderr.decode(errors="replace").strip()}')
