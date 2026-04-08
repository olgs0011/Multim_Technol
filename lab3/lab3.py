import sys
import math
import numpy as np
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QPushButton, QFileDialog, QSlider,
                               QLabel, QGroupBox, QGridLayout, QScrollArea)
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtCore import Qt
from OpenGL.GL import *
from OpenGL.GLU import *


class ObjLoader:
    @staticmethod
    def load(filename):
        vertices = []
        indices = []
        try:
            with open(filename, 'r') as f:
                for line in f:
                    if line.startswith('v '):  # Векторы вершин
                        vertices.append(list(map(float, line.split()[1:4])))
                    elif line.startswith('f '):  # Индексы граней
                        # Берем только индексы вершин (v/vt/vn -> v)
                        parts = line.split()[1:]
                        face_indices = [int(p.split('/')[0]) - 1 for p in parts]
                        # Триангуляция на лету
                        for i in range(1, len(face_indices) - 1):
                            indices.extend([face_indices[0], face_indices[i], face_indices[i + 1]])

            verts = np.array(vertices, dtype='f4')
            inds = np.array(indices, dtype='u4')

            # РАСЧЕТ СГЛАЖЕННЫХ НОРМАЛЕЙ (Для объема и гладкости)
            normals = np.zeros(verts.shape, dtype='f4')
            # Вычисляем нормаль для каждого треугольника
            for i in range(0, len(inds), 3):
                idx0, idx1, idx2 = inds[i], inds[i + 1], inds[i + 2]
                v0, v1, v2 = verts[idx0], verts[idx1], verts[idx2]
                # Векторное произведение сторон
                norm = np.cross(v1 - v0, v2 - v0)
                normals[idx0] += norm
                normals[idx1] += norm
                normals[idx2] += norm

            # Нормализуем векторы для каждой вершины
            norm_lens = np.linalg.norm(normals, axis=1, keepdims=True)
            normals = np.divide(normals, norm_lens, out=np.zeros_like(normals), where=norm_lens != 0)

            return verts.flatten(), inds, normals.flatten()
        except Exception as e:
            print(f"Ошибка загрузки: {e}")
            return None, None, None


