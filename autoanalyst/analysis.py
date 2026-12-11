"""Explicit aggregation definitions; count always means rows."""
import pandas as pd


def aggregate(frame, group, operation, measure=None):
    if group not in frame:
        raise ValueError('Choose a grouping column.')
    grouped = frame.groupby(group, dropna=False, observed=True)
    if operation in ('Count', 'Percentage'):
        result = grouped.size().rename('Value').reset_index()
    else:
        if measure not in frame:
            raise ValueError('Choose a measure column.')
        if operation != 'Distinct count' and not pd.api.types.is_numeric_dtype(frame[measure]):
            raise ValueError('This calculation requires a numeric measure. Use Count for text data.')
        funcs = {'Distinct count': 'nunique', 'Sum': 'sum', 'Average': 'mean', 'Median': 'median'}
        values = grouped[measure].sum(min_count=1) if operation == 'Sum' else grouped[measure].agg(funcs[operation])
        result = values.rename('Value').reset_index()
    definition = f'{operation} of ' + ('rows' if operation in ('Count', 'Percentage') else str(measure)) + f' by {group}; missing groups included; missing measures excluded.'
    if operation == 'Percentage':
        result = result.rename(columns={'Value': 'Numerator'})
        result['Denominator'] = len(frame)
        result['Value'] = result.Numerator / len(frame) * 100 if len(frame) else float('nan')
        definition += ' Percentage = group row count / all filtered rows × 100, before top-N.'
    return result, definition


def filter_data(frame, categories=None, date=None, start=None, end=None):
    result = frame.copy()
    for col, values in (categories or {}).items():
        if values:
            result = result[result[col].astype(str).isin(values)]
    if date and start and end:
        dates = pd.to_datetime(result[date], errors='coerce')
        result = result[(dates >= pd.Timestamp(start)) & (dates < pd.Timestamp(end) + pd.Timedelta(days=1))]
    return result


def monthly(frame, date, measure):
    valid = frame.dropna(subset=[date]).copy()
    valid['Month'] = pd.to_datetime(valid[date]).dt.to_period('M').dt.to_timestamp()
    result = valid.groupby('Month')[measure].sum(min_count=1).to_frame('Value')
    if result.empty:
        raise ValueError('No valid dates remain.')
    result = result.reindex(pd.date_range(result.index.min(), result.index.max(), freq='MS'))
    result.index.name = 'Month'
    result['Previous'] = result.Value.shift()
    result['Change %'] = (result.Value / result.Previous.replace(0, float('nan')) - 1) * 100
    return result.reset_index()
