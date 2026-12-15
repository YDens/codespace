import numpy as np
from sklearn.linear_model import HuberRegressor, LinearRegression
np.random.seed(42)

n = 30
x = np.linspace(0, 10, n)
noise = np.random.normal(0, 1, n)  
y = 2 + 3 * x + noise              

# Делаем выбросы
y[4] = y[4] + 25
y[18] = y[18] - 30
y[27] = y[27] - 35

# Переворачиваем x в столбик, потому что так требуют функции из библиотеки sklearn
X = x.reshape(-1, 1)


# Обычный МНК
mnk = LinearRegression()
mnk.fit(X, y)

print("Настоящие числа:    a0 = 2.00, a1 = 3.00")
print(f"Обычный МНК нашёл:  a0 = {mnk.intercept_:.2f}, a1 = {mnk.coef_[0]:.2f}")


# Робастная регрессия Хубера
# alpha=0 убирает лишние штрафы, чтобы работала чистая формула Хубера
huber = HuberRegressor(alpha=0.0)
huber.fit(X, y)

print(f"Регрессия Хубера:   a0 = {huber.intercept_:.2f}, a1 = {huber.coef_[0]:.2f}")
print("-" * 50)


# Ищем выбросы
# Считаем, насколько сильно каждая точка отклонилась от правильной линии Хубера
y_pred = huber.predict(X)
ostatki = y - y_pred

# Считаем обычный разброс шума через медиану (медиана не реагирует на выбросы)
mediana = np.median(np.abs(ostatki - np.median(ostatki)))
razbros = mediana / 0.6745

print("Ищем выбросы:")
for i in range(n):
    # Если точка улетела от линии больше чем на 3 обычных разброса — это выброс
    if abs(ostatki[i]) > 3 * razbros:
        print(f"Точка №{i} — Выброс! (x = {x[i]:.1f}, y = {y[i]:.1f}, отклонение = {ostatki[i]:.1f})")