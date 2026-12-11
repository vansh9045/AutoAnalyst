"""Excel-style transformations with explicit, auditable definitions."""
import pandas as pd


def calculated_column(frame, name, left, operation, right):
    if not name.strip() or name in frame:
        raise ValueError('Enter a new, non-empty column name.')
    if not all(pd.api.types.is_numeric_dtype(frame[c]) for c in (left, right)):
        raise ValueError('Choose two numeric columns.')
    a, b = frame[left], frame[right]
    values = {'Add': lambda: a+b, 'Subtract': lambda: a-b,
              'Multiply': lambda: a*b, 'Divide': lambda: a/b.replace(0, float('nan'))}
    result = frame.copy()
    result[name] = values[operation]()
    return result


def pivot(frame, row, column, measure, operation):
    if row == column:
        raise ValueError('Choose different row and column fields.')
    keys = [row, column]
    grouped = frame.groupby(keys, dropna=False, observed=True)
    if operation == 'Count':
        values = grouped.size()
    else:
        if measure not in frame or not pd.api.types.is_numeric_dtype(frame[measure]):
            raise ValueError('This pivot needs a numeric measure.')
        values = grouped[measure].sum(min_count=1) if operation == 'Sum' else grouped[measure].agg({'Average':'mean','Median':'median'}[operation])
    result = values.unstack(column)
    result.columns = [f'{column}: {value}' for value in result.columns]
    return result.reset_index()
