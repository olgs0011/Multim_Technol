import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QSlider, QLabel, QGroupBox, QScrollArea,
                               QCheckBox, QPushButton)
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtCore import Qt

from math_3d import Transform3D
from geometry import Mesh3D


class RenderWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(600, 600)

        # Параметры буквы М
        self.m_w, self.m_h, self.m_d = 100, 150, 20
        self.m_tx, self.m_ty, self.m_tz = -90, 0, 0
        self.m_rx, self.m_ry, self.m_rz = False, False, False  # Отражение

        # Параметры буквы Д
        self.d_w, self.d_h, self.d_d = 100, 150, 20
        self.d_tx, self.d_ty, self.d_tz = 90, 0, 0
        self.d_rx, self.d_ry, self.d_rz = False, False, False  # Отражение

        self.update_meshes()

        # Параметры камеры / сцены
        self.rot_x, self.rot_y, self.rot_z = 0, 0, 0
        self.cam_z = 300
        self.fov = 400

    def update_meshes(self):
        """Перегенерация геометрии при изменении размеров."""
        self.mesh_m = Mesh3D.generate_M(self.m_w, self.m_h, self.m_d)
        self.mesh_d = Mesh3D.generate_D(self.d_w, self.d_h, self.d_d)
        self.update()

    def auto_scale(self):
        """Автомасштабирование (подгонка дистанции камеры)."""
        max_dim = max(self.m_h, self.d_h, self.m_w, self.d_w)
        # Расчет приблизительной дистанции, чтобы объекты занимали 70% экрана
        target_size = self.height() * 0.7
        if target_size > 0:
            self.cam_z = int((max_dim * self.fov) / (target_size / 2))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), Qt.black)

        pen = QPen(QColor(0, 255, 0))
        pen.setWidth(2)
        painter.setPen(pen)

        w, h = self.width(), self.height()

        # Общие матрицы вращения сцены
        mat_rot_x = Transform3D.rotation_x(self.rot_x)
        mat_rot_y = Transform3D.rotation_y(self.rot_y)
        mat_rot_z = Transform3D.rotation_z(self.rot_z)

        # Отрисовка М
        mat_trans_m = Transform3D.translation(self.m_tx, self.m_ty, self.m_tz)
        mat_refl_m = Transform3D.reflection(self.m_rx, self.m_ry, self.m_rz)
        self.draw_mesh(painter, self.mesh_m, mat_refl_m, mat_trans_m, mat_rot_x, mat_rot_y, mat_rot_z, w, h)

        # Отрисовка Д
        mat_trans_d = Transform3D.translation(self.d_tx, self.d_ty, self.d_tz)
        mat_refl_d = Transform3D.reflection(self.d_rx, self.d_ry, self.d_rz)
        self.draw_mesh(painter, self.mesh_d, mat_refl_d, mat_trans_d, mat_rot_x, mat_rot_y, mat_rot_z, w, h)

    def draw_mesh(self, painter, mesh, mat_refl, trans_mat, rx, ry, rz, w, h):
        projected_points = []
        for vertex in mesh.vertices:
            # 1. Локальное отражение
            v = Transform3D.multiply_matrix_vector(mat_refl, vertex)
            # 2. Локальное смещение
            v = Transform3D.multiply_matrix_vector(trans_mat, v)
            # 3. Глобальное вращение (камера)
            v = Transform3D.multiply_matrix_vector(rx, v)
            v = Transform3D.multiply_matrix_vector(ry, v)
            v = Transform3D.multiply_matrix_vector(rz, v)
            # 4. Проекция
            proj_v = Transform3D.project(v, self.fov, self.cam_z, w, h)
            projected_points.append(proj_v)

        for edge in mesh.edges:
            p1, p2 = projected_points[edge[0]], projected_points[edge[1]]
            painter.drawLine(p1[0], p1[1], p2[0], p2[1])


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("3D Wireframe Renderer - Этап 1 (Полный)")
        self.resize(1000, 700)

        self.render_widget = RenderWidget()

        # Панель управления с прокруткой
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)

        # --- Управление М ---
        group_m = QGroupBox("Параметры буквы 'М'")
        layout_m = QVBoxLayout()
        self.create_slider(layout_m, "Ширина", 20, 300, self.render_widget.m_w, lambda v: self.set_m_param('w', v))
        self.create_slider(layout_m, "Высота", 20, 400, self.render_widget.m_h, lambda v: self.set_m_param('h', v))
        self.create_slider(layout_m, "Глубина", 0, 100, self.render_widget.m_d, lambda v: self.set_m_param('d', v))
        self.create_slider(layout_m, "Смещение X", -300, 300, self.render_widget.m_tx,
                           lambda v: self.set_m_param('tx', v))
        self.create_checkbox(layout_m, "Отразить по Y", lambda state: self.set_m_param('ry', state))
        group_m.setLayout(layout_m)
        control_layout.addWidget(group_m)

        # --- Управление Д ---
        group_d = QGroupBox("Параметры буквы 'Д'")
        layout_d = QVBoxLayout()
        self.create_slider(layout_d, "Ширина", 20, 300, self.render_widget.d_w, lambda v: self.set_d_param('w', v))
        self.create_slider(layout_d, "Высота", 20, 400, self.render_widget.d_h, lambda v: self.set_d_param('h', v))
        self.create_slider(layout_d, "Глубина", 0, 100, self.render_widget.d_d, lambda v: self.set_d_param('d', v))
        self.create_slider(layout_d, "Смещение X", -300, 300, self.render_widget.d_tx,
                           lambda v: self.set_d_param('tx', v))
        self.create_checkbox(layout_d, "Отразить по Y", lambda state: self.set_d_param('ry', state))
        group_d.setLayout(layout_d)
        control_layout.addWidget(group_d)

        # --- Управление Камерой ---
        cam_group = QGroupBox("Камера (Вращение и Зум)")
        cam_layout = QVBoxLayout()
        self.create_slider(cam_layout, "Вращение X", 0, 360, 0, lambda v: self.set_cam_param('rot_x', v))
        self.create_slider(cam_layout, "Вращение Y", 0, 360, 0, lambda v: self.set_cam_param('rot_y', v))
        self.create_slider(cam_layout, "Отдаление Z", 50, 1000, self.render_widget.cam_z,
                           lambda v: self.set_cam_param('cam_z', v))

        btn_autoscale = QPushButton("Автомасштабирование")
        btn_autoscale.clicked.connect(self.autoscale_clicked)
        cam_layout.addWidget(btn_autoscale)

        cam_group.setLayout(cam_layout)
        control_layout.addWidget(cam_group)

        control_layout.addStretch()
        scroll_area.setWidget(control_widget)
        scroll_area.setFixedWidth(300)

        main_layout = QHBoxLayout()
        main_layout.addWidget(self.render_widget, stretch=1)
        main_layout.addWidget(scroll_area)

        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

    def create_slider(self, layout, label_text, min_val, max_val, default_val, callback):
        layout.addWidget(QLabel(label_text))
        slider = QSlider(Qt.Horizontal)
        slider.setRange(min_val, max_val)
        slider.setValue(default_val)
        slider.valueChanged.connect(callback)
        layout.addWidget(slider)

    def create_checkbox(self, layout, text, callback):
        cb = QCheckBox(text)
        cb.stateChanged.connect(lambda state: callback(state == Qt.Checked))
        layout.addWidget(cb)

    def set_m_param(self, param, val):
        setattr(self.render_widget, f'm_{param}', val)
        if param in ['w', 'h', 'd']:
            self.render_widget.update_meshes()
        else:
            self.render_widget.update()

    def set_d_param(self, param, val):
        setattr(self.render_widget, f'd_{param}', val)
        if param in ['w', 'h', 'd']:
            self.render_widget.update_meshes()
        else:
            self.render_widget.update()

    def set_cam_param(self, param, val):
        setattr(self.render_widget, param, val)
        self.render_widget.update()

    def autoscale_clicked(self):
        self.render_widget.auto_scale()
        # Синхронизируем ползунок зума с новым значением
        for child in self.findChildren(QSlider):
            if child.maximum() == 1000:  # Находим ползунок зума по диапазону
                child.blockSignals(True)
                child.setValue(self.render_widget.cam_z)
                child.blockSignals(False)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())