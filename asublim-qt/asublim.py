#!/usr/bin/env python3
# 
# Qt port that works on Wayland via XWayland (tested on Fedora + GNOME) without using libxosd etc.
# Should work on XServer aswell
#
import argparse
import os
import random
import signal
import sys

os.environ["QT_QPA_PLATFORM"] = "xcb"

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QApplication, QWidget


class Overlay(QWidget):
    def __init__(self, screen, font, color):
        super().__init__()
        self.font_, self.color = font, color
        self.word, self.pos_ = "", QPoint()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
            | Qt.X11BypassWindowManagerHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setGeometry(screen.geometry())
        self.show()

    def flash(self, word, width, height):
        metrics = QFontMetrics(self.font_)
        max_x = max(0, (width or self.width()) - metrics.horizontalAdvance(word) - 3)
        max_y = max(0, (height or self.height()) - metrics.height() - 3)
        self.word = word
        self.pos_ = QPoint(random.randint(0, max_x),
                           random.randint(0, max_y) + metrics.ascent())
        self.update()

    def clear(self):
        self.word = ""
        self.update()

    def paintEvent(self, _):
        if not self.word:
            return
        p = QPainter(self)
        p.setFont(self.font_)
        p.setPen(QColor("black"))  
        p.drawText(self.pos_ + QPoint(3, 3), self.word)
        p.setPen(self.color)
        p.drawText(self.pos_, self.word)


def delay_ms(low, high):
    low, high = sorted((low, high))
    return max(1, round(random.randint(low, high) / 1000))


#values in microseconds
def main():
    ap = argparse.ArgumentParser(description="sublimes")
    ap.add_argument("-c", "--color", "--colour", default="LawnGreen")
    ap.add_argument("-f", "--font", default="Monospace 24", help='"family size"')
    ap.add_argument("-F", "--file", help="def stdin")

    ap.add_argument("-S", "--delayShowMax", type=int, default=100000)
    ap.add_argument("-s", "--delayShowMin", type=int, default=10000)
    ap.add_argument("-D", "--delayWordMax", type=int, default=50000)
    ap.add_argument("-d", "--delayWordMin", type=int, default=10000)

    ap.add_argument("-m", "--delayPhraseMin", type=int)
    ap.add_argument("-M", "--delayPhraseMax", type=int)
    ap.add_argument("-w", "--screen-width", type=int, default=0)
    ap.add_argument("-y", "--screen-height", type=int, default=0)
    ap.add_argument("-t", "--timeout", type=int, help="not using")
    a = ap.parse_args()

    if a.file:
        stream = open(a.file, encoding="utf-8", errors="replace")
    else:
        stream = sys.stdin
        stream.reconfigure(encoding="utf-8", errors="replace")

    words = ((w, i == len(parts) - 1)
             for parts in (line.split() for line in stream)
             for i, w in enumerate(parts))
    phrase_min = a.delayWordMin if a.delayPhraseMin is None else a.delayPhraseMin
    phrase_max = a.delayWordMax if a.delayPhraseMax is None else a.delayPhraseMax

    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv[:1])

    name, _, size = a.font.rpartition(" ")
    if not (name and size.isdigit()):
        name, size = a.font, "24"
    font = QFont(name, int(size))
    color = QColor(a.color.lower())
    if not color.isValid():
        ap.error(f"unk color: {a.color}")

    overlays = [Overlay(s, font, color) for s in app.screens()]

    def show_next():
        item = next(words, None)
        if item is None:
            app.quit()
            return
        word, last = item
        overlay = random.choice(overlays)
        overlay.flash(word, a.screen_width, a.screen_height)
        QTimer.singleShot(delay_ms(a.delayShowMin, a.delayShowMax),
                          lambda: hide(overlay, last))

    def hide(overlay, last):
        overlay.clear()
        low, high = ((phrase_min, phrase_max) if last
                     else (a.delayWordMin, a.delayWordMax))
        QTimer.singleShot(delay_ms(low, high), show_next)

    QTimer.singleShot(200, show_next)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()