from io import BytesIO
import pandas as pd
from scripts.create_demos import create
from autoanalyst.data import activate, commit, undo, sheets
from autoanalyst.analysis import aggregate
from autoanalyst.export import workbook, pdf_report


def test_upload_analysis_export(tmp_path):
    create(tmp_path)
    state = {}
    content = (tmp_path / 'sales.xlsx').read_bytes()
    assert sheets(content) == ['Readme', 'Orders']
    activate(state, content, 'sales.xlsx', 'Orders')
    assert state['current'].OrderID.iloc[0] == '001'
    result, definition = aggregate(state['current'], 'Region', 'Sum', 'Revenue')
    expected = pd.read_excel(BytesIO(content), sheet_name='Orders').groupby('Region').Revenue.sum()
    assert result.set_index('Region').Value.to_dict() == expected.to_dict()
    state['results']['Revenue'] = result
    state['metadata'] = {'Metric': definition, 'Filters': {}}
    exported = workbook(state)
    reopened = pd.read_excel(BytesIO(exported), sheet_name='Result 1')
    pd.testing.assert_frame_equal(result, reopened, check_dtype=False)
    assert pdf_report(state).startswith(b'%PDF')
    previous = state['current'].copy()
    commit(state, previous.iloc[:2], 'test trim')
    undo(state)
    pd.testing.assert_frame_equal(previous, state['current'])
    state['results']['old'] = result
    activate(state, (tmp_path / 'expenses.csv').read_bytes(), 'expenses.csv')
    assert not state['results'] and not state['history']
    result, _ = aggregate(state['current'], 'Department', 'Sum', 'Amount')
    expected = pd.read_csv(tmp_path / 'expenses.csv').groupby('Department').Amount.sum()
    assert result.set_index('Department').Value.to_dict() == expected.to_dict()
    activate(state, (tmp_path / 'tickets.csv').read_bytes(), 'tickets.csv')
    assert state['current'].select_dtypes('number').empty
    result, _ = aggregate(state['current'], 'Category', 'Count')
    assert result.set_index('Category').Value.to_dict() == {'Billing': 2, 'Login': 1}
