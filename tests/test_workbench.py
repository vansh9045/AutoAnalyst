import pandas as pd
import pytest
from autoanalyst.workbench import calculated_column, pivot


def test_calculations_preserve_input_and_zero():
    frame = pd.DataFrame({'Revenue':[100,20], 'Units':[5,0]})
    result = calculated_column(frame,'Unit price','Revenue','Divide','Units')
    assert result['Unit price'].iloc[0] == 20
    assert pd.isna(result['Unit price'].iloc[1])
    assert list(frame) == ['Revenue','Units']
    with pytest.raises(ValueError):
        calculated_column(frame,'Revenue','Revenue','Add','Units')


def test_pivot_totals_and_unknowns():
    frame = pd.DataFrame({'Region':['N','N','S'],'Product':['A','A','B'],'Revenue':[10,20,None]})
    result = pivot(frame,'Region','Product','Revenue','Sum').set_index('Region')
    assert result.loc['N','Product: A'] == 30
    assert pd.isna(result.loc['S','Product: B'])
    counts = pivot(frame,'Region','Product',None,'Count').set_index('Region')
    assert counts.loc['N','Product: A'] == 2
