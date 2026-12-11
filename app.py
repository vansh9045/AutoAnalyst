"""Streamlit presentation layer; calculations live in autoanalyst modules."""
from pathlib import Path
import json
import os
import pandas as pd
import plotly.express as px
import streamlit as st
from autoanalyst.data import activate, sheets, profile, infer_types, convert_types, commit, undo
from autoanalyst.analysis import aggregate, filter_data, monthly
from autoanalyst.cleaning import preview, imputation_lab
from autoanalyst.advanced import retention, rfm, forecast
from autoanalyst.questions import guided, execute, llm_sql
from autoanalyst.export import workbook, pdf_report, safe_frame
from autoanalyst.ui import style, welcome, guide, overview
from autoanalyst.workbench import pivot, calculated_column

st.set_page_config(page_title='AutoAnalyst', page_icon='📊', layout='wide')
style()
st.title('AutoAnalyst')
st.caption('Your data. Clear calculations. Reproducible answers. • Local by default')
if 'dataset' not in st.session_state:
    st.session_state.dataset = {}
state = st.session_state.dataset
uploaded = st.sidebar.file_uploader('Upload CSV or Excel', type=['csv', 'xlsx'])
demo = st.sidebar.selectbox('Or try fictional demo data', ['Choose a file', 'sales.xlsx', 'expenses.csv', 'tickets.csv', 'monthly.csv'])
content = uploaded.getvalue() if uploaded else None
filename = uploaded.name if uploaded else None
if not uploaded and demo != 'Choose a file':
    filename = demo
    content = (Path(__file__).parent / 'demo_data' / demo).read_bytes()
if content is None:
    welcome()
    st.info('Upload a CSV/XLSX file or choose a demo to begin. Cleaning is optional.')
    st.markdown('**1. Understand** your columns → **2. Choose a task** → **3. Verify and export**')
    st.stop()
try:
    sheet = st.sidebar.selectbox('Excel sheet', sheets(content), key='sheet_'+filename) if filename.lower().endswith('.xlsx') else None
    activate(state, content, filename, sheet)
except Exception as error:
    st.error(f'Unable to read file: {error}')
    st.stop()
prefix = state['signature'][:12]
df = state['current']
st.sidebar.caption(f'{filename} • {sheet or "CSV"}')
task = st.sidebar.radio('Choose a task', ['Overview', 'Understand', 'Explore', 'Clean', 'Dashboard', 'Excel Studio', 'Ask Questions', 'Export'], key=prefix+'task')
guide(task)
if st.sidebar.button('Undo last change', disabled=not state['undo']):
    undo(state)
    st.rerun()
with st.sidebar.expander('Original data (always available)'):
    st.dataframe(state['original'].head(30))


def save_result(name, result, definition, filters=None, sql=None):
    state['results'][name] = result
    state['metadata'][name] = {'Metric definition': definition, 'Filters': filters or {}, 'SQL': sql}


def show_result(result, definition, group=None):
    st.caption(definition)
    if group and 'Value' in result and not result.empty:
        chart = result.copy()
        chart[group] = chart[group].astype('string').fillna('(missing)')
        st.plotly_chart(px.bar(chart, x=group, y='Value'), width='stretch')
    st.dataframe(result, width='stretch')


