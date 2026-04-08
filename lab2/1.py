import sys
import math
import numpy as np
from PySide6.QtCore import Qt, QPointF
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QDoubleSpinBox, QSpinBox, QLabel,
    QPushButton, QGroupBox, QGridLayout, QCheckBox
)
from PySide6.QtGui import QPainter, QPen, QColor


class TransformEngine:
    """Матричная математика для трансформаций 4x4"""

    @staticmethod
    def translate(dx, dy, dz):
        return np.array([
            [1, 0, 0, dx],
            [0, 1, 0, dy],
            [0, 0, 1, dz],
            [0, 0, 0, 1]
        ])

    @staticmethod
    def scale(sx, sy, sz):
        return np.array([[sx, 0, 0, 0], [0, sy, 0, 0], [0, 0, sz, 0], [0, 0, 0, 1]])

    @staticmethod
    def rotate_x(angle):
        r = math.radians(angle)
        return np.array([
            [1, 0, 0, 0],
            [0, math.cos(r), -math.sin(r), 0],
            [0, math.sin(r), math.cos(r), 0],
            [0, 0, 0, 1]
        ])

    @staticmethod
    def rotate_y(angle):
        r = math.radians(angle)
        return np.array([
            [math.cos(r), 0, math.sin(r), 0],
            [0, 1, 0, 0],
            [-math.sin(r), 0, math.cos(r), 0],
            [0, 0, 0, 1]
        ])

    @staticmethod
    def rotate_z(angle):
        r = math.radians(angle)
        return np.array([
            [math.cos(r), -math.sin(r), 0, 0],
            [math.sin(r), math.cos(r), 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ])

    @staticmethod
    def reflect_x():
        """Матрица отражения по оси X"""
        mtx = np.eye(4)
        mtx[0, 0] = -1
        return mtx


class LetterModel:
    def __init__(self, char):
        self.vertices = []
        self.edges = []
        if char == 'С':
            self._build_c()
        else:
            self._build_o()

    def _build_c(self):
        v = [[1, 1, 0], [0, 1, 0], [0, 0, 0], [1, 0, 0], [1, 0.2, 0], [0.2, 0.2, 0], [0.2, 0.8, 0], [1, 0.8, 0]]
        for p in v: self.vertices.append(np.array([p[0] - 0.5, p[1] - 0.5, -0.5, 1]))
        for p in v: self.vertices.append(np.array([p[0] - 0.5, p[1] - 0.5, 0.5, 1]))
        base = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 0)]
        self.edges = base + [(i + 8, j + 8) for i, j in base] + [(i, i + 8) for i in range(8)]

    def _build_o(self):
        v = [[1, 1, 0], [0, 1, 0], [0, 0, 0], [1, 0, 0], [0.8, 0.8, 0], [0.2, 0.8, 0], [0.2, 0.2, 0], [0.8, 0.2, 0]]
        for p in v: self.vertices.append(np.array([p[0] - 0.5, p[1] - 0.5, -0.5, 1]))
        for p in v: self.vertices.append(np.array([p[0] - 0.5, p[1] - 0.5, 0.5, 1]))
        base = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4)]
        self.edges = base + [(i + 8, j + 8) for i, j in base] + [(i, i + 8) for i in range(8)]


