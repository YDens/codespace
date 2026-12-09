import numpy as np

n = 20
x = np.arange(1, n + 1, dtype=float)

#истинные параметры
a0_true = 2
a1_true = 3
sigma_true = 0.5

#гетероскедастичный шум: Var(epsilon_i) = sigma^2 * x_i^2  =>  std = sigma * x_i
#сгенерируем массив из 20 случайных ошибок epsilon по нормальному закону распределения
#матожидание loc=0 по условию
#стандартное отклонение std = scale = sigma_true * x
eps = np.random.normal(loc=0, scale=sigma_true * x, size=n)
y = a0_true + a1_true * x + eps

#матрица регрессоров X
X = np.column_stack([np.ones(n), x])

#обычный МНК: a_мнк = (X^T * X)^(-1) * X^T * y
XtX_inv = np.linalg.inv(X.T @ X)
a_MNK = XtX_inv @ X.T @ y

#взвешенный МНК: a_вмнк = (X^T * W * X)^(-1) * X^T * W * y
w = 1 / (x ** 2) #вектор весов w_i = 1 / x_i^2
W = np.diag(w) #диагональная матрица весов W

XtWX_inv = np.linalg.inv(X.T @ W @ X)
a_VMNK = XtWX_inv @ X.T @ W @ y

#подсчет стандартных ошибок для обоих методов
#оценка неизвестного параметра sigma^2 по взвешенным остаткам ВМНК
resid_wls = y - X @ a_VMNK
sigma2_hat = np.sum(w * (resid_wls ** 2)) / (n - 2)

#ковариационная матрица и стандартная ошибка standartError для ВМНК
#Cov(a_wls) = sigma^2 * (X^T * W * X)^(-1)
cov_VMNK = sigma2_hat * XtWX_inv
standartError_VMNK = np.sqrt(np.diag(cov_VMNK))

#ковариационная матрица и стандартная ошибка standartError для обычного МНК при гетероскедастичности
#cov(a_MNK) = sigma^2 * (X^T * X)^(-1) * (X^T * omega * X) * (X^T * X)^(-1); Omega = diag(x_i^2)
omega = np.diag(x ** 2)
cov_MNK = sigma2_hat * (XtX_inv @ (X.T @ omega @ X) @ XtX_inv)
standartError_MNK = np.sqrt(np.diag(cov_MNK))


print(f"истинные параметры: a0 = {a0_true}, a1 = {a1_true}\n")
print("обычный МНК:")
print(f"оценки: a0 = {a_MNK[0]:.4f}, a1 = {a_MNK[1]:.4f}")
print(f"стандартные ошибки: (a0) = {standartError_MNK[0]:.4f}, (a1) = {standartError_MNK[1]:.4f}\n")
print("взвешенный МНК:")
print(f"оценки: a0 = {a_VMNK[0]:.4f}, a1 = {a_VMNK[1]:.4f}")
print(f"стандартные ошибки: (a0) = {standartError_VMNK[0]:.4f}, (a1) = {standartError_VMNK[1]:.4f}\n")
print("разница ВМНК по точности (ошибка МНК / ошибка ВМНК):")
print(f"для свободного члена a0: в {standartError_MNK[0] / standartError_VMNK[0]:.2f} раз точнее")
print(f"для углового коэффициента a1:  в {standartError_MNK[1] / standartError_VMNK[1]:.2f} раз точнее")