class GLWidget(QOpenGLWidget):
    def __init__(self):
        super().__init__()
        # Состояние ОБЪЕКТА (XYZ Поз и XYZ Вращ)
        self.obj_pos = [0.0, 0.0, 0.0]
        self.obj_rot = [0.0, 0.0, 0.0]

        # Состояние КАМЕРЫ (XYZ Вращ и Дистанция)
        self.cam_dist = 20.0
        self.cam_rot = [20.0, 45.0, 0.0]

        self.v_array = None
        self.i_array = None
        self.n_array = None  # Массив нормалей
        self.is_loaded = False

    def set_object_data(self, verts, inds, norms):
        self.v_array = verts
        self.i_array = inds
        self.n_array = norms
        self.is_loaded = True
        self.update()

    def initializeGL(self):
        """Настройка освещения и материалов"""
        glEnable(GL_DEPTH_TEST)  # Включаем Z-буфер

        # Фон делаем темнее для контраста с белым объектом
        glClearColor(0.05, 0.05, 0.05, 1.0)

        # Настройка освещения
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)

        # Настройка "пластикового" белого материала
        glMaterialfv(GL_FRONT_AND_BACK, GL_AMBIENT, [0.1, 0.1, 0.1, 1.0])
        glMaterialfv(GL_FRONT_AND_BACK, GL_DIFFUSE, [0.7, 0.7, 0.7, 1.0])
        glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, [1.0, 1.0, 1.0, 1.0])  # Блики
        glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, 60.0)  # Матовость/блеск

        # Источник света (сбоку и сверху)
        glLightfv(GL_LIGHT0, GL_POSITION, [15.0, 25.0, 15.0, 1.0])

    def resizeGL(self, w, h):
        glViewport(0, 0, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, w / max(1, h), 0.1, 1000.0)
        glMatrixMode(GL_MODELVIEW)

    def get_rot_matrix(self, angles):
        """Матрица вращения камеры Z * Y * X"""
        ax, ay, az = [math.radians(a) for a in angles]
        rx = np.array(
            [[1, 0, 0, 0], [0, math.cos(ax), -math.sin(ax), 0], [0, math.sin(ax), math.cos(ax), 0], [0, 0, 0, 1]])
        ry = np.array(
            [[math.cos(ay), 0, math.sin(ay), 0], [0, 1, 0, 0], [-math.sin(ay), 0, math.cos(ay), 0], [0, 0, 0, 1]])
        rz = np.array(
            [[math.cos(az), -math.sin(az), 0, 0], [math.sin(az), math.cos(az), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
        return rz @ ry @ rx

    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()

        # Камера по логике (Z-вверх)
        base_pos = np.array([0.0, -self.cam_dist, 0.0, 1.0])
        base_up = np.array([0.0, 0.0, 1.0, 0.0])

        rot_matrix = self.get_rot_matrix(self.cam_rot)
        rotated_pos = rot_matrix @ base_pos
        rotated_up = rot_matrix @ base_up

        gluLookAt(rotated_pos[0], rotated_pos[1], rotated_pos[2],
                  0, 0, 0,
                  *rotated_up[:3])

        if self.is_loaded:
            glPushMatrix()
            # Трансформации ОБЪЕКТА
            glTranslatef(*self.obj_pos)
            glRotatef(self.obj_rot[0], 1, 0, 0)
            glRotatef(self.obj_rot[1], 0, 1, 0)
            glRotatef(self.obj_rot[2], 0, 0, 1)

            # ВКЛЮЧАЕМ КЛИЕНТСКИЕ МАССИВЫ (Ветора + Нормали)
            glEnableClientState(GL_VERTEX_ARRAY)
            glEnableClientState(GL_NORMAL_ARRAY)  # Нормали обязательны для освещения

            glVertexPointer(3, GL_FLOAT, 0, self.v_array)
            glNormalPointer(GL_FLOAT, 0, self.n_array)

            # ЕДИНСТВЕННЫЙ ПРОХОД: ОТРИСОВКА ЦЕЛЬНОГО ТЕЛА
            # Устанавливаем белый цвет для тела
            glColor3f(1.0, 1.0, 1.0)
            # Видеокарта рисует цельную модель, используя нормали для теней
            glDrawElements(GL_TRIANGLES, len(self.i_array), GL_UNSIGNED_INT, self.i_array)

            # КАРКАСНЫЙ ПРОХОД УДАЛЕН
            # Больше нет блока glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)

            # ВЫКЛЮЧАЕМ МАССИВЫ
            glDisableClientState(GL_NORMAL_ARRAY)
            glDisableClientState(GL_VERTEX_ARRAY)

            glPopMatrix()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("3D Fast Viewer")
        self.resize(1200, 900)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        self.gl_view = GLWidget()
        main_layout.addWidget(self.gl_view, 3)

        # Панель управления (со скроллом)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(320)
        side_widget = QWidget()
        sidebar = QVBoxLayout(side_widget)

        btn_load = QPushButton("Загрузить OBJ")
        btn_load.clicked.connect(self.import_file)
        sidebar.addWidget(btn_load)

        # Управление ОБЪЕКТОМ
        obj_box = QGroupBox("Объект")
        obj_lay = QGridLayout(obj_box)
        # 3 оси смещения
        self.add_sl(obj_lay, "X Поз", -20, 20, 0, lambda v: self.set_obj_p(0, v), 0)
        self.add_sl(obj_lay, "Y Поз", -20, 20, 0, lambda v: self.set_obj_p(1, v), 1)
        self.add_sl(obj_lay, "Z Поз", -20, 20, 0, lambda v: self.set_obj_p(2, v), 2)
        # 3 оси вращения
        self.add_sl(obj_lay, "X Вращ", 0, 360, 0, lambda v: self.set_obj_r(0, v), 3)
        self.add_sl(obj_lay, "Y Вращ", 0, 360, 0, lambda v: self.set_obj_r(1, v), 4)
        self.add_sl(obj_lay, "Z Вращ", 0, 360, 0, lambda v: self.set_obj_r(2, v), 5)
        sidebar.addWidget(obj_box)

        # Управление КАМЕРОЙ
        cam_box = QGroupBox("Камера")
        cam_lay = QGridLayout(cam_box)
        self.add_sl(cam_lay, "Дистанция", 5, 300, 50, self.set_cam_dist, 0)
        self.add_sl(cam_lay, "X Поз ", -180, 180, 20, lambda v: self.set_cam_r(0, v), 1)
        self.add_sl(cam_lay, "Y Поз", -180, 180, 45, lambda v: self.set_cam_r(1, v), 2)
        self.add_sl(cam_lay, "Z Поз", -180, 180, 0, lambda v: self.set_cam_r(2, v), 3)
        sidebar.addWidget(cam_box)

        sidebar.addStretch()
        scroll.setWidget(side_widget)
        main_layout.addWidget(scroll)

    def add_sl(self, layout, name, mn, mx, start, callback, row):
        layout.addWidget(QLabel(name), row, 0)
        s = QSlider(Qt.Horizontal)
        s.setRange(mn * 10, mx * 10)
        s.setValue(start * 10)
        s.valueChanged.connect(lambda v: callback(v / 10.0))
        layout.addWidget(s, row, 1)

    def import_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выбор", "", "OBJ Files (*.obj)")
        if path:
            v, i, n = ObjLoader.load(path)
            if v is not None: self.gl_view.set_object_data(v, i, n)

    def set_obj_p(self, i, v):
        self.gl_view.obj_pos[i] = v; self.gl_view.update()

    def set_obj_r(self, i, v):
        self.gl_view.obj_rot[i] = v; self.gl_view.update()

    def set_cam_dist(self, v):
        self.gl_view.cam_dist = v; self.gl_view.update()

    def set_cam_r(self, i, v):
        self.gl_view.cam_rot[i] = v; self.gl_view.update()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())