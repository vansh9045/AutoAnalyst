from io import BytesIO
import json
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import textwrap


def safe_frame(frame):
    result = frame.copy()
    for col in result.select_dtypes(include=['object', 'string']):
        result[col] = result[col].map(lambda v: "'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@')) else v)
    return result


def workbook(state):
    output = BytesIO()
    meta = {'Source filename': state['filename'], 'Selected sheet': state['sheet'], 'Column roles': state.get('roles', {}), **state['metadata']}
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        safe_frame(state['current']).to_excel(writer, sheet_name='Data', index=False)
        safe_frame(state['original']).to_excel(writer, sheet_name='Original', index=False)
        pd.DataFrame(state['history'], columns=['Step', 'Action']).to_excel(writer, sheet_name='Cleaning history', index=False)
        safe_frame(pd.DataFrame([{'Field': k, 'Value': json.dumps(v, default=str)} for k, v in meta.items()])).to_excel(writer, sheet_name='Provenance', index=False)
        for i, (name, frame) in enumerate(state['results'].items()):
            safe_frame(frame).to_excel(writer, sheet_name=f'Result {i+1}', index=False)
    return output.getvalue()


def pdf_report(state):
    output = BytesIO()
    doc = canvas.Canvas(output, pagesize=A4)
    y = 800
    lines = ['AutoAnalyst report', f'Source: {state["filename"]}', f'Sheet: {state["sheet"]}',
             f'Rows: {len(state["current"])}', json.dumps(state['metadata'], default=str),
             'Cleaning history: ' + json.dumps(state['history'])]
    for name, frame in state['results'].items():
        lines.extend([name, frame.head(20).to_string(index=False), 'Report shows up to 20 rows; workbook contains full results.'])
    for line in '\n'.join(lines).splitlines():
        for part in textwrap.wrap(line, 95) or ['']:
            if y < 50:
                doc.showPage()
                y = 800
            doc.setFont('Helvetica', 9)
            doc.drawString(40, y, part)
            y -= 13
    doc.save()
    return output.getvalue()
