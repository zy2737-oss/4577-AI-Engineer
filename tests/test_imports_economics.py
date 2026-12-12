"""Input, evaluation-eligibility and business arithmetic regression tests."""
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from xml.sax.saxutils import escape

from relay.imports import parse_questions, TEMPLATE
from relay.economics import calculate
from relay.study import declaration, exposure
from relay import live
from relay.review import can_save_choice, create_session, record, estimate


def workbook(headers, row, formula=False):
    # Minimal OOXML test fixture; no external files or spreadsheet application needed.
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Questions" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        rows=[]
        for i,values in enumerate((headers,row),1):
            cells=[]
            for j,v in enumerate(values):
                ref=f'{chr(65+j)}{i}'
                cells.append(f'<c r="{ref}"><f>1+1</f><v>2</v></c>' if formula and i==2 and j==2 else f'<c r="{ref}" t="inlineStr"><is><t>{escape(v)}</t></is></c>')
            rows.append(f'<row r="{i}">'+''.join(cells)+'</row>')
        z.writestr('xl/worksheets/sheet1.xml','<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><dimension ref="A1:C2"/><sheetData>'+''.join(rows)+'</sheetData></worksheet>')
    return buf.getvalue()


class ImportTests(unittest.TestCase):
    def test_question_file_in_saved_run_importer(self):
        from relay.workspace import parse_saved_run
        rows=parse_questions(TEMPLATE.encode(),'questions.csv')
        for data in (rows, {'questions':rows}):
            with self.assertRaisesRegex(ValueError,'Upload my own questions'):
                parse_saved_run(json.dumps(data))
        for data in ('null','42','"text"','{broken'):
            with self.assertRaises(ValueError):
                parse_saved_run(data)
        from relay.published_benchmark import benchmark_run
        run=benchmark_run()
        self.assertEqual(parse_saved_run(json.dumps(run)),run)

    def test_csv_defaults_and_excel_equivalence(self):
        rows=parse_questions(TEMPLATE.encode(),'questions.csv')
        self.assertEqual(rows[0]['steps'],'Unclassified')
        xlsx=workbook(['report_id','question','excerpt'],[rows[0][k] for k in ('report_id','question','excerpt')])
        self.assertEqual(parse_questions(xlsx,'questions.xlsx'),rows)
        self.assertEqual(parse_questions(b'\xef\xbb\xbf'+TEMPLATE.encode(),'questions.csv'),rows)

    def test_invalid_rows_labels_duplicates_and_formulas(self):
        for body in ('report_id,question,excerpt\nr,,source\n',
                     'report_id,question,excerpt,answer\nr,q,s,4\n',
                     TEMPLATE+TEMPLATE.split('\n')[1]+'\n'):
            with self.assertRaises(ValueError):
                parse_questions(body.encode(),'q.csv')
        with self.assertRaisesRegex(ValueError,'formulas'):
            parse_questions(workbook(['report_id','question','excerpt'],['r','q','s'],True),'q.xlsx')
        with self.assertRaises(ValueError):
            parse_questions(b'broken','q.xlsx')

    def test_csv_row_limit(self):
        with self.assertRaisesRegex(ValueError,'350'):
            parse_questions(('report_id,question,excerpt\n'+''.join(f'r{i},q,s\n' for i in range(351))).encode(),'q.csv')

    def test_formal_evaluation_declaration_and_exposure(self):
        rows=parse_questions(TEMPLATE.encode(),'q.csv')
        with tempfile.TemporaryDirectory() as d, patch.object(live,'RUNS',Path(d)):
            with self.assertRaises(ValueError): declaration(rows,Path(d),False)
            study=declaration(rows,Path(d),True)
            run=dict(mode='live',questions=rows,settings=dict(purpose='holdout',study=study))
            self.assertTrue(can_save_choice(run))
            Path(d,'comparison-pilot.json').write_text(json.dumps(dict(questions=rows,settings={'purpose':'pilot'})))
            self.assertFalse(can_save_choice(run))
            renamed=[dict(rows[0],report_id='renamed',id='another-id')]
            self.assertTrue(exposure(renamed,Path(d)))
            with self.assertRaises(ValueError): declaration(renamed,Path(d),True)

    def test_formal_study_is_saved_and_resumable(self):
        from test_workflow import Responses
        rows=parse_questions(TEMPLATE.encode(),'q.csv')
        with tempfile.TemporaryDirectory() as d, patch.object(live,'RUNS',Path(d)):
            study=declaration(rows,Path(d),True)
            client=SimpleNamespace(responses=Responses())
            path=Path(d,'comparison-test.json')
            run=live.run_comparison(client,rows,'holdout',path,study=study)
            self.assertEqual(run['settings']['study'],study)
            live.run_comparison(client,rows,'holdout',path,study=study)
            self.assertEqual(len(client.responses.calls),3)
            session=create_session(run,1)
            for qid in session['aliases']:
                record(session,qid,dict.fromkeys(live.MODELS,'Correct'),'test','5 %','test only')
            report=estimate(run,session)
            self.assertNotIn('Practice run',report['decision'])
            self.assertEqual(report['selected'],'Astra')

