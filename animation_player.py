from dataclasses import dataclass
from pathlib import Path
import re

from PySide6.QtCore import QObject, QSize, QTimer, Qt, Signal
from PySide6.QtGui import QPixmap


def _natural_sort_key(path: Path) -> list[int | str]:
    """Return a sort key that orders embedded frame numbers numerically."""
    parts = re.split(r"(\d+)", path.name)
    return [int(part) if part.isdigit() else part.lower() for part in parts]


def load_png_frames(
    folder: Path,
    max_display_size: QSize,
    device_pixel_ratio: float = 1.0,
) -> list[QPixmap]:
    """Load all PNG files in a folder and scale them with aspect ratio preserved."""
    if not folder.is_dir():
        raise FileNotFoundError(f"Animation folder not found: {folder}")

    frame_paths = sorted(
        (
            path
            for path in folder.iterdir()
            if path.is_file() and path.suffix.lower() == ".png"
        ),
        key=_natural_sort_key,
    )
    if not frame_paths:
        raise ValueError(f"No PNG frames found in folder: {folder}")

    target_pixel_size = QSize(
        round(max_display_size.width() * device_pixel_ratio),
        round(max_display_size.height() * device_pixel_ratio),
    )

    frames: list[QPixmap] = []
    for path in frame_paths:
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            raise ValueError(f"Could not load animation frame: {path}")

        scaled = pixmap.scaled(
            target_pixel_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        scaled.setDevicePixelRatio(device_pixel_ratio)
        frames.append(scaled)

    return frames


@dataclass(frozen=True)
class AnimationClip:
    """Loaded sequence of PNG frames with per-animation timing metadata."""

    name: str
    frames: tuple[QPixmap, ...]
    fps: float = 24.0
    loop: bool = True

    def __post_init__(self) -> None:
        if not self.frames:
            raise ValueError(f"Animation '{self.name}' must contain at least one frame")
        if self.fps <= 0:
            raise ValueError(f"FPS must be positive for animation '{self.name}'")

    @property
    def frame_interval_ms(self) -> int:
        return max(1, round(1000.0 / self.fps))


class FrameAnimationPlayer(QObject):
    """Reusable single-timer player for sequential PNG frame animations."""

    frame_changed = Signal(QPixmap)
    animation_started = Signal(str)
    animation_stopped = Signal(str)
    animation_finished = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._clips: dict[str, AnimationClip] = {}
        self._current_name: str | None = None
        self._current_index: int = 0
        self._is_looping: bool = True
        self._is_playing: bool = False

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._advance_frame)

    @property
    def current_animation(self) -> str | None:
        return self._current_name

    @property
    def current_frame_index(self) -> int:
        return self._current_index

    @property
    def is_playing(self) -> bool:
        return self._is_playing

    @property
    def registered_animations(self) -> tuple[str, ...]:
        return tuple(self._clips.keys())

    def get_clip(self, name: str) -> AnimationClip:
        if name not in self._clips:
            raise KeyError(f"Animation '{name}' is not registered")
        return self._clips[name]

    def register_clip(self, clip: AnimationClip) -> None:
        self._clips[clip.name] = clip

    def load_animation(
        self,
        name: str,
        folder: Path,
        max_display_size: QSize,
        device_pixel_ratio: float = 1.0,
        fps: float = 24.0,
        loop: bool = True,
    ) -> AnimationClip:
        """Load PNG frames from a folder and register them as an AnimationClip."""
        frames = load_png_frames(
            folder=folder,
            max_display_size=max_display_size,
            device_pixel_ratio=device_pixel_ratio,
        )
        clip = AnimationClip(
            name=name,
            frames=tuple(frames),
            fps=fps,
            loop=loop,
        )
        self.register_clip(clip)
        return clip

    def play(self, name: str, loop: bool | None = None) -> None:
        """Start playing a registered animation from frame 0."""
        clip = self.get_clip(name)

        # Always stop the single timer first so switches never create overlapping timers.
        self._timer.stop()

        self._current_name = name
        self._current_index = 0
        self._is_looping = clip.loop if loop is None else loop
        self._is_playing = True

        self.animation_started.emit(name)
        self.frame_changed.emit(clip.frames[0])

        if len(clip.frames) > 1 or self._is_looping:
            self._timer.start(clip.frame_interval_ms)
        else:
            self._is_playing = False
            self.animation_finished.emit(name)

    def switch(self, name: str, loop: bool | None = None) -> None:
        """Switch cleanly from the active animation to another animation."""
        self.play(name, loop=loop)

    def stop(self) -> None:
        """Stop playback immediately."""
        self._timer.stop()
        if self._is_playing and self._current_name is not None:
            stopped_name = self._current_name
            self._is_playing = False
            self.animation_stopped.emit(stopped_name)
        else:
            self._is_playing = False

    def _advance_frame(self) -> None:
        if not self._is_playing or self._current_name is None:
            self._timer.stop()
            return

        clip = self._clips[self._current_name]
        next_index = self._current_index + 1

        if next_index >= len(clip.frames):
            if self._is_looping:
                next_index = 0
            else:
                finished_name = self._current_name
                self._timer.stop()
                self._is_playing = False
                self.animation_finished.emit(finished_name)
                return

        self._current_index = next_index
        self.frame_changed.emit(clip.frames[self._current_index])

