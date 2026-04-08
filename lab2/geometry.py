class Mesh3D:
    def __init__(self):
        # Список вершин в формате однородных координат [x, y, z, 1]
        self.vertices = []
        # Список рёбер (кортежи с индексами вершин)
        self.edges = []

    @classmethod
    def generate_M(cls, width, height, depth):
        """Генерирует проволочную модель буквы 'М'."""
        mesh = cls()
        w, h, d = width / 2, height / 2, depth / 2
        t = width / 4  # Толщина элементов

        # 2D профиль буквы М (10 точек против часовой стрелки)
        profile = [
            [-w, -h], [-w, h], [0, 0], [w, h], [w, -h],
            [w - t, -h], [w - t, h - t], [0, -h / 4], [-w + t, h - t], [-w + t, -h]
        ]

        # Вершины передней (z = d) и задней (z = -d) граней
        for x, y in profile:
            mesh.vertices.append([x, y, d, 1])
        for x, y in profile:
            mesh.vertices.append([x, y, -d, 1])

        num_points = len(profile)
        for i in range(num_points):
            mesh.edges.append((i, (i + 1) % num_points))  # Передняя грань
            mesh.edges.append((i + num_points, ((i + 1) % num_points) + num_points))  # Задняя грань
            mesh.edges.append((i, i + num_points))  # Соединение граней (глубина)

        return mesh

    @classmethod
    def generate_D(cls, width, height, depth):
        """Генерирует проволочную модель буквы 'Д' по заданному референсу."""
        mesh = cls()
        w, h, d = width / 2, height / 2, depth / 2
        t = width / 6  # Базовая толщина элементов для пропорциональности

        # Внешний контур буквы Д (12 точек, обход против часовой стрелки)
        outer = [
            [-w, -h],  # 0: Низ левой ножки
            [-w + t, -h],  # 1: Внутренний низ левой ножки
            [-w + t, -h + t],  # 2: Внутренний угол под основанием (слева)
            [w - t, -h + t],  # 3: Внутренний угол под основанием (справа)
            [w - t, -h],  # 4: Внутренний низ правой ножки
            [w, -h],  # 5: Низ правой ножки
            [w, -h + 2 * t],  # 6: Верхний правый край основания
            [w - 1.2 * t, -h + 2 * t],  # 7: Начало правого скоса
            [t * 0.6, h],  # 8: Верхняя правая точка
            [-t * 0.6, h],  # 9: Верхняя левая точка
            [-w + 1.2 * t, -h + 2 * t],  # 10: Начало левого скоса
            [-w, -h + 2 * t]  # 11: Верхний левый край основания
        ]

        # Внутренний контур - треугольное отверстие (3 точки)
        inner = [
            [-w + 2.5 * t, -h + 2 * t],  # 12: Левый нижний угол отверстия
            [0, h - 2.5 * t],  # 13: Верхняя точка отверстия
            [w - 2.5 * t, -h + 2 * t]  # 14: Правый нижний угол отверстия
        ]

        profile = outer + inner

        # Генерируем вершины для передней и задней грани (z = d и z = -d)
        for x, y in profile:
            mesh.vertices.append([x, y, d, 1])
        for x, y in profile:
            mesh.vertices.append([x, y, -d, 1])

        num_outer = len(outer)
        num_inner = len(inner)
        total_points = len(profile)  # Всего 15 точек на грань

        # Рёбра внешнего контура (передняя, задняя грань и глубина)
        for i in range(num_outer):
            mesh.edges.append((i, (i + 1) % num_outer))
            mesh.edges.append((i + total_points, ((i + 1) % num_outer) + total_points))
            mesh.edges.append((i, i + total_points))

            # Рёбра внутреннего контура
        offset = num_outer
        for i in range(num_inner):
            mesh.edges.append((offset + i, offset + (i + 1) % num_inner))
            mesh.edges.append((offset + i + total_points, offset + ((i + 1) % num_inner) + total_points))
            mesh.edges.append((offset + i, offset + i + total_points))

        # Связующие рёбра для визуальной целостности каркаса
        # Передняя грань
        mesh.edges.append((10, 12))
        mesh.edges.append((7, 14))
        mesh.edges.append((8, 13))
        mesh.edges.append((9, 13))

        # Задняя грань
        mesh.edges.append((10 + total_points, 12 + total_points))
        mesh.edges.append((7 + total_points, 14 + total_points))
        mesh.edges.append((8 + total_points, 13 + total_points))
        mesh.edges.append((9 + total_points, 13 + total_points))

        return mesh