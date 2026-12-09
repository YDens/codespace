import numpy as np

rng = np.random.default_rng(42)

# Генерация данных
n = 100
x = rng.uniform(0.0, 5.0, size=n)
y = 1.0 + 0.5 * x - 0.2 * (x ** 2) + 0.03 * (x ** 3) + rng.normal(0.0, 0.5, size=n)


def ridge_no_intercept(X_tr, y_tr, lam):
    x_mean = X_tr[:, 1:].mean(axis=0)
    y_mean = y_tr.mean()
    Xc = X_tr[:, 1:] - x_mean
    yc = y_tr - y_mean

    d = Xc.shape[1]
    coef = np.linalg.solve(Xc.T @ Xc + lam * np.eye(d), Xc.T @ yc)
    intercept = y_mean - x_mean @ coef
    return np.r_[intercept, coef]


# Кросс-валидация K = 5 по сетке (d, lambda)
K = 5
degrees = list(range(1, 9))
lambdas = [0.0, 1e-4, 1e-2, 1e-1]
folds = rng.permutation(np.arange(n) % K)

cv_mse = np.zeros((len(degrees), len(lambdas)))

for i, d in enumerate(degrees):
    Phi = np.vander(x, N=d + 1, increasing=True)
    for j, lam in enumerate(lambdas):
        errors = []
        for f in range(K):
            val_mask = (folds == f)
            w = ridge_no_intercept(Phi[~val_mask], y[~val_mask], lam)
            pred = Phi[val_mask] @ w
            errors.append(np.mean((y[val_mask] - pred) ** 2))
        cv_mse[i, j] = np.mean(errors)

best_i, best_j = np.unravel_index(np.argmin(cv_mse), cv_mse.shape)
best_d, best_lam = degrees[best_i], lambdas[best_j]

header = "d \\ lam | " + " | ".join(f"{l:>9g}" for l in lambdas)
print(header)
print("-" * len(header))
for i, d in enumerate(degrees):
    row = " | ".join(f"{cv_mse[i, j]:9.5f}" for j in range(len(lambdas)))
    print(f"{d:7d} | {row}")

Phi_opt = np.vander(x, N=best_d + 1, increasing=True)
a_opt = ridge_no_intercept(Phi_opt, y, best_lam)

print(f"\nОптимальная пара: d = {best_d}, lambda = {best_lam} (CV-MSE = {cv_mse[best_i, best_j]:.5f})")
print("Оценки коэффициентов:", np.round(a_opt, 4))