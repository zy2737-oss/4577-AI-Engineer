"""Streamlit blind review, stored locally under ignored runs/."""
import json
from pathlib import Path
import streamlit as st
from .review import create_session, validate, fingerprint, check_session, record, save, estimate


def render(run):
    latest = validate(run)
    st.info('Blind review · simulated data' if run['mode'] == 'fixture' else 'Blind review · live responses')
    path = Path(__file__).resolve().parents[1] / 'runs' / ('review-' + fingerprint(run) + '.json')
    if path.exists():
        session = json.loads(path.read_text())
        check_session(run, session)
    else:
        size = st.number_input('Number of matching answers to audit', min_value=0, value=5)
        seed = st.number_input('Sampling seed', min_value=0, value=4577)
        if not st.button('Freeze review queue'):
            st.stop()
        session = create_session(run, int(size), int(seed))
        save(path, session)
        st.rerun()
    st.caption(f"Required: {len(session['required'])} · Random audit: {len(session['sampled'])}/{len(session['agreements'])} · Reviewed: {len(session['reviews'])}")
    questions = {q['id']: q for q in run['questions']}
    queue = list(session['aliases'])
    if queue:
        qid = st.selectbox('Review question', queue)
        q = questions[qid]
        st.write(q['question'])
        st.text(q['excerpt'])
        st.caption('Independently calculate the answer from the report. Equivalent numerical answers must receive the same verdict.')
        aliases = session['aliases'][qid]
        previous = session['reviews'].get(qid, {})
        with st.form('review-' + qid):
            reviewer = st.text_input('Reviewer', value=previous.get('reviewer', ''))
            answer = st.text_input('Independent answer and unit', value=previous.get('answer', ''))
            evidence = st.text_area('Source evidence and calculation', value=previous.get('evidence', ''))
            grades = {}
            options = ['Unresolved', 'Correct', 'Wrong']
            for alias, tier in aliases.items():
                a = latest[qid, tier]
                st.write('Answer ' + alias)
                st.code(a.error or a.response or 'Empty response', language=None)
                grades[tier] = st.selectbox('Verdict ' + alias, options, index=options.index(previous.get('grades', {}).get(tier, 'Unresolved')))
            if st.form_submit_button('Save review'):
                try:
                    record(session, qid, grades, reviewer, answer, evidence)
                    save(path, session)
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
    with st.expander('Decision report and export (reveals model identities)'):
        floor = st.slider('Required accuracy (%)', 0, 100, 90)
        loss = st.slider('Allowed loss (percentage points)', 0, 30, 5)
        result = estimate(run, session, floor / 100, loss / 100)
        st.write(result['decision'])
        if result['rows']:
            st.dataframe(result['rows'], hide_index=True)
        st.caption('Conservative one-sided bounds assume independent source reports and correct human verdicts. Small runs may remain inconclusive. Cost per correct is a point estimate; review labor is excluded. Normalization uses exact unit conversion without answer-key precision.')
        st.download_button('Export review and sampling manifest', json.dumps(session, indent=2), 'review.json')
        st.download_button('Export decision report', json.dumps(result, indent=2), 'decision.json')
