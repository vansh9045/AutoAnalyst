from streamlit.testing.v1 import AppTest
from pathlib import Path


def choose(at, label, value):
    next(w for w in at.selectbox if w.label == label).select(value)
    at.run()
    assert not at.exception


def task(at, value):
    next(w for w in at.radio if w.label == 'Choose a task').set_value(value)
    at.run()
    assert not at.exception
    assert not at.error


def test_demo_ui():
    at = AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py',default_timeout=30).run()
    assert not at.exception
    choose(at,'Or try fictional demo data','sales.xlsx')
    choose(at,'Excel sheet','Orders')
    task(at,'Explore')
    choose(at,'Aggregation','Sum')
    choose(at,'Group by','Region')
    choose(at,'Measure','Revenue')
    result = at.session_state['dataset']['results']['Current exploration']
    assert result.set_index('Region').Value.to_dict() == {'North':250,'South':250}
    task(at,'Export')
    choose(at,'Or try fictional demo data','expenses.csv')
    assert not at.session_state['dataset']['results']
    task(at,'Explore')
    choose(at,'Aggregation','Sum')
    choose(at,'Group by','Department')
    assert at.session_state['dataset']['results']['Current exploration'].Value.sum() == 2300
    choose(at,'Or try fictional demo data','tickets.csv')
    task(at,'Explore')
    choose(at,'Group by','Category')
    assert 'Sum' not in next(w for w in at.selectbox if w.label == 'Aggregation').options
    task(at,'Dashboard')
    task(at,'Overview')
    task(at,'Excel Studio')
    choose(at,'Spreadsheet tool','Sort and filter')
    choose(at,'Spreadsheet tool','Calculated column')
    task(at,'Clean')
    task(at,'Ask Questions')
    task(at,'Export')
