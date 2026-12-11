import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from .analysis import monthly


def retention(frame, date, customer):
    data = frame.dropna(subset=[date, customer]).copy()
    data['Month'] = pd.to_datetime(data[date]).dt.to_period('M')
    data['Cohort'] = data.groupby(customer)['Month'].transform('min')
    data['Age months'] = [m.ordinal-c.ordinal for m,c in zip(data.Month, data.Cohort)]
    result = data.groupby(['Cohort', 'Age months'])[customer].nunique().rename('Active customers').reset_index()
    sizes = data.groupby('Cohort')[customer].nunique()
    result['Cohort size'] = result.Cohort.map(sizes)
    result['Retention %'] = result['Active customers'] / result['Cohort size'] * 100
    result['Cohort'] = result.Cohort.astype(str)
    return result


def rfm(frame, date, customer, measure):
    data = frame.dropna(subset=[date, customer]).copy()
    if data.empty:
        raise ValueError('RFM needs valid dates and customer IDs.')
    reference = data[date].max() + pd.Timedelta(days=1)
    result = data.groupby(customer).agg(Last=(date, 'max'), Frequency=(date, 'size'), Monetary=(measure, lambda x: x.sum(min_count=1)))
    result['Recency days'] = (reference - result.Last).dt.days
    return result.drop(columns='Last').reset_index()


def forecast(frame, date, measure, horizon=3):
    series = monthly(frame, date, measure).set_index('Month').Value
    if len(series) < 12 or series.isna().any():
        raise ValueError('Forecasting needs at least 12 consecutive months with known totals. Missing months are not assumed to be zero.')
    y = series.to_numpy(dtype=float)
    split = max(6, len(y)-max(3, len(y)//4))
    rows = []
    for i in range(split, len(y)):
        model = LinearRegression().fit(np.arange(i).reshape(-1,1), y[:i])
        rows.append({'Month': series.index[i], 'Actual': y[i], 'Trend': model.predict([[i]])[0], 'Last-month baseline': y[i-1]})
    backtest = pd.DataFrame(rows)
    scores = pd.DataFrame({'Model': ['Trend', 'Last-month baseline'], 'MAE': [abs(backtest.Actual-backtest[n]).mean() for n in ['Trend', 'Last-month baseline']]})
    winner = scores.sort_values('MAE').iloc[0].Model
    model = LinearRegression().fit(np.arange(len(y)).reshape(-1,1), y)
    predictions = model.predict(np.arange(len(y),len(y)+horizon).reshape(-1,1)) if winner == 'Trend' else np.repeat(y[-1],horizon)
    future = pd.DataFrame({'Month': pd.date_range(series.index[-1]+pd.offsets.MonthBegin(1), periods=horizon, freq='MS'), 'Forecast': predictions, 'Model': winner})
    return future, scores, backtest
