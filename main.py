from pathlib import Path
import random
import sys

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QSize, QTimer, Qt
from PySide6.QtGui import (
    QCloseEvent,
    QContextMenuEvent,
    QGuiApplication,
    QMouseEvent,
    QMoveEvent,
    QPixmap,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMenu,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from animation_player import FrameAnimationPlayer
from notifications import DEFAULT_NOTIFICATION_DURATION_MS, NotificationManager

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
MAX_DISPLAY_SIZE = QSize(220, 220)
SCREEN_MARGIN = 40
BLINK_MIN_INTERVAL_MS = 4000
BLINK_MAX_INTERVAL_MS = 7000
WATER_REMINDER_MESSAGE = "Babe, don't forget to drink water! 💧"
WATER_REMINDER_DURATION_MS = 6000

ANIMATION_SPECS: tuple[tuple[str, Path, float, bool], ...] = (
    ("enter", ASSETS_DIR / "mochi_enter_frames", 24.0, False),
    ("blinking", ASSETS_DIR / "mochi_blinking_frames", 24.0, False),
    ("looking_around", ASSETS_DIR / "mochi_looking_around_frames", 24.0, False),
    ("hopping", ASSETS_DIR / "mochi_hopping_frames", 24.0, False),
    ("greeting", ASSETS_DIR / "mochi_greeting_frames", 24.0, False),
    ("water_reminder", ASSETS_DIR / "water_reminder_frames", 24.0, False),
    ("exit", ASSETS_DIR / "mochi_exit_frames", 24.0, False),
)
STARTUP_SEQUENCE: tuple[str, ...] = (
    "enter",
    "looking_around",
    "hopping",
    "greeting",
)


class MochiWindow(QWidget):
    """Frameless, transparent, always-on-top desktop window displaying Mochi."""

    def __init__(self) -> None:
        super().__init__()
        self._drag_offset: QPoint | None = None
        self._press_global_pos: QPoint | None = None
        self._was_dragged: bool = False
        self._ignore_next_release: bool = False
        self._startup_index: int = 0
        self._startup_active: bool = True
        self._entrance_started: bool = False
        self._is_entering: bool = True
        self._is_exiting: bool = False
        self._exit_ready: bool = False
        self._target_pos: QPoint | None = None

        self._player = FrameAnimationPlayer(self)
        self._notifications = NotificationManager(anchor=self, parent=self)
        self._notifications.animation_requested.connect(
            self._on_notification_animation_requested
        )
        self._blink_timer = QTimer(self)
        self._blink_timer.setSingleShot(True)
        self._blink_timer.timeout.connect(self._play_idle_blink)
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.timeout.connect(self._on_single_click)
        self._entrance_move = QPropertyAnimation(self, b"pos", self)
        self._entrance_move.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._setup_window()
        self._setup_sprite()
        self._load_animations()
        self._place_on_screen()

    def _setup_window(self) -> None:
        self.setWindowTitle("Mochi")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def _setup_sprite(self) -> None:
        self._sprite_label = QLabel(self)
        self._sprite_label.setStyleSheet("background: transparent; border: none;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._sprite_label)

    def _load_animations(self) -> None:
        screen = self.screen() or QGuiApplication.primaryScreen()
        dpr = screen.devicePixelRatio() if screen is not None else self.devicePixelRatioF()

        for name, folder, fps, loop in ANIMATION_SPECS:
            self._player.load_animation(
                name=name,
                folder=folder,
                max_display_size=MAX_DISPLAY_SIZE,
                device_pixel_ratio=dpr,
                fps=fps,
                loop=loop,
            )

        first_frame = self._player.get_clip("enter").frames[0]
        display_size = first_frame.deviceIndependentSize().toSize()
        self._sprite_label.setFixedSize(display_size)
        self.setFixedSize(display_size)

        self._player.frame_changed.connect(self._on_frame_changed)
        self._player.animation_finished.connect(self._on_animation_finished)

    def _on_frame_changed(self, pixmap: QPixmap) -> None:
        self._sprite_label.setPixmap(pixmap)

    def _on_animation_finished(self, name: str) -> None:
        if self._is_exiting:
            if name == "exit":
                self._finalize_exit()
            return

        if name == "enter":
            self._is_entering = False
            if (
                self._entrance_move.state() == QPropertyAnimation.State.Running
            ):
                self._entrance_move.stop()
            if self._target_pos is not None:
                self.move(self._target_pos)

        if (
            self._startup_active
            and name == STARTUP_SEQUENCE[self._startup_index]
        ):
            self._startup_index += 1
            if self._startup_index < len(STARTUP_SEQUENCE):
                next_name = STARTUP_SEQUENCE[self._startup_index]
                self._player.switch(next_name, loop=False)
            else:
                self._startup_active = False
                self._enter_idle_state()
            return

        if name in ("blinking", "greeting", "hopping", "water_reminder"):
            self._enter_idle_state()

    def _enter_idle_state(self) -> None:
        if self._is_exiting:
            return
        self._blink_timer.stop()
        self._player.stop()
        rest_frame = self._player.get_clip("blinking").frames[0]
        self._sprite_label.setPixmap(rest_frame)
        delay_ms = random.randint(BLINK_MIN_INTERVAL_MS, BLINK_MAX_INTERVAL_MS)
        self._blink_timer.start(delay_ms)

    def _play_idle_blink(self) -> None:
        self._blink_timer.stop()
        if self._startup_active or self._is_entering or self._is_exiting:
            return
        self._player.switch("blinking", loop=False)

    def _trigger_interaction(self, animation_name: str) -> None:
        if self._is_entering or self._is_exiting:
            return
        self._startup_active = False
        self._blink_timer.stop()
        self._player.switch(animation_name, loop=False)

    def _on_notification_animation_requested(self, animation_name: str) -> None:
        self._trigger_interaction(animation_name)

    def notify(
        self,
        message: str,
        duration_ms: int = DEFAULT_NOTIFICATION_DURATION_MS,
        animation_name: str | None = None,
    ) -> None:
        """Display a notification bubble near Mochi with an optional animation."""
        if self._is_entering or self._is_exiting:
            return
        self._notifications.notify(
            message=message,
            duration_ms=duration_ms,
            animation_name=animation_name,
        )

    def trigger_sample_notification(self) -> None:
        """Development-only trigger to test a sample notification bubble."""
        self.notify("Hello! This is a sample Mochi notification.")

    def trigger_water_reminder(self) -> None:
        """Manual test trigger for Mochi's water reminder notification and animation."""
        self.notify(
            message=WATER_REMINDER_MESSAGE,
            duration_ms=WATER_REMINDER_DURATION_MS,
            animation_name="water_reminder",
        )

    def _on_single_click(self) -> None:
        self._trigger_interaction("greeting")

    def _create_context_menu(self) -> QMenu:
        menu = QMenu(self)
        sample_action = menu.addAction("Test Notification (Dev)")
        sample_action.triggered.connect(self.trigger_sample_notification)
        water_action = menu.addAction("Drink Water Reminder")
        water_action.triggered.connect(self.trigger_water_reminder)
        menu.addSeparator()
        exit_action = menu.addAction("Exit")
        exit_action.triggered.connect(self._request_exit)
        return menu

    def _confirm_exit(self) -> bool:
        reply = QMessageBox.question(
            self,
            "Exit Mochi",
            "Are you sure you want Mochi to leave?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return reply == QMessageBox.StandardButton.Yes

    def _request_exit(self) -> None:
        if self._is_entering or self._is_exiting:
            return
        if self._confirm_exit():
            self._start_exit_sequence()

    def _start_exit_sequence(self) -> None:
        self._is_exiting = True
        self._exit_ready = False
        self._startup_active = False
        self._click_timer.stop()
        self._blink_timer.stop()
        self._notifications.hide()
        self._player.switch("exit", loop=False)

    def _finalize_exit(self) -> None:
        self._exit_ready = True
        self.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._entrance_started:
            self._entrance_started = True
            self._start_entrance()

    def moveEvent(self, event: QMoveEvent) -> None:
        super().moveEvent(event)
        self._notifications.update_position()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._is_exiting and not self._exit_ready:
            event.ignore()
            return
        self._click_timer.stop()
        self._entrance_move.stop()
        self._blink_timer.stop()
        self._notifications.hide()
        self._player.stop()
        super().closeEvent(event)

    def _place_on_screen(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        target_x = max(
            available.left(),
            available.right() - self.width() - SCREEN_MARGIN,
        )
        target_y = max(
            available.top(),
            available.bottom() - self.height() - SCREEN_MARGIN,
        )
        self._target_pos = QPoint(target_x, target_y)

        start_x = available.left() - self.width()
        self.move(start_x, target_y)

    def _start_entrance(self) -> None:
        self._startup_index = 0
        self._startup_active = True
        self._is_entering = True

        enter_clip = self._player.get_clip("enter")
        self._player.play("enter", loop=False)

        if self._target_pos is None:
            return

        duration_ms = len(enter_clip.frames) * enter_clip.frame_interval_ms
        self._entrance_move.stop()
        self._entrance_move.setStartValue(self.pos())
        self._entrance_move.setEndValue(self._target_pos)
        self._entrance_move.setDuration(duration_ms)
        self._entrance_move.start()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._is_entering or self._is_exiting:
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            global_pos = event.globalPosition().toPoint()
            self._press_global_pos = global_pos
            self._drag_offset = global_pos - self.frameGeometry().topLeft()
            self._was_dragged = False
            event.accept()
            return
        self._click_timer.stop()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._is_entering or self._is_exiting:
            event.accept()
            return
        if (
            event.buttons() & Qt.MouseButton.LeftButton
            and self._drag_offset is not None
        ):
            global_pos = event.globalPosition().toPoint()
            if not self._was_dragged and self._press_global_pos is not None:
                distance = (global_pos - self._press_global_pos).manhattanLength()
                if distance < QApplication.startDragDistance():
                    event.accept()
                    return
                self._was_dragged = True
                self._click_timer.stop()
            self.move(global_pos - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._is_entering or self._is_exiting:
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            was_dragged = self._was_dragged
            self._drag_offset = None
            self._press_global_pos = None
            self._was_dragged = False

            if self._ignore_next_release:
                self._ignore_next_release = False
                event.accept()
                return

            if not was_dragged:
                self._click_timer.start(QApplication.doubleClickInterval())

            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if self._is_entering or self._is_exiting:
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._click_timer.stop()
            self._ignore_next_release = True
            self._drag_offset = None
            self._press_global_pos = None
            self._was_dragged = False
            self._trigger_interaction("hopping")
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        if self._is_entering or self._is_exiting:
            event.accept()
            return
        self._click_timer.stop()
        menu = self._create_context_menu()
        menu.exec(event.globalPos())
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    window = MochiWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