try:
    if task == 'Overview':
        overview(df)

    elif task == 'Excel Studio':
        st.subheader('Excel Studio')
        st.caption('Build spreadsheet skills on your own data. Every saved result is included in your Excel export.')
        tool = st.selectbox('Spreadsheet tool', ['Pivot table','Calculated column','Sort and filter'])
        nums = list(df.select_dtypes('number').columns)
        if tool == 'Pivot table':
            if len(df.columns) < 2:
                st.info('A two-way pivot needs at least two columns.')
            else:
                row = st.selectbox('Pivot rows', list(df.columns))
                column = st.selectbox('Pivot columns', [c for c in df if c != row])
                operation = st.selectbox('Pivot aggregation', ['Count'] + (['Sum','Average','Median'] if nums else []))
                measure = st.selectbox('Pivot values', nums) if operation != 'Count' else None
                result = pivot(df,row,column,measure,operation)
                definition = f'{operation} of {measure or "rows"}; rows={row}; columns={column}; missing groups included; absent combinations left blank.'
                st.caption(definition)
                st.dataframe(result,hide_index=True,width='stretch')
                if len(result) and len(result.columns) > 1:
                    st.plotly_chart(px.imshow(result.set_index(row),aspect='auto',color_continuous_scale='Teal',title='Pivot heatmap'),width='stretch')
                if st.button('Save pivot to export'):
                    save_result('Pivot table',result,definition)
                    st.success('Pivot saved. Open Export to download your workbook.')
        elif tool == 'Calculated column':
            st.info('Like an Excel formula: combine two numeric columns. Division by zero stays missing. Existing columns are never overwritten.')
            if not nums:
                st.info('Convert a measure to Number in Understand to use calculated columns.')
            else:
                left = st.selectbox('First numeric column',nums)
                operation = st.selectbox('Calculation',['Add','Subtract','Multiply','Divide'])
                right = st.selectbox('Second numeric column',nums)
                name = st.text_input('New column name','Calculated value')
                candidate = calculated_column(df,name,left,operation,right)
                st.caption(f'Formula: {name} = {left} {operation.lower()} {right}')
                st.dataframe(candidate.head(20),width='stretch')
                approved = st.checkbox('I reviewed this calculated column')
                if st.button('Add calculated column',disabled=not approved):
                    commit(state,candidate,f'Calculated column: {name} = {left} {operation} {right}')
                    st.success('Column added. Undo is available in the sidebar; choose another tool to continue.')
        else:
            search_col = st.selectbox('Search column',list(df.columns))
            query = st.text_input('Contains text (case insensitive)')
            order = st.selectbox('Sort by',list(df.columns))
            descending = st.checkbox('Descending order')
            visible = st.multiselect('Visible columns',list(df.columns),default=list(df.columns))
            result = df[df[search_col].astype('string').str.contains(query,case=False,regex=False,na=False)] if query else df
            result = result.sort_values(order,ascending=not descending,na_position='last')[visible]
            st.caption(f'{len(result):,} matching rows. This view does not change your source data.')
            st.dataframe(result,width='stretch',hide_index=True)
            if st.button('Save table view to export',disabled=not visible):
                save_result('Spreadsheet view',result,f'Sort {order}; descending={descending}; columns={visible}',{'Search column':search_col,'Contains':query})
                st.success('Table view saved to Export.')

    elif task == 'Understand':
        a,b,c = st.columns(3)
        a.metric('Rows', len(df)); b.metric('Columns', len(df.columns)); c.metric('Exact duplicate rows', int(df.duplicated().sum()))
        st.dataframe(df.head(100), width='stretch')
        st.dataframe(profile(df), width='stretch')
        st.subheader('Correct types and assign column roles')
        st.caption('Text is the safe default for IDs. Date parsing is explicit. Numeric conversion accepts comma thousands separators and dot decimals.')
        spec = pd.DataFrame({'Column': df.columns, 'Type': ['Number' if pd.api.types.is_numeric_dtype(df[c]) else 'Date' if pd.api.types.is_datetime64_any_dtype(df[c]) else 'Text' for c in df],
                             'Role': [state.get('roles', {}).get(c, 'Unassigned') for c in df]})
        spec = st.data_editor(spec, hide_index=True, disabled=['Column'],
            column_config={'Type': st.column_config.SelectboxColumn(options=['Text','Number','Date'], required=True),
                           'Role': st.column_config.SelectboxColumn(options=['Unassigned','ID','Category','Date','Measure'], required=True)}, key=prefix+'schema')
        dayfirst = st.radio('Ambiguous dates such as 03/04/2025', ['Month first (March 4)', 'Day first (3 April)']) == 'Day first (3 April)'
        base = st.selectbox('Convert from', ['Current data', 'Original data'])
        candidate = convert_types(df if base == 'Current data' else state['original'], dict(zip(spec.Column,spec.Type)), dayfirst)
        invalid = {c: int(((df if base == 'Current data' else state['original'])[c].notna() & candidate[c].isna()).sum()) for c in df}
        st.write('Values that would become missing:', {k:v for k,v in invalid.items() if v})
        st.dataframe(candidate.head(10))
        confirm = st.checkbox('I reviewed the conversion preview')
        if st.button('Apply types and roles', disabled=not confirm):
            commit(state, candidate, f'Type conversion: {dict(zip(spec.Column,spec.Type))}; dayfirst={dayfirst}; source={base}')
            state['roles'] = dict(zip(spec.Column,spec.Role))
            st.rerun()

    elif task == 'Clean':
        st.subheader('Preview → confirm → apply')
        action = st.selectbox('Operation', ['Remove duplicates','Trim whitespace','Standardize categories','Convert currency/numbers','Fill missing (explicit value)','Drop rows with missing','Flag outliers (IQR)'])
        cols = st.multiselect('Columns', list(df.columns))
        fill = st.text_input('Explicit fill value', 'Unknown') if action == 'Fill missing (explicit value)' else 'Unknown'
        if action == 'Fill missing (explicit value)':
            st.warning('Unknown revenue or stock is not zero. Fill only when your business rule justifies the value.')
        candidate, affected = preview(df, action, cols, fill)
        st.metric('Affected rows', affected)
        common = df.index.intersection(candidate.index)
        changed = pd.Series(False, index=common)
        for col in df:
            changed |= df.loc[common,col].astype('string').fillna('<NA>').ne(candidate.loc[common,col].astype('string').fillna('<NA>'))
        for col in candidate.columns.difference(df.columns):
            changed |= candidate.loc[common,col].astype(bool)
        examples = list(df.index.difference(candidate.index)) + list(changed[changed].index)
        examples = examples[:20] or list(df.index[:20])
        left,right = st.columns(2)
        left.write('Before — affected row examples'); left.dataframe(df.loc[examples])
        right.write('After — removed rows are omitted'); right.dataframe(candidate.loc[candidate.index.intersection(examples)])
        approved = st.checkbox('Confirm this change after reviewing the preview')
        if st.button('Apply cleaning', disabled=not approved or (not cols and action != 'Remove duplicates')):
            commit(state, candidate, f'{action}; columns={cols}; affected rows={affected}' + (f'; fill={fill}' if action == 'Fill missing (explicit value)' else ''))
            st.rerun()
        st.dataframe(pd.DataFrame(state['history']))
        st.subheader('Cleaning Lab — compare, never auto-fill')
        labcols = st.multiselect('Numeric columns to evaluate', list(df.select_dtypes('number').columns))
        if st.button('Compare mean, median and KNN', disabled=not labcols):
            scores = imputation_lab(df, labcols)
            st.dataframe(scores)
            st.info(f'{scores.iloc[0].Method} has the lowest normalized RMSE on this seeded 20% masked-value trial. Lower is better. Scaling is fitted after masking. Missingness in real data may differ; this is not permission to fill business-critical values.')
            save_result('Imputation comparison', scores, f'Masked known values; seed 42; columns={labcols}; standardized errors')

    elif task in ('Explore', 'Dashboard'):
        st.subheader(task)
        numeric = list(df.select_dtypes('number').columns)
        dates = list(df.select_dtypes('datetime').columns)
        categories = st.multiselect('Filter columns', list(df.columns), key=prefix+'filtercols')
        filters = {col: st.multiselect(f'Include {col}', sorted(df[col].dropna().astype(str).unique()), key=prefix+'filter'+col) for col in categories}
        date = st.selectbox('Date column (optional)', ['None']+dates)
        start = end = None
        if date != 'None' and df[date].notna().any():
            start = st.date_input('From', df[date].min().date())
            end = st.date_input('Through', df[date].max().date())
            if start > end:
                st.error('Start date must be before end date.'); st.stop()
        filtered = filter_data(df, filters, None if date == 'None' else date, start, end)
        provenance = {'Categories': filters, 'Date column': date, 'From': str(start), 'Through': str(end)}
        st.write('Active filters:', provenance)
        st.caption(f'{len(filtered):,} of {len(df):,} rows included')
        operations = ['Count','Distinct count','Percentage'] + (['Sum','Average','Median'] if numeric else [])
        if not numeric:
            st.info('No numeric measures are available. Counts, distinct counts, percentages and category breakdowns still work. Convert a column in Understand to enable numeric calculations.')
        op = st.selectbox('Aggregation', operations)
        group = st.selectbox('Group by', list(df.columns))
        measure = st.selectbox('Measure', list(df.columns) if op == 'Distinct count' else numeric) if op not in ('Count','Percentage') else None
        top = st.number_input('Top categories (0 = all)', min_value=0, value=0, step=1)
        result, definition = aggregate(filtered, group, op, measure)
        if top:
            result = result.sort_values('Value', ascending=False).head(top)
            definition += f' Showing top {top} groups.'
        show_result(result, definition, group)
        save_result('Current exploration', result, definition, provenance)
        if task == 'Dashboard':
            st.subheader('Business analyses')
            if not dates:
                st.info('Choose and convert a date column in Understand to enable time trends, retention, RFM and forecasting.')
            else:
                d = st.selectbox('Business date', dates)
                customer = st.selectbox('Customer ID (optional)', ['None']+list(df.columns))
                m = st.selectbox('Business measure', numeric) if numeric else None
                mode = st.selectbox('Analysis', ['Monthly trend / period change','Customer retention','RFM','Forecast'])
                ready = (mode == 'Customer retention' and customer != 'None') or (mode in ('Monthly trend / period change','Forecast') and bool(m)) or (mode == 'RFM' and customer != 'None' and bool(m))
                if not ready:
                    st.info('Retention needs a customer ID. RFM needs a customer ID and numeric measure. Trends and forecasting need a numeric measure.')
                if st.button('Run business analysis', disabled=not ready):
                    if mode == 'Customer retention':
                        out = retention(filtered,d,customer)
                        definition = f'Monthly cohorts from first observed {d}; unique {customer} active / cohort size. Unobserved cohort ages are omitted.'
                    elif mode == 'RFM':
                        out = rfm(filtered,d,customer,m)
                        definition = f'Recency at max filtered {d}+1 day; frequency counts rows (assumes one row per transaction); monetary sums {m}; customer={customer}.'
                    elif mode == 'Forecast':
                        out,scores,backtest = forecast(filtered,d,m)
                        st.dataframe(scores); st.dataframe(backtest)
                        definition = f'Monthly sum of {m} by {d}; expanding-window one-step MAE backtest; best of linear trend and last-month baseline; 3-month extrapolation, no uncertainty intervals.'
                        save_result('Forecast scores',scores,definition,provenance)
                        save_result('Forecast backtest',backtest,definition,provenance)
                    else:
                        out = monthly(filtered,d,m)
                        definition = f'Monthly sum of {m} by {d}; change=(current/previous-1)*100; zero previous or missing months yield undefined change.'
                        st.plotly_chart(px.line(out,x='Month',y='Value',markers=True), width='stretch')
                    show_result(out,definition)
                    save_result(mode,out,definition,provenance)

    elif task == 'Ask Questions':
        st.info('SQL reads the current dataset as table data. Explore filters do not apply here. Results are limited to 10,000 rows.')
        st.dataframe(profile(df))
        question = st.text_input('Guided question', placeholder='total Amount by Department')
        if st.button('Build guided SQL'):
            st.session_state[prefix+'sql'] = guided(question, df.columns, df)
        if os.getenv('AUTOANALYST_LLM_URL'):
            consent = st.checkbox('Send my question and column names/types to the configured LLM provider')
            if st.button('Suggest SQL with LLM', disabled=not consent):
                st.session_state[prefix+'sql'] = llm_sql(question,df)
        sql = st.text_area('Read-only SQL (review before executing)', value='SELECT * FROM data LIMIT 20', key=prefix+'sql')
        if st.button('Execute SQL'):
            result = execute(df,sql)
            st.code(sql,language='sql'); st.dataframe(result)
            save_result('SQL result',result,'Read-only SQLite query over current data; no Explore filters',sql=sql)

    elif task == 'Export':
        st.caption('Workbook includes current data, original data, results, cleaning history and provenance. CSV contains current data only. Formula-like text is escaped for spreadsheet safety.')
        st.write('Saved results:', list(state['results']))
        st.json(state['metadata'])
        st.download_button('Download cleaned CSV',safe_frame(df).to_csv(index=False).encode('utf-8-sig'),'autoanalyst_cleaned.csv','text/csv')
        st.download_button('Download Excel workbook',workbook(state),'autoanalyst_results.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        st.download_button('Download short PDF report',pdf_report(state),'autoanalyst_report.pdf','application/pdf')
        st.download_button('Download provenance JSON',json.dumps({'source':state['filename'],'sheet':state['sheet'],'history':state['history'],'analyses':state['metadata']},default=str,indent=2),'provenance.json','application/json')
except (ValueError, TypeError, KeyError) as error:
    st.error(str(error))
except Exception as error:
    st.error(f'This operation could not finish: {error}')
