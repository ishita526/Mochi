from PySide6.QtCore import QObject, QRect, QTimer, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

DEFAULT_NOTIFICATION_DURATION_MS = 4000
BUBBLE_MAX_WIDTH = 240
BUBBLE_MARGIN_PX = 8


class NotificationBubble(QWidget):
    """Frameless, always-on-top speech bubble positioned near Mochi."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self._label = QLabel(self)
        self._label.setWordWrap(True)
        self._label.setMaximumWidth(BUBBLE_MAX_WIDTH)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setStyleSheet(
            "QLabel {"
            "  background-color: rgba(255, 255, 255, 245);"
            "  color: #2b2b36;"
            "  border: 1px solid #d5d7e3;"
            "  border-radius: 12px;"
            "  padding: 8px 12px;"
            "  font-size: 12px;"
            "}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)

    @property
    def message(self) -> str:
        return self._label.text()

    def set_message(self, message: str) -> None:
        self._label.setText(message)
        self._label.adjustSize()
        if self.layout() is not None:
            self.layout().activate()
        self.adjustSize()

    def position_near(self, anchor_rect: QRect) -> None:
        """Place the bubble above Mochi (or below if near the top edge)."""
        screen = (
            QGuiApplication.screenAt(anchor_rect.center())
            or QGuiApplication.primaryScreen()
        )
        x = anchor_rect.center().x() - self.width() // 2
        y = anchor_rect.top() - self.height() - BUBBLE_MARGIN_PX

        if screen is not None:
            available = screen.availableGeometry()
            min_x = available.left() + BUBBLE_MARGIN_PX
            max_x = max(min_x, available.right() - self.width() - BUBBLE_MARGIN_PX)
            x = max(min_x, min(x, max_x))

            if y < available.top() + BUBBLE_MARGIN_PX:
                y = anchor_rect.bottom() + BUBBLE_MARGIN_PX

            min_y = available.top() + BUBBLE_MARGIN_PX
            max_y = max(min_y, available.bottom() - self.height() - BUBBLE_MARGIN_PX)
            y = max(min_y, min(y, max_y))

        self.move(x, y)


class NotificationManager(QObject):
    """Manages a single visible notification bubble and optional animation triggers."""

    animation_requested = Signal(str)

    def __init__(self, anchor: QWidget, parent: QObject | None = None) -> None:
        super().__init__(parent or anchor)
        self._anchor = anchor
        self._bubble = NotificationBubble()
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    @property
    def bubble(self) -> NotificationBubble:
        return self._bubble

    @property
    def is_visible(self) -> bool:
        return self._bubble.isVisible()

    @property
    def current_message(self) -> str:
        return self._bubble.message if self._bubble.isVisible() else ""

    def notify(
        self,
        message: str,
        duration_ms: int = DEFAULT_NOTIFICATION_DURATION_MS,
        animation_name: str | None = None,
    ) -> None:
        """Show a notification near Mochi, replacing any active notification."""
        self._hide_timer.stop()

        self._bubble.set_message(message)
        self._bubble.position_near(self._anchor.frameGeometry())
        self._bubble.show()
        self._bubble.raise_()

        if duration_ms > 0:
            self._hide_timer.start(duration_ms)

        if animation_name is not None:
            self.animation_requested.emit(animation_name)

    def update_position(self) -> None:
        """Keep a visible notification aligned relative to Mochi."""
        if self._bubble.isVisible():
            self._bubble.position_near(self._anchor.frameGeometry())

    def hide(self) -> None:
        """Hide the active notification and stop its auto-hide timer."""
        self._hide_timer.stop()
        self._bubble.hide()

