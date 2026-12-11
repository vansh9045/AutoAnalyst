import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer, KNNImputer
from sklearn.preprocessing import StandardScaler
from .data import numeric


def preview(frame, action, columns, fill='Unknown'):
    result = frame.copy(deep=True)
    if action == 'Remove duplicates':
        result = result.drop_duplicates()
        affected = len(frame) - len(result)
    else:
        for col in columns:
            if action == 'Trim whitespace':
                result[col] = result[col].astype('string').str.strip()
            elif action == 'Standardize categories':
                result[col] = result[col].astype('string').str.strip().str.casefold()
            elif action == 'Convert currency/numbers':
                result[col] = numeric(result[col])
            elif action == 'Fill missing (explicit value)':
                value = float(fill) if pd.api.types.is_numeric_dtype(result[col]) else fill
                result[col] = result[col].fillna(value)
            elif action == 'Drop rows with missing':
                result = result.dropna(subset=[col])
            elif action == 'Flag outliers (IQR)':
                values = numeric(result[col])
                q1, q3 = values.quantile([.25, .75])
                result[col + '__outlier'] = (values < q1 - 1.5*(q3-q1)) | (values > q3 + 1.5*(q3-q1))
        common = result.index.intersection(frame.index)
        changed = pd.Series(False, index=common)
        for col in frame:
            a, b = frame.loc[common, col].astype('string').fillna('<NA>'), result.loc[common, col].astype('string').fillna('<NA>')
            changed |= a.ne(b)
        for col in result.columns.difference(frame.columns):
            changed |= result.loc[common, col].astype(bool)
        affected = int(changed.sum()) + len(frame.index.difference(result.index))
    return result, affected


def imputation_lab(frame, columns):
    """Deterministic masked-value evaluation. Never changes the source data."""
    values = frame[columns].astype(float).replace([np.inf, -np.inf], np.nan).to_numpy()
    if len(values) < 8 or any(np.isfinite(values).sum(axis=0) < 5):
        raise ValueError('Use at least 8 rows and 5 known values per selected numeric column.')
    rng = np.random.default_rng(42)
    mask = np.zeros(values.shape, dtype=bool)
    for j in range(values.shape[1]):
        known = np.flatnonzero(np.isfinite(values[:, j]))
        mask[rng.choice(known, max(1, int(len(known)*.2)), replace=False), j] = True
    hidden = values.copy()
    hidden[mask] = np.nan
    scaler = StandardScaler().fit(hidden)
    scaled = scaler.transform(hidden)
    truth = scaler.transform(values)
    rows = []
    for name, model in [('Mean', SimpleImputer(strategy='mean')), ('Median', SimpleImputer(strategy='median')),
                        ('KNN', KNNImputer(n_neighbors=min(5, len(values)-1)))]:
        predicted = model.fit_transform(scaled)
        error = predicted[mask] - truth[mask]
        rows.append({'Method': name, 'Normalized MAE': np.abs(error).mean(), 'Normalized RMSE': np.sqrt((error**2).mean()), 'Hidden values': int(mask.sum())})
    return pd.DataFrame(rows).sort_values('Normalized RMSE').reset_index(drop=True)
