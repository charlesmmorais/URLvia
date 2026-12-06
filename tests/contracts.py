"""Validação estática de contratos. Requer jsonschema >= 4.18 e < 5."""
from pathlib import Path
import base64
import json
import unittest
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1] / 'contracts'
TOOLS = {row['name']:row for row in json.loads((ROOT/'tools.json').read_text())['tools']}


class ContractTests(unittest.TestCase):
    def test_all_tools_have_valid_examples(self):
        seen = set()
        for path in (ROOT/'examples').glob('*.json'):
            case = json.loads(path.read_text())
            tool = TOOLS[case['tool']]
            seen.add(tool['name'])
            for key, kind in [('input','inputSchema'),('output','outputSchema')]:
                with self.subTest(path=path.name, direction=key):
                    schema = tool[kind]
                    Draft202012Validator.check_schema(schema)
                    Draft202012Validator(schema, format_checker=FormatChecker()).validate(case[key])
        self.assertEqual(seen,set(TOOLS))
    def test_plan_rejects_bad_shapes(self):
        example = json.loads((ROOT/'examples/plan.json').read_text())['input']
        validator = Draft202012Validator(TOOLS['urlvia_plan']['inputSchema'])
        for changes in [{'items':[]},{'items':[{'url':'x','option':'fail'}]},
                        {'limits':dict(example['limits'],time_ms=0)}, {'schema_version':2},
                        {'items':[{'option':'header','value':{'kind':'secret'}}]}, {'unexpected':1}]:
            with self.subTest(changes=changes):
                self.assertFalse(validator.is_valid(dict(example,**changes)))
    def test_artifact_chunk(self):
        value=json.loads((ROOT/'examples/read_artifact.json').read_text())['output']
        self.assertEqual(len(base64.b64decode(value['data'],validate=True)),value['next_offset'])


if __name__=='__main__':
    unittest.main()
