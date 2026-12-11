"""Presentation helpers for the guided workspace."""
import streamlit as st
import plotly.express as px


def style():
    st.markdown('''<style>
    .stApp {background: #10182b;}
    [data-testid="stSidebar"] {background: #18233b;}
    h1,h2,h3 {letter-spacing: -.025em;}
    [data-testid="stMetric"] {background: linear-gradient(120deg,#213653,#1b2942);
      border:1px solid #324969;border-top:3px solid #42d5bb;border-radius:14px;padding:18px;}
    .welcome {padding:28px;border:1px solid #344970;border-radius:18px;
      background:linear-gradient(115deg,#203859,#17243c);margin-bottom:24px;}
    .welcome p {color:#bdcce3;font-size:1.05rem;}
    .eyebrow {color:#53dbc2;font-weight:700;letter-spacing:.15em;font-size:.75rem;}
    .stButton > button {border-radius:9px;}
    </style>''', unsafe_allow_html=True)
    px.defaults.template = 'plotly_dark'
    px.defaults.color_discrete_sequence = ['#42d5bb','#5488ff','#b69bff','#ffca70','#ff8398']


def welcome():
    st.markdown('''<div class="welcome"><div class="eyebrow">YOUR ANALYSIS WORKSPACE</div>
    <h2>Turn a spreadsheet into a clear story.</h2>
    <p>Explore your numbers, improve data quality, and build a report you can explain.</p></div>''', unsafe_allow_html=True)
    for panel, title, text in zip(st.columns(3), ['01 · Bring your data','02 · Find your answer','03 · Share your work'],
        ['Upload CSV or Excel in the sidebar. Just exploring? Select the expenses demo.',
         'Start with Overview, then group and filter in Explore. No coding required.',
         'Build a pivot, review your results, and download an Excel workbook in Export.']):
        with panel:
            st.subheader(title)
            st.write(text)
    st.info('Try it: choose expenses.csv in the sidebar → Overview → Explore → Sum Amount by Department.')


def guide(task):
    tips = {'Overview': 'Start here: check the health of your file, then select a category and measure to see the story.',
        'Understand': 'Check IDs and dates before analysis. Select Date for a date column, review the preview, then confirm.',
        'Explore': 'Choose what to calculate (aggregation), what to calculate it on (measure), and how to split it (group).',
        'Clean': 'Choose a cleanup operation and columns. Review affected rows before confirming. Undo is in the sidebar.',
        'Dashboard': 'Use filters to focus your data. Convert a date column in Understand to unlock time-based analysis.',
        'Excel Studio': 'Practice pivot tables, calculated columns and sort/filter skills. Changes require confirmation and can be undone.',
        'Ask Questions': 'Start with a guided question such as total Amount by Department. Build SQL, review it, then execute.',
        'Export': 'Your workbook includes results saved from Explore, Dashboard and Excel Studio, with definitions and history.'}
    with st.expander('First time here? Your next step', expanded=True):
        st.write(tips[task])


def overview(frame):
    st.subheader('Data overview')
    cells = frame.size
    missing = int(frame.isna().sum().sum())
    for col, label, value in zip(st.columns(4), ['Records','Fields','Complete cells','Duplicate rows'],
        [f'{len(frame):,}',len(frame.columns),f'{(1-missing/cells)*100:.1f}%' if cells else 'N/A',int(frame.duplicated().sum())]):
        col.metric(label,value)
    st.caption('Complete cells = non-missing cells / all cells. Duplicate rows count repeated rows after their first occurrence.')
    nums = list(frame.select_dtypes('number').columns)
    cats = list(frame.select_dtypes(exclude='number').columns) or list(frame.columns)
    left,right = st.columns(2)
    with left:
        st.subheader('Category breakdown')
        group = st.selectbox('Overview category',cats)
        counts = frame[group].astype('string').fillna('(missing)').value_counts().head(10).rename_axis('Category').reset_index(name='Rows')
        st.plotly_chart(px.bar(counts,x='Rows',y='Category',orientation='h',title='Top 10 categories by row count'),width='stretch')
        with st.expander('View category counts'):
            st.dataframe(counts,hide_index=True)
    with right:
        if nums:
            st.subheader('Measure distribution')
            measure = st.selectbox('Overview measure',nums)
            st.plotly_chart(px.histogram(frame,x=measure,nbins=20,title=f'Distribution of {measure}'),width='stretch')
            st.caption('Each bar counts rows in a value range; missing values are excluded.')
        else:
            st.subheader('Text data is welcome')
            st.info('Use category counts, distinct counts and percentages in Explore. Numeric measures are optional.')
            st.dataframe(frame.head(8),hide_index=True)
    a,b = st.columns(2)
    with a:
        st.subheader('Data quality')
        quality = frame.isna().sum().rename_axis('Column').reset_index(name='Missing cells')
        st.plotly_chart(px.bar(quality,x='Column',y='Missing cells',title='Missing values by column'),width='stretch')
    with b:
        st.subheader('Suggested next steps')
        st.write('1. **Understand:** verify identifiers and date types.')
        st.write('2. **Explore:** compare categories using counts or sums.')
        st.write('3. **Excel Studio:** build a two-way pivot and calculated fields.')
        st.write('4. **Export:** download your analysis with its audit trail.')
        if missing:
            st.warning(f'{missing:,} cells are missing. Inspect them in Understand before deciding whether to clean.')
        else:
            st.success('No missing cells detected. You can go straight to analysis.')
