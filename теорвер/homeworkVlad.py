import numpy as np

#условие
n = 100
x = np.random.uniform(0.0, 5.0, size=n)
eps = np.random.normal(loc=0.0, scale=0.5, size=n)
y = 1.0 + 0.5 * x - 0.2 * (x ** 2) + 0.03 * (x ** 3) + eps

#функция для построения матрицы признаков
#чтобы было удобней генерировать таблицу для подстановки в многочлен
def build_matrix(x_vec, degree):
    return np.column_stack([x_vec ** j for j in range(degree + 1)])

#функция обучения ridge регрессии
def fit_ridge(X_trained, y_trained, lam):
    p = X_trained.shape[1] 
    P = np.eye(p) #создадим матрицу единичного размера
    P[0, 0] = 0.0 #обнуляем первый элемент диагонали
    
    A = X_trained.T @ X_trained + lam * P
    b = X_trained.T @ y_trained
    return np.linalg.solve(A, b)

#кросс валидация
K = 5
index = np.random.permutation(n) #перемешиваем индексы чтобы случайным образом перемешать точки перед деление на куски
blocks = np.array_split(index, K) #разбиваем на 5 равных частей по 20 элементов

deg = range(1, 9)
lambdas = [0, 1e-4, 1e-2, 1e-1] #lambda 0, 10^-4, 10^-2, 10^-1

results = []

#перебор параметров (d, lambda)
#внешние два цикла перебирают все возможные комбинации степени полинома d и lambda
for d in deg:
    X_all_poly = build_matrix(x, d)
    for lam in lambdas:
        fold_mses = []
        #внутренний цикл по очереди назначает k элемент валидационным
        for k in range(K):
            val_idx = blocks[k]
            trained_idx = np.hstack([blocks[i] for i in range(K) if i != k])
            
            X_trained, y_trained = X_all_poly[trained_idx], y[trained_idx]
            X_val, y_val = X_all_poly[val_idx], y[val_idx]
            
            #модель обучается на 4 фолдах и на 5 выдает результат
            a_hat = fit_ridge(X_trained, y_trained, lam)
            y_prediction = X_val @ a_hat
            
            mse = np.mean((y_val - y_prediction) ** 2)
            fold_mses.append(mse) #значения среднеквадратичной ошибки MSE с каждого из К=5
            
        mean_cv_mse = np.mean(fold_mses)
        results.append((mean_cv_mse, d, lam))

#лучшая комбинация (d, lambda)
results.sort(key=lambda item: item[0])
best_MSE, best_d, lamdaBest = results[0]

print("топ 5 комбинаций (d, lambda) по ошибке кросс валидации:")
for mse, d, lam in results[:5]:
    print(f"d = {d}, lambda = {lam} - среднее по всем: CV-MSE = {mse:.5f}")

print(f"\nоптимальный выбор: степень полинома d = {best_d}, lambda = {lamdaBest}")
X_best = build_matrix(x, best_d)
a_fin = fit_ridge(X_best, y, lamdaBest)
print("найденные коэффициенты a:", np.round(a_fin, 4))