class Viewport3D(QWidget):
    def __init__(self):
        super().__init__()
        self.models = {'С': LetterModel('С'), 'О': LetterModel('О')}
        self.obj_params = {
            'С': {'pos': [-150, 0, 0], 'rot': [20, -20, 0], 'size': [100, 150, 50], 'reflected': False},
            'О': {'pos': [150, 0, 0], 'rot': [20, 20, 0], 'size': [100, 150, 50], 'reflected': False}
        }
        self.cam_pos = [0, 0, 600]  # Z - дистанция
        self.cam_rot = [0, 0, 0]
        self.perspective_k = 1000
        self.auto_scale_enabled = False

    def translate_camera(self, axis, val):
        idx = {'x': 0, 'y': 1, 'z': 2}[axis]
        self.cam_pos[idx] += val
        self.update()

    def rotate_camera(self, axis, val):
        idx = {'x': 0, 'y': 1, 'z': 2}[axis]
        self.cam_rot[idx] += val
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), Qt.black)

        # Матрица камеры
        cam_mtx = TransformEngine.rotate_x(-self.cam_rot[0]) @ \
                  TransformEngine.rotate_y(-self.cam_rot[1]) @ \
                  TransformEngine.translate(-self.cam_pos[0], -self.cam_pos[1], -self.cam_pos[2])

        all_projected = []
        draw_data = []

        for name, model in self.models.items():
            params = self.obj_params[name]

            # 1. Матрица модели
            m_mtx = TransformEngine.translate(*params['pos']) @ \
                    TransformEngine.rotate_z(params['rot'][2]) @ \
                    TransformEngine.rotate_y(params['rot'][1]) @ \
                    TransformEngine.rotate_x(params['rot'][0]) @ \
                    TransformEngine.scale(*params['size'])

            # 2. Добавляем отражение в цепочку матриц, если включено
            if params['reflected']:
                m_mtx = m_mtx @ TransformEngine.reflect_x()

            # Итоговая матрица для этой буквы
            full_mtx = cam_mtx @ m_mtx

            pts = []
            for v in model.vertices:
                v_world = full_mtx @ v
                # Перспектива (дистанция до плоскости проекции)
                z_depth = v_world[2] + self.perspective_k
                f = self.perspective_k / z_depth if z_depth != 0 else 1
                pts.append(QPointF(v_world[0] * f, -v_world[1] * f))

            draw_data.append((pts, model.edges, name))
            all_projected.extend(pts)

        # Автомасштабирование
        final_scale = 1.0
        if self.auto_scale_enabled and all_projected:
            xs = [pt.x() for pt in all_projected]
            ys = [pt.y() for pt in all_projected]
            bw, bh = max(xs) - min(xs), max(ys) - min(ys)
            if bw > 0 and bh > 0:
                final_scale = min((self.width() - 200) / bw, (self.height() - 200) / bh)

        center = self.rect().center()
        for pts, edges, name in draw_data:
            p.setPen(QPen(QColor(0, 255, 100) if name == 'С' else QColor(255, 150, 0), 2))
            for e in edges:
                p1 = pts[e[0]] * final_scale + center
                p2 = pts[e[1]] * final_scale + center
                p.drawLine(p1, p2)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("3D Wireframe - Lab 2 Phase 1 (Fixed)")
        self.resize(1200, 900)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout(main_widget)

        self.viewport = Viewport3D()
        layout.addWidget(self.viewport, 1)

        sidebar = QVBoxLayout()
        layout.addLayout(sidebar)

        # Группа управления шагом
        step_box = QGroupBox("Настройки шага")
        s_layout = QGridLayout()
        self.move_step = QDoubleSpinBox()
        self.move_step.setValue(20.0)
        self.rot_step = QSpinBox()
        self.rot_step.setValue(10)
        s_layout.addWidget(QLabel("Смещение/Зум:"), 0, 0)
        s_layout.addWidget(self.move_step, 0, 1)
        s_layout.addWidget(QLabel("Вращение (гр):"), 1, 0)
        s_layout.addWidget(self.rot_step, 1, 1)
        step_box.setLayout(s_layout)
        sidebar.addWidget(step_box)

        # Параметры букв
        for char in ['С', 'О']:
            group = QGroupBox(f"Буква {char}")
            g_layout = QGridLayout()
            for i, dim in enumerate(['Ширина', 'Высота', 'Глубина']):
                sb = QDoubleSpinBox();
                sb.setRange(10, 500)
                sb.setValue(self.viewport.obj_params[char]['size'][i])
                sb.valueChanged.connect(lambda v, c=char, d=i: self.set_dim(c, d, v))
                g_layout.addWidget(QLabel(dim), i, 0)
                g_layout.addWidget(sb, i, 1)

            # Чекбокс отражения (теперь работает через матрицу)
            refl_chk = QCheckBox("Отразить (матрица)")
            refl_chk.toggled.connect(lambda state, c=char: self.toggle_reflect(c, state))
            g_layout.addWidget(refl_chk, 3, 0, 1, 2)
            group.setLayout(g_layout)
            sidebar.addWidget(group)

        # Кнопки Камеры и Зума
        cam_box = QGroupBox("Камера и Зум")
        c_layout = QGridLayout()

        # Кнопки приближения
        btn_in = QPushButton("Отдалить (-)")
        btn_in.clicked.connect(lambda: self.viewport.translate_camera('z', -self.move_step.value()))
        btn_out = QPushButton("Приблизить (+)")
        btn_out.clicked.connect(lambda: self.viewport.translate_camera('z', self.move_step.value()))

        c_layout.addWidget(btn_in, 0, 0)
        c_layout.addWidget(btn_out, 0, 1)

        # Перемещение
        btns = [('Вниз', 'y', 1), ('Вверх', 'y', -1), ('Вправо', 'x', -1), ('Влево', 'x', 1)]
        for i, (txt, ax, d) in enumerate(btns):
            b = QPushButton(txt)
            b.clicked.connect(lambda _, a=ax, m=d: self.viewport.translate_camera(a, m * self.move_step.value()))
            c_layout.addWidget(b, i // 2 + 1, i % 2)

        cam_box.setLayout(c_layout)
        sidebar.addWidget(cam_box)

        self.chk_auto = QCheckBox("Автомасштабирование")
        self.chk_auto.toggled.connect(self.viewport.update)  # Просто триггерим перерисовку
        self.chk_auto.toggled.connect(self.set_auto_scale)
        sidebar.addWidget(self.chk_auto)

        sidebar.addStretch()
        self.setFocusPolicy(Qt.StrongFocus)

    def set_dim(self, char, dim, val):
        self.viewport.obj_params[char]['size'][dim] = val
        self.viewport.update()

    def toggle_reflect(self, char, state):
        self.viewport.obj_params[char]['reflected'] = state
        self.viewport.update()

    def set_auto_scale(self, state):
        self.viewport.auto_scale_enabled = state
        self.viewport.update()

    def keyPressEvent(self, event):
        m, r = self.move_step.value(), self.rot_step.value()
        # WASD - перемещение камеры
        if event.key() == Qt.Key_W: self.viewport.translate_camera('y', m)
        if event.key() == Qt.Key_S: self.viewport.translate_camera('y', -m)
        if event.key() == Qt.Key_A: self.viewport.translate_camera('x', -m)
        if event.key() == Qt.Key_D: self.viewport.translate_camera('x', m)
        # Q / E или +/- - Зум
        if event.key() in [Qt.Key_Plus, Qt.Key_Equal, Qt.Key_Q]: self.viewport.translate_camera('z', -m)
        if event.key() in [Qt.Key_Minus, Qt.Key_E]: self.viewport.translate_camera('z', m)
        # Стрелки - Вращение
        if event.key() == Qt.Key_Up: self.viewport.rotate_camera('x', r)
        if event.key() == Qt.Key_Down: self.viewport.rotate_camera('x', -r)
        if event.key() == Qt.Key_Left: self.viewport.rotate_camera('y', -r)
        if event.key() == Qt.Key_Right: self.viewport.rotate_camera('y', r)
        self.viewport.update()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())