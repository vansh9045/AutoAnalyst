"""One import path for uploads, demos and tests; raw values remain available."""
from io import BytesIO
import hashlib
import pandas as pd


def sheets(content):
    return pd.ExcelFile(BytesIO(content), engine="openpyxl").sheet_names


def load_file(content, filename, sheet=None):
    if filename.lower().endswith('.csv'):
        frame = pd.read_csv(BytesIO(content), dtype=str, keep_default_na=False)
    elif filename.lower().endswith('.xlsx'):
        frame = pd.read_excel(BytesIO(content), sheet_name=sheet or 0,
                              dtype=str, keep_default_na=False, engine='openpyxl')
    else:
        raise ValueError('Upload a CSV or XLSX file.')
    frame.columns = [str(c) for c in frame.columns]
    if not len(frame.columns) or frame.columns.duplicated().any():
        raise ValueError('Column names must be present and unique.')
    return frame.replace('', pd.NA)


def numeric(series):
    text = series.astype('string').str.strip().str.replace(r'^\((.*)\)$', r'-\1', regex=True)
    text = text.str.replace(r'[$£€₹,\s]', '', regex=True)
    return pd.to_numeric(text, errors='coerce')


def infer_types(frame):
    types = {}
    for col in frame:
        values = frame[col].dropna().astype(str)
        # Conservatively protect identifiers and leading zero codes.
        identifier = ('id' in col.lower().split('_') or col.lower().endswith('id')
                      or values.str.match(r'^0\d+').any())
        types[col] = 'Number' if len(values) and not identifier and numeric(values).notna().all() else 'Text'
    return types


def convert_types(frame, types, dayfirst=False):
    result = frame.copy(deep=True)
    for col, kind in types.items():
        if kind == 'Number':
            result[col] = numeric(result[col])
        elif kind == 'Date':
            result[col] = pd.to_datetime(result[col], errors='coerce', dayfirst=dayfirst, format='mixed')
        else:
            result[col] = result[col].astype('string')
    return result


def profile(frame):
    return pd.DataFrame({'Column': frame.columns, 'Type': frame.dtypes.astype(str).values,
                         'Missing': frame.isna().sum().values,
                         'Unique': frame.nunique().values})


def activate(state, content, filename, sheet=None):
    signature = hashlib.sha256(content + filename.encode() + str(sheet).encode()).hexdigest()
    if state.get('signature') == signature:
        return False
    raw = load_file(content, filename, sheet)
    state.clear()
    state.update(signature=signature, original=raw, current=convert_types(raw, infer_types(raw)),
                 filename=filename, sheet=sheet, history=[], undo=[], results={}, metadata={})
    return True


def commit(state, frame, description):
    state['undo'].append((state['current'].copy(deep=True), list(state['history'])))
    state['current'] = frame.copy(deep=True)
    state['history'].append({'Step': len(state['history']) + 1, 'Action': description})
    state['results'] = {}
    state['metadata'] = {}


def undo(state):
    if state['undo']:
        state['current'], state['history'] = state['undo'].pop()
        state['results'] = {}
        state['metadata'] = {}
