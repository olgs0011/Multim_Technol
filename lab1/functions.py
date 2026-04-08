import numpy as np

# МОИ ФУНКЦИИ

def function_1(start, end, num_points):
    """Простая функция: 10 * sin(x)"""
    x = np.linspace(start, end, num_points)
    y = 10 * np.sin(x)
    return x, y, "10*sin(x)"

def function_2(start, end, num_points):
    """Сложная функция: 10 * sin(2x + e^cos|x|)"""
    x = np.linspace(start, end, num_points)
    y = 10 * np.sin(2 * x + np.exp(np.cos(np.abs(x))))
    return x, y, "10*sin(2x + e^cos|x|)"

def function_3(start, end, num_points):
    """С разрывом: 10 / sin(x)"""
    x = np.linspace(start, end, num_points)
    with np.errstate(divide='ignore', invalid='ignore'):
        y = 10 / np.sin(x)
        y[np.abs(np.sin(x)) < 1e-2] = np.nan # Обработка асимптоты
    return x, y, "10/sin(x)"

# ФУНКЦИИ СОСЕДА СЛЕВА

def function_4(start, end, num_points):
    """Линейная комбинация: 5*cos(x) + 3*sin(2x)"""
    x = np.linspace(start, end, num_points)
    y = 5 * np.cos(x) + 3 * np.sin(2 * x)
    return x, y, "5*cos(x) + 3*sin(2x)"

def function_5(start, end, num_points):
    """Затухающие колебания: 10 * exp(-0.1|x|) * cos(x)"""
    x = np.linspace(start, end, num_points)
    y = 10 * np.exp(-0.1 * np.abs(x)) * np.cos(x)
    return x, y, "10*exp(-0.1|x|)*cos(x)"

def function_6(start, end, num_points):
    """Разрыв в точке: 10 / (x^2 - 4)"""
    x = np.linspace(start, end, num_points)
    with np.errstate(divide='ignore', invalid='ignore'):
        y = 10 / (x**2 - 4)
        y[np.abs(x**2 - 4) < 1e-2] = np.nan
    return x, y, "10/(x^2 - 4)"

# ФУНКЦИИ СОСЕДА СПРАВА

def function_7(start, end, num_points):
    """Модуль и корень: 8 * cos(sqrt|x|)"""
    x = np.linspace(start, end, num_points)
    y = 8 * np.cos(np.sqrt(np.abs(x)))
    return x, y, "8*cos(sqrt|x|)"

def function_8(start, end, num_points):
    """Полином: (x^3 - 4x) / 5"""
    x = np.linspace(start, end, num_points)
    y = (x**3 - 4 * x) / 5
    return x, y, "(x^3 - 4x)/5"

def function_9(start, end, num_points):
    """Тангенс (много разрывов): 5 * tan(x/2)"""
    x = np.linspace(start, end, num_points)
    with np.errstate(divide='ignore', invalid='ignore'):
        y = 5 * np.nan_to_num(np.tan(x / 2), nan=np.nan, posinf=np.nan, neginf=np.nan)
        y[np.abs(y) > 20] = np.nan # Ограничиваем выбросы для красоты
    return x, y, "5*tan(x/2)"

# ОБЩАЯ ФУНКЦИЯ ДИСПЕТЧЕР

def get_function_data(func_id, start, end, num_points):
    """
    Общая подпрограмма для получения данных.
    """
    funcs = {
        1: function_1, 2: function_2, 3: function_3,
        4: function_4, 5: function_5, 6: function_6,
        7: function_7, 8: function_8, 9: function_9
    }
    
    if func_id not in funcs:
        raise ValueError(f"Функция с ID {func_id} не существует")
    
    return funcs[func_id](start, end, num_points)