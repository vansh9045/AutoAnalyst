"""SQLite authorizer is the security boundary, including for generated SQL."""
import os
import re
import sqlite3
import pandas as pd
import requests


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def guided(question, columns, frame=None):
    match = re.fullmatch(r'\s*(total|average|median|count|distinct count)\s+(.+?)\s+by\s+(.+?)\s*', question, re.I)
    if not match:
        raise ValueError('Please clarify using “total Amount by Department” or “count rows by Category”.')
    op, measure, group = match.groups()
    lookup = {str(c).casefold(): c for c in columns}
    if group.casefold() not in lookup:
        raise ValueError(f'Choose an existing grouping column; “{group}” is absent.')
    group = lookup[group.casefold()]
    if op.lower() == 'count' and measure.lower() == 'rows':
        expression = 'COUNT(*)'
    else:
        if measure.casefold() not in lookup:
            raise ValueError(f'Choose an existing measure; “{measure}” is absent.')
        resolved = lookup[measure.casefold()]
        if frame is not None and op.lower() in ('total', 'average', 'median') and not pd.api.types.is_numeric_dtype(frame[resolved]):
            raise ValueError(f'“{resolved}” is not numeric. Convert its type in Understand or choose count.')
        measure = quote(resolved)
        if op.lower() == 'median':
            raise ValueError('Use Explore → Median; this SQL editor has no median aggregate.')
        expression = f'COUNT(DISTINCT {measure})' if op.lower() == 'distinct count' else f'{dict(total="SUM", average="AVG", count="COUNT")[op.lower()]}({measure})'
    return f'SELECT {quote(group)}, {expression} AS Value FROM data GROUP BY {quote(group)}'


def execute(frame, query, limit=10000):
    if not re.match(r'^\s*(SELECT|WITH)\b', query, re.I):
        raise ValueError('Only a single read-only SELECT query is allowed.')
    with sqlite3.connect(':memory:') as connection:
        frame.to_sql('data', connection, index=False)
        connection.execute('PRAGMA query_only=ON')
        allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
        def authorize(action, arg1, arg2, database, trigger):
            if action not in allowed or (action == sqlite3.SQLITE_READ and arg1 != 'data'):
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_FUNCTION and str(arg2).lower() in ('load_extension', 'readfile', 'writefile'):
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        connection.set_authorizer(authorize)
        calls = 0
        def progress():
            nonlocal calls
            calls += 1
            return int(calls > 2000)
        connection.set_progress_handler(progress, 1000)
        try:
            cursor = connection.execute(query)
            rows = cursor.fetchmany(limit+1)
            if len(rows) > limit:
                raise ValueError(f'Result exceeds {limit:,} rows. Add a LIMIT or aggregate it.')
            return pd.DataFrame(rows, columns=[d[0] for d in cursor.description])
        except sqlite3.Error as error:
            raise ValueError(f'Query rejected or invalid: {error}') from error


def llm_sql(question, frame):
    endpoint, key, model = (os.getenv(n) for n in ('AUTOANALYST_LLM_URL', 'AUTOANALYST_LLM_KEY', 'AUTOANALYST_LLM_MODEL'))
    if not all((endpoint, key, model)):
        raise ValueError('Configure AUTOANALYST_LLM_URL, AUTOANALYST_LLM_KEY and AUTOANALYST_LLM_MODEL.')
    schema = {c: str(t) for c,t in frame.dtypes.items()}
    response = requests.post(endpoint, headers={'Authorization': f'Bearer {key}'}, json={'model': model, 'messages': [
        {'role': 'system', 'content': f'Return JSON with either sql (one SQLite SELECT over data) or clarification. Ask clarification for ambiguity or absent columns. Schema: {schema}. Never invent data. No markdown.'},
        {'role': 'user', 'content': question}], 'temperature': 0}, timeout=30)
    response.raise_for_status()
    import json
    answer = json.loads(response.json()['choices'][0]['message']['content'])
    if answer.get('clarification'):
        raise ValueError(answer['clarification'])
    return answer['sql']
