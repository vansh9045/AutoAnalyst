import pandas as pd
import pytest
from autoanalyst.cleaning import preview, imputation_lab
from autoanalyst.data import convert_types, load_file
from autoanalyst.analysis import aggregate, filter_data
from autoanalyst.advanced import retention, rfm, forecast
from autoanalyst.questions import execute, guided


def test_clean_and_dates():
    data = load_file(b'ID,Category,Amount,Date\n001, North ,"$1,200",03/04/2025\n002,north,,04/05/2025\n', 'data.csv')
    result, affected = preview(data, 'Standardize categories', ['Category'])
    assert affected == 1 and result.Category.tolist() == ['north','north']
    result, affected = preview(result, 'Convert currency/numbers', ['Amount'])
    assert result.Amount.iloc[0] == 1200 and pd.isna(result.Amount.iloc[1])
    assert data.Amount.iloc[0] == '$1,200'
    assert convert_types(data, {'Date':'Date'}, True).Date.iloc[0].month == 4
    assert convert_types(data, {'Date':'Date'}, False).Date.iloc[0].month == 3


def test_percent_and_filters():
    data = pd.DataFrame({'Group':['A','A','B'], 'Value':[2,3,4]})
    result,_ = aggregate(data,'Group','Percentage')
    assert result.Denominator.tolist() == [3,3]
    assert result.Numerator.sum() == 3
    assert result.Value.sum() == pytest.approx(100)
    assert len(filter_data(data,{'Group':['A']})) == 2


@pytest.mark.parametrize('query', ['DROP TABLE data','DELETE FROM data','SELECT * FROM sqlite_master',"SELECT load_extension('x')",'SELECT * FROM data; DROP TABLE data', 'PRAGMA table_info(data)'])
def test_sql_denies_mutation(query):
    with pytest.raises(ValueError):
        execute(pd.DataFrame({'Amount':[1]}),query)


def test_guided_sql_and_ambiguity():
    data = pd.DataFrame({'Department':['IT','HR','IT'],'Amount':[10,2,20]})
    query = guided('total Amount by Department',data.columns)
    assert execute(data,query).set_index('Department').Value.to_dict() == {'HR':2,'IT':30}
    with pytest.raises(ValueError):
        guided('total Revenue by Department',data.columns)
    with pytest.raises(ValueError):
        guided('what is good?',data.columns)
    with pytest.raises(ValueError, match='not numeric'):
        guided('total Department by Department',data.columns,data)


def test_lab_no_mutation():
    data = pd.DataFrame({'x':range(20),'y':range(20,40)})
    original = data.copy()
    result = imputation_lab(data,['x','y'])
    assert len(result) == 3 and result['Normalized RMSE'].notna().all()
    pd.testing.assert_frame_equal(data,original)


def test_business_analysis():
    data = pd.DataFrame({'Date':pd.date_range('2023-01-01',periods=24,freq='MS'), 'Customer':['001']*24,'Amount':[100+i*10 for i in range(24)]})
    assert retention(data,'Date','Customer')['Retention %'].eq(100).all()
    assert rfm(data,'Date','Customer','Amount').Frequency.iloc[0] == 24
    future,scores,backtest = forecast(data,'Date','Amount')
    assert len(future) == 3 and len(backtest) == 6
    assert scores.set_index('Model').loc['Trend','MAE'] < .001
    assert future.Forecast.iloc[0] == pytest.approx(340)
    with pytest.raises(ValueError):
        forecast(data.drop(index=10),'Date','Amount')
