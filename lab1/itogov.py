import sys
import math
import numpy as np
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QDoubleSpinBox, QSpinBox, QLabel,
    QPushButton, QGridLayout
)
from PySide6.QtGui import (
    QPainter, QPen, QColor, QFontMetrics, QBrush, QPolygonF
)

try:
    import functions
except ImportError:
    print("Ошибка: Файл functions.py не найден!")
    sys.exit(1)


class Settings:
    WINDOW_TITLE = "3D Stacked Histogram - 9 Functions Lab"
    WINDOW_SIZE = (1200, 900)
    PLOT_MIN_SIZE = (700, 500)
    MARGIN_LEFT = 80
    MARGIN_RIGHT = 100
    MARGIN_BOTTOM = 180  # Чуть увеличила для легенды
    MARGIN_TOP = 60
    BAR_DEPTH = 10
    BAR_DEPTH_Y = 8
    GRID_COLOR = QColor(230, 230, 230)
    AXIS_COLOR = QColor(0, 0, 0)

    # Палитра расширена до 3 оттенков для каждой из 9 функций
    FUNC_PALETTE = {
        1: [QColor("#82AFD2"), QColor("#5078A0"), QColor("#32506E")],
        2: [QColor("#96C8AA"), QColor("#649678"), QColor("#3C5A46")],
        3: [QColor("#DCAAA0"), QColor("#AA786E"), QColor("#784B41")],
        4: [QColor("#C8A0DC"), QColor("#966EB4"), QColor("#643C82")],
        5: [QColor("#FFC864"), QColor("#C89632"), QColor("#8C6414")],
        6: [QColor("#64C8FF"), QColor("#3296C8"), QColor("#14648C")],
        7: [QColor("#B4B4B4"), QColor("#787878"), QColor("#464646")],
        8: [QColor("#96FF96"), QColor("#64C864"), QColor("#328C32")],
        9: [QColor("#FF96FF"), QColor("#C864C8"), QColor("#8C328C")]
    }


class PlotWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(*Settings.PLOT_MIN_SIZE)
        self.x_min, self.x_max = -5, 5
        self.y_min, self.y_max = -10, 10
        self.n_t = 20
        self.active_funcs = []

    def setParams(self, x_min, x_max, n_t, selected_configs):
        self.x_min, self.x_max = x_min, x_max
        self.n_t = max(2, n_t)
        self.active_funcs = []

        if not selected_configs:
            self.y_min, self.y_max = -10, 10
            self.update()
            return

        all_y_pos = np.zeros(self.n_t)
        all_y_neg = np.zeros(self.n_t)

        # Словарь для подсчета количества повторов каждой функции
        func_counts = {}

        for f_id, c_idx in selected_configs:
            x, y, label = functions.get_function_data(f_id, x_min, x_max, self.n_t)
            y_clean = np.nan_to_num(y, nan=0.0)

            # Увеличиваем счетчик для данной функции
            if f_id not in func_counts:
                func_counts[f_id] = 0
            func_counts[f_id] += 1
            current_count = func_counts[f_id]

            # Берем цвет из расширенной палитры (индекс 0, 1 или 2)
            palette = Settings.FUNC_PALETTE[f_id]
            color = palette[c_idx % len(palette)]

            # Создаем метку с номером повтора
            if current_count > 1:
                display_label = f"{label}"
            else:
                display_label = label

            self.active_funcs.append({
                'func_id': f_id,
                'repeat_num': current_count,  # Сохраняем номер повтора
                'label': display_label,  # Полная метка для отображения
                'original_label': label,  # Исходная метка функции
                'y': y_clean,
                'color': color
            })

            for j in range(self.n_t):
                if y_clean[j] > 0:
                    all_y_pos[j] += y_clean[j]
                else:
                    all_y_neg[j] += y_clean[j]

        self.y_min = min(np.min(all_y_neg), 0.0)
        self.y_max = max(np.max(all_y_pos), 0.0)
        if math.isclose(self.y_min, self.y_max):
            self.y_min -= 1
            self.y_max += 1
        self.update()

    def to_pixel_x(self, x, w, step_x):
        w_real = (self.x_max - self.x_min) + 2 * step_x
        return Settings.MARGIN_LEFT + ((w - Settings.MARGIN_LEFT - Settings.MARGIN_RIGHT) / w_real) * (
                x - self.x_min + step_x)

    def to_pixel_y(self, y, h, step_y):
        h_real = (self.y_max - self.y_min) + 2 * step_y
        return h - Settings.MARGIN_BOTTOM - ((h - Settings.MARGIN_TOP - Settings.MARGIN_BOTTOM) / h_real) * (
                y - self.y_min + step_y)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        step_x = (self.x_max - self.x_min) / (self.n_t - 1)
        step_y_actual = (self.y_max - self.y_min) / (self.n_t - 1)

        p.fillRect(self.rect(), Qt.white)
        self.draw_grid(p, w, h, step_x)
        self.draw_axes(p, w, h, step_x, step_y_actual)
        if self.active_funcs:
            self.draw_stacked_histogram(p, w, h, step_x, step_y_actual)
            self.draw_legend(p, w, h)
        self.draw_border(p, w, h)

    def draw_grid(self, p, w, h, step_x):
        p.setPen(QPen(Settings.GRID_COLOR, 1, Qt.DashLine))
        label_step = max(1, self.n_t // 10)
        for i in range(self.n_t):
            px = self.to_pixel_x(self.x_min + i * step_x, w, step_x)
            p.drawLine(px, Settings.MARGIN_TOP, px, h - Settings.MARGIN_BOTTOM)
            if i % label_step == 0 or i == self.n_t - 1:
                p.setPen(Qt.black)
                val = self.x_max if i == self.n_t - 1 else self.x_min + i * step_x
                p.drawText(px - 15, h - Settings.MARGIN_BOTTOM + 20, f"{val:.1f}")
                p.setPen(QPen(Settings.GRID_COLOR, 1, Qt.DashLine))

        grid_steps_y = 10
        step_y_grid = (self.y_max - self.y_min) / grid_steps_y
        for i in range(grid_steps_y + 1):
            y_val = self.y_min + i * step_y_grid
            py = self.to_pixel_y(y_val, h, (self.y_max - self.y_min) / (self.n_t - 1))
            p.setPen(QPen(Settings.GRID_COLOR, 1, Qt.DashLine))
            p.drawLine(Settings.MARGIN_LEFT, py, w - Settings.MARGIN_RIGHT, py)
            p.setPen(Qt.black)
            p.drawText(w - Settings.MARGIN_RIGHT + 15, py + 5, f"{y_val:.1f}")

    def draw_axes(self, p, w, h, step_x, step_y):
        p.setPen(QPen(Settings.AXIS_COLOR, 2))
        py0 = self.to_pixel_y(0, h, step_y)
        if Settings.MARGIN_TOP <= py0 <= h - Settings.MARGIN_BOTTOM:
            p.drawLine(Settings.MARGIN_LEFT, py0, w - Settings.MARGIN_RIGHT, py0)
        px0 = self.to_pixel_x(0, w, step_x)
        if Settings.MARGIN_LEFT <= px0 <= w - Settings.MARGIN_RIGHT:
            p.drawLine(px0, Settings.MARGIN_TOP, px0, h - Settings.MARGIN_BOTTOM)

    def draw_3d_box(self, p, x, y, w, h, color):
        if h < 0.1 or w < 0.1: return
        dx, dy = Settings.BAR_DEPTH, Settings.BAR_DEPTH_Y
        p.setPen(QPen(Qt.black, 0.5 if self.n_t > 50 else 0.8))

        p.setBrush(color.darker(115))
        p.drawPolygon(QPolygonF(
            [QPointF(x + w, y), QPointF(x + w + dx, y - dy), QPointF(x + w + dx, y + h - dy), QPointF(x + w, y + h)]))
        p.setBrush(color.lighter(125))
        p.drawPolygon(
            QPolygonF([QPointF(x, y), QPointF(x + dx, y - dy), QPointF(x + w + dx, y - dy), QPointF(x + w, y)]))
        p.setBrush(color)
        p.drawRect(QRectF(x, y, w, h))

    def draw_stacked_histogram(self, p, w, h, step_x, step_y):
        plot_w_pix = w - Settings.MARGIN_LEFT - Settings.MARGIN_RIGHT
        bar_w = (plot_w_pix / ((self.x_max - self.x_min) + 2 * step_x)) * step_x * 0.8
        for i in range(self.n_t):
            px = self.to_pixel_x(self.x_min + i * step_x, w, step_x)
            pos, neg, p_acc, n_acc = [], [], 0.0, 0.0
            for f in self.active_funcs:
                val = f['y'][i]
                if val > 0:
                    pos.append((p_acc, val, f['color']));
                    p_acc += val
                elif val < 0:
                    neg.append((n_acc, val, f['color']));
                    n_acc += val
            for s, v, c in reversed(neg):
                self.draw_3d_box(p, px - bar_w / 2, self.to_pixel_y(s, h, step_y), bar_w,
                                 abs(self.to_pixel_y(s + v, h, step_y) - self.to_pixel_y(s, h, step_y)), c)
            for s, v, c in pos:
                self.draw_3d_box(p, px - bar_w / 2, self.to_pixel_y(s + v, h, step_y), bar_w,
                                 abs(self.to_pixel_y(s + v, h, step_y) - self.to_pixel_y(s, h, step_y)), c)

    def draw_legend(self, p, w, h):
        cx, cy = Settings.MARGIN_LEFT, h - 130
        metrics = QFontMetrics(p.font())

        # Показываем все элементы, включая повторы
        for f in self.active_funcs:
            p.setBrush(f['color'])
            p.setPen(Qt.black)
            p.drawRect(cx, cy, 12, 12)
            p.drawText(cx + 18, cy + 10, f['label'])  # Используем полную метку с номером повтора
            cx += metrics.horizontalAdvance(f['label']) + 40

            if cx > w - 150:  # Перенос на новую строку
                cx = Settings.MARGIN_LEFT
                cy += 25

    def draw_border(self, p, w, h):
        p.setPen(QPen(Qt.black, 2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(Settings.MARGIN_LEFT, Settings.MARGIN_TOP, w - Settings.MARGIN_LEFT - Settings.MARGIN_RIGHT,
                   h - Settings.MARGIN_TOP - Settings.MARGIN_BOTTOM)


class ControlPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        main_layout = QVBoxLayout(self)

        top_layout = QHBoxLayout()
        self.xn = QDoubleSpinBox()
        self.xn.setRange(-50, 50)
        self.xn.setValue(-5.0)
        self.xm = QDoubleSpinBox()
        self.xm.setRange(-50, 50)
        self.xm.setValue(5.0)
        self.pts = QSpinBox()
        self.pts.setRange(2, 100)
        self.pts.setValue(20)
        top_layout.addWidget(QLabel("X от:"))
        top_layout.addWidget(self.xn)
        top_layout.addWidget(QLabel("до:"))
        top_layout.addWidget(self.xm)
        top_layout.addWidget(QLabel("Точек:"))
        top_layout.addWidget(self.pts)
        main_layout.addLayout(top_layout)

        self.grid = QGridLayout()
        self.spins = []
        for i in range(9):
            spin = QSpinBox()
            spin.setRange(0, 3)  # ИЗМЕНЕНО: теперь до 3 повторений
            self.spins.append(spin)
            row, col = divmod(i, 3)
            self.grid.addWidget(QLabel(f"F{i + 1}:"), row, col * 2)
            self.grid.addWidget(spin, row, col * 2 + 1)
        main_layout.addLayout(self.grid)

        self.btn = QPushButton("Построить график")
        main_layout.addWidget(self.btn)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(Settings.WINDOW_TITLE)
        self.resize(*Settings.WINDOW_SIZE)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        self.pw = PlotWidget()
        self.cp = ControlPanel()
        layout.addWidget(self.pw)
        layout.addWidget(self.cp)
        self.cp.btn.clicked.connect(self.apply)
        self.apply()

    def apply(self):
        configs = []
        for i, spin in enumerate(self.cp.spins, 1):
            for c in range(spin.value()):
                configs.append((i, c))
        self.pw.setParams(self.cp.xn.value(), self.cp.xm.value(), self.cp.pts.value(), configs)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = MainWindow()
    w.show()
    sys.exit(app.exec())