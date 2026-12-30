import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'liora-skill/scripts'))
import audit
import session
import suggest
import workflow


class Candidate(unittest.TestCase):
    def test_regression(self):
        model = suggest.Router()
        count = 0
        for name in ('targeted', 'blind-general', 'blind-pairs'):
            for row in json.loads((ROOT / 'tests/browser' / (name + '.json')).read_text()):
                self.assertEqual((model.rank(row['request']) or ['none'])[0], row['expected'])
                count += 1
        self.assertEqual(count, 298)

    def test_stages(self):
        task = 'Write a memo and calculate the average cost and export a PDF'
        stages = suggest.stages(task)
        self.assertEqual([s['guide'] for s in stages], ['analysis','communication','delivery'])
        self.assertEqual([s['after'] for s in stages], [[],[1],[2]])
        self.assertTrue(suggest.stages('Compare')[0]['review'])
        self.assertEqual(suggest.stages('Hi'), [])
        self.assertEqual(len(suggest.stages('Write an email about a video.')), 1)
        self.assertEqual([s['guide'] for s in suggest.stages('Do not repair the program, write tests')], ['verification'])
        for host in ['codex','claude','gemini','grok']:
            self.assertEqual(workflow.plan(task, host=host)['stages'], stages)

    def test_turns(self):
        log = [dict(op='set',key='room',value='A'),dict(op='set',key='length',value=30),
               dict(op='set',key='room',value='B')]
        state = session.replay(log)
        self.assertFalse(state['ready'])
        self.assertEqual(state['active'], {'length':30})
        with self.assertRaises(ValueError):
            session.replay(log+[dict(op='resolve',key='room',value='C')])
        log.extend([dict(op='resolve',key='room',value='B'),dict(op='replace',key='length',value=70),
                    dict(op='handoff',output='copy',owner='Pat')])
        state = session.replay(log)
        self.assertEqual(state['active'], {'length':70,'room':'B'})
        self.assertEqual(state['owners'], {'copy':'Pat'})
        self.assertEqual(session.replay(log+[dict(op='restore',turn=2)])['active'], {'length':30,'room':'A'})

    def test_date(self):
        source = dict(source='notice', locator='heading', value='May 9')
        def check(reply, sources):
            return audit.audit(dict(reply=reply, facts=[dict(name='date',sources=sources)]))['evidence']['date']
        for reply in ['May 8','May 9 or May 8','May 19']:
            self.assertEqual(check(reply,[source]),'mismatch')
        self.assertEqual(check('9 May',[source]),'matches observations')
        self.assertEqual(check('Room B',[source]),'missing claim')
        self.assertEqual(check('May 9',[dict(source,locator='')]),'insufficient evidence')
        self.assertEqual(check('May 9',[source,dict(source,value='May 8')]),'conflicting sources')

    def test_dimensions(self):
        paths = [str(ROOT/'examples'/name) for name in ['visits-chart.pdf','missing.pdf','visits-screen.png']]
        report = audit.audit(dict(reply='Room B has 360 seats.',lines=2,include=['36'],avoid=['seats'],
                                  files=[dict(path=p,format='pdf') for p in paths]))
        self.assertFalse(report['format'])
        self.assertEqual(report['requirements'], dict(missing=['36'],forbidden=['seats']))
        self.assertEqual(report['evidence'],'insufficient evidence')
        self.assertEqual(list(report['delivery'].values()), ['structure checked','missing or invalid','missing or invalid'])

    def test_effective_withdrawal(self):
        events=[dict(op='set',key='color',value=v) for v in ['blue','green','blue']]
        self.assertFalse(session.replay(events)['ready'])
        events.append(dict(op='withdraw',key='color'))
        self.assertEqual(session.replay(events)['active'],{})
        self.assertFalse(session.replay(events+[dict(op='restore',turn=3)])['ready'])

    def test_sources(self):
        import crosscheck
        def status(a,b):
            rows=[dict(source=k,locator='row 1',value=v) for k,v in zip('ab',[a,b])]
            return crosscheck.compare(dict(required=['a','b'],observations=rows))['status']
        self.assertEqual(status('0.03 kg','30 g'),'agreement')
        self.assertEqual(status('May 9, 2027','2026-05-09'),'conflict')
        self.assertEqual(status('February 30, 2027','2027-03-02'),'incomparable')
        self.assertEqual(status('3 kg','3 s'),'incomparable')
        self.assertEqual(status('75 ms',''),'missing')
        self.assertEqual(status('1.5 min','90 s'),'agreement')

    def test_context(self):
        source=dict(source='poster',locator='header',value='July 7')
        result=audit.audit(dict(reply='Not July 7',facts=[dict(name='date',sources=[source])]))
        self.assertEqual(result['evidence']['date'],'review context')
        self.assertEqual(result['factual_verification'],'manual review required')

    def test_compound(self):
        plan=suggest.stages('Compute the total. Write an email and then export a PDF')
        self.assertEqual([s['guide'] for s in plan], ['analysis','communication','delivery'])
        self.assertEqual(suggest.stages('Do not write a report'),[])

    def test_automatic_examples(self):
        page = (ROOT / 'liora-skill.html').read_text(encoding='utf-8')
        line = next(line for line in page.splitlines() if line.startswith('const situations='))
        examples = json.loads(line.split('=',1)[1][:-1])
        self.assertEqual(len(examples),25)
        router = suggest.Router()
        for key, title, expected, request in examples:
            with self.subTest(example=key):
                self.assertEqual(router.rank(request)[:1], [expected])
