import numpy as np

np.random.seed(42)
n = 20
x = np.arange(1, n + 1, dtype=float)
a0, a1, sigma = 2.0, 3.0, 0.5

eps = np.random.normal(0, sigma * x)
y = a0 + a1 * x + eps

X = np.column_stack((np.ones(n), x))

# Обычный МНК
XtX_inv = np.linalg.inv(X.T @ X)
a_ols = XtX_inv @ X.T @ y

# Взвешенный МНК (w_i = 1 / x_i^2)
w = 1 / (x ** 2)
W = np.diag(w)
XtWX_inv = np.linalg.inv(X.T @ W @ X)
a_wls = XtWX_inv @ X.T @ W @ y

# Стандартные ошибки оценок
# Оценка sigma^2 по взвешенным остаткам ВМНК
res_wls = y - X @ a_wls
sigma2_hat = (res_wls.T @ W @ res_wls) / (n - 2)

# Ковариационная матрица и SE для ВМНК
cov_wls = sigma2_hat * XtWX_inv
se_wls = np.sqrt(np.diag(cov_wls))

# Ковариационная матрица и SE для МНК с учетом гетероскедастичности
Omega = np.diag(x ** 2)
cov_ols = sigma2_hat * (XtX_inv @ X.T @ Omega @ X @ XtX_inv)
se_ols = np.sqrt(np.diag(cov_ols))

print(f"Истинные параметры: a0 = {a0}, a1 = {a1}")
print(f"МНК:  a0 = {a_ols[0]:.4f} (SE = {se_ols[0]:.4f}), a1 = {a_ols[1]:.4f} (SE = {se_ols[1]:.4f})")
print(f"ВМНК: a0 = {a_wls[0]:.4f} (SE = {se_wls[0]:.4f}), a1 = {a_wls[1]:.4f} (SE = {se_wls[1]:.4f})")
print(f"Отношение SE(МНК) / SE(ВМНК): для a0 = {se_ols[0] / se_wls[0]:.2f}, для a1 = {se_ols[1] / se_wls[1]:.2f}")