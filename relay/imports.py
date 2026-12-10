"""Read analyst question tables without importing answer keys or evaluating formulas."""
import csv
import hashlib
import io
import json
import zipfile

REQUIRED = {'report_id', 'question', 'excerpt'}
OPTIONAL = {'id', 'steps'}
TEMPLATE = 'report_id,question,excerpt\nexample-report-2026,What was revenue growth?,"Revenue was USD 120 million in 2026 and USD 100 million in 2025."\n'


def parse_questions(content, filename):
    if len(content) > 5_000_000:
        raise ValueError('Upload at most 5 MB of question data.')
    suffix = filename.lower().rsplit('.',1)[-1]
    if suffix == 'json':
        data = json.loads(content)
        rows = data['questions'] if isinstance(data,dict) else data
        if not isinstance(rows,list):
            raise ValueError('Expected an array of question records.')
        table = rows
    elif suffix == 'csv':
        try:
            reader = csv.reader(io.StringIO(content.decode('utf-8-sig')))
            headers = next(reader)
            table = _table(headers, reader)
        except (UnicodeError, StopIteration, csv.Error) as exc:
            raise ValueError('Use a nonempty UTF-8 CSV with a header row.') from exc
    elif suffix == 'xlsx':
        from openpyxl import load_workbook
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                if sum(item.file_size for item in archive.infolist()) > 50_000_000:
                    raise ValueError('Expanded workbook exceeds 50 MB.')
            book = load_workbook(io.BytesIO(content), read_only=True, data_only=False, keep_links=False)
            try:
                sheet = book.worksheets[0]
                if sheet.max_row and sheet.max_row > 351:
                    raise ValueError('The first sheet must contain at most 350 question rows plus its header.')
                if sheet.max_column and sheet.max_column > 5:
                    raise ValueError('Use only the supported five columns on the first sheet.')
                cells = sheet.iter_rows(max_row=352, max_col=5)
                first = next(cells)
                headers = [c.value for c in first]
                while headers and headers[-1] is None:
                    headers.pop()
                def values():
                    for row in cells:
                        if any(c.data_type == 'f' for c in row):
                            raise ValueError('Replace spreadsheet formulas with plain text before importing.')
                        yield [c.value for c in row[:len(headers)]]
                table = _table(headers, values())
            finally:
                book.close()
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError('Upload a valid .xlsx workbook with a populated first sheet and plain-text cells.') from exc
    else:
        raise ValueError('Choose a CSV, XLSX or JSON file.')
    if not 1 <= len(table) <= 350:
        raise ValueError('Import between 1 and 350 questions.')
    result = []
    for line,row in enumerate(table,2):
        if not isinstance(row,dict) or not REQUIRED <= set(row) or set(row) - REQUIRED - OPTIONAL:
            raise ValueError(f'Row {line}: use report_id, question, excerpt; optionally id and steps. Remove answer columns.')
        cleaned = {k: str(v).strip() if v is not None else '' for k,v in row.items()}
        if any(not cleaned[k] for k in REQUIRED):
            raise ValueError(f'Row {line}: report_id, question and excerpt must be filled in.')
        identity = json.dumps([cleaned[k] for k in sorted(REQUIRED)],ensure_ascii=False)
        cleaned['id'] = cleaned.get('id') or 'upload-' + hashlib.sha256(identity.encode()).hexdigest()[:20]
        cleaned['steps'] = cleaned.get('steps') or 'Unclassified'
        if cleaned['steps'] not in ('One step','Multi-step','Unclassified'):
            raise ValueError(f'Row {line}: steps must be One step, Multi-step or Unclassified.')
        if len(cleaned['question'])+len(cleaned['excerpt']) > 40000:
            raise ValueError(f'Row {line}: source and question exceed 40,000 characters.')
        result.append(cleaned)
    if len({r['id'] for r in result}) != len(result):
        raise ValueError('Duplicate question IDs or duplicate question rows. Use unique questions/IDs.')
    return result


def _table(headers, rows):
    headers = [str(h).strip() if h is not None else '' for h in headers]
    if len(set(headers)) != len(headers) or not REQUIRED <= set(headers) or set(headers)-REQUIRED-OPTIONAL:
        raise ValueError('Headers must be report_id, question, excerpt; optional id and steps. No answer columns.')
    result=[]
    for line,row in enumerate(rows,2):
        if not any(v is not None and str(v).strip() for v in row):
            continue
        if len(row)!=len(headers):
            raise ValueError(f'Row {line}: the number of cells does not match the header.')
        result.append(dict(zip(headers,row)))
        if len(result)>350:
            raise ValueError('Import at most 350 questions.')
    return result