class ProductUITests(unittest.TestCase):
    def test_formal_upload_requires_confirmation_and_displays_template(self):
        from streamlit.testing.v1 import AppTest
        from relay import workspace
        import streamlit as st
        upload=SimpleNamespace(name="questions.csv",getvalue=lambda:TEMPLATE.encode())
        original=st.file_uploader
        def file_input(label,*args,**kwargs):
            if label=="Upload questions and report excerpts":
                return upload
            return original(label,*args,**kwargs)
        with tempfile.TemporaryDirectory() as d, patch.object(live,'RUNS',Path(d)), patch.object(workspace,'RUNS',Path(d)), patch.object(st,'file_uploader',side_effect=file_input):
            app=AppTest.from_file(str(live.ROOT/'app.py'), default_timeout=30).run()
            app.sidebar.radio[0].set_value('Evaluation').run()
            next(w for w in app.selectbox if w.label=='Question set').set_value('Upload my own questions').run()
            next(w for w in app.radio if w.label=='Evaluation purpose').set_value('Formal evaluation').run()
            self.assertFalse(list(app.exception))
            self.assertFalse(any(b.label=='Run evaluation' for b in app.button))
            next(w for w in app.checkbox if w.label.startswith('These reports')).check().run()
            self.assertTrue(any(b.label=='Run evaluation' for b in app.button))
            self.assertFalse(list(app.exception))

    def test_savings_inputs_render_and_zero_volume(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(live.ROOT/'app.py'), default_timeout=30).run()
        next(w for w in app.number_input if w.label=='Questions per month').set_value(0).run()
        self.assertFalse(list(app.exception))
        tables=[w.value for w in app.dataframe if 'Initial payback (months)' in w.value.columns]
        self.assertEqual(len(tables),1)
        self.assertTrue(tables[0]['Initial payback (months)'].isna().all())


class EconomicsTests(unittest.TestCase):
    def test_payback_and_recurring_reserve(self):
        result=calculate({'cheap':1.,'reference':10.},100,20,10000,3.,60.,3,11.)
        row=result['rows'][0]
        self.assertEqual(result['review_labor_cost'],60)
        self.assertEqual(row['monthly_gross_savings'],900)
        self.assertAlmostEqual(row['payback_months'],71/900)
        self.assertAlmostEqual(row['monthly_savings_after_review_reserve'],900-71/3)

    def test_no_savings_unknown_initial_and_cache(self):
        result=calculate({'cheap':10.,'reference':10.},100,1,0,1,60,3,None)
        self.assertIsNone(result['rows'][0]['payback_months'])
        self.assertIsNone(result['initial_investment'])
        cached=calculate({'cheap':1.,'reference':10.},100,0,1000,0,0,1,0)
        self.assertEqual(cached['rows'][0]['payback_months'],0)
        self.assertEqual(cached['rows'][0]['monthly_savings_after_review_reserve'],79)
        with self.assertRaises(ValueError): calculate({'a':float('nan')},1,0,0,0,0,1,0)
