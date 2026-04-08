import math


class Transform3D:
    @staticmethod
    def multiply_matrix_vector(matrix, vector):
        """Умножение матрицы 4x4 на вектор-столбец 4x1."""
        result = [0, 0, 0, 0]
        for i in range(4):
            for j in range(4):
                result[i] += matrix[i][j] * vector[j]
        return result

    @staticmethod
    def translation(dx, dy, dz):
        """Матрица смещения."""
        return [
            [1, 0, 0, dx],
            [0, 1, 0, dy],
            [0, 0, 1, dz],
            [0, 0, 0, 1]
        ]

    @staticmethod
    def rotation_x(angle_degrees):
        """Матрица вращения вокруг оси X."""
        rad = math.radians(angle_degrees)
        c, s = math.cos(rad), math.sin(rad)
        return [
            [1, 0, 0, 0],
            [0, c, -s, 0],
            [0, s, c, 0],
            [0, 0, 0, 1]
        ]

    @staticmethod
    def rotation_y(angle_degrees):
        """Матрица вращения вокруг оси Y."""
        rad = math.radians(angle_degrees)
        c, s = math.cos(rad), math.sin(rad)
        return [
            [c, 0, s, 0],
            [0, 1, 0, 0],
            [-s, 0, c, 0],
            [0, 0, 0, 1]
        ]

    @staticmethod
    def rotation_z(angle_degrees):
        """Матрица вращения вокруг оси Z."""
        rad = math.radians(angle_degrees)
        c, s = math.cos(rad), math.sin(rad)
        return [
            [c, -s, 0, 0],
            [s, c, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ]

    @staticmethod
    def project(point, fov, viewer_distance, screen_w, screen_h):
        """
        Преобразование мировых координат трёхмерного объекта в экранные.
        point: вектор [x, y, z, 1]
        fov: поле зрения (масштаб перспективы)
        viewer_distance: отдаление камеры по оси Z
        screen_w, screen_h: размеры области отрисовки для центрирования
        """
        x, y, z, _ = point

        # Смещаем объект от камеры по оси Z
        z += viewer_distance

        # Защита от деления на ноль (если объект прямо в камере)
        if z == 0:
            z = 0.1

        # Формула перспективной проекции
        factor = fov / z
        x_proj = x * factor
        y_proj = y * factor

        # Перенос начала координат в центр экрана (в PySide (0,0) - это верхний левый угол)
        x_screen = int(x_proj + screen_w / 2)
        y_screen = int(-y_proj + screen_h / 2)  # Минус для инверсии оси Y экрана

        return [x_screen, y_screen]

    @staticmethod
    def reflection(reflect_x, reflect_y, reflect_z):
        """Матрица отражения вдоль осей."""
        return [
            [-1 if reflect_x else 1, 0, 0, 0],
            [0, -1 if reflect_y else 1, 0, 0],
            [0, 0, -1 if reflect_z else 1, 0],
            [0, 0, 0, 1]
        ]