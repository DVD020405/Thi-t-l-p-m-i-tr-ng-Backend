"""Negative tests ensure ref/schema/example failures cannot be reported as PASS."""
import copy
import unittest

import yaml

from contract_check import SPEC, check


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = yaml.safe_load(SPEC.read_text(encoding="utf-8-sig"))

    def test_original_contract(self):
        result = check(copy.deepcopy(self.spec))
        self.assertGreater(result["examples"], 100)

    def test_broken_schema_ref(self):
        spec = copy.deepcopy(self.spec)
        media = spec["paths"]["/api/v1/access/me"]["get"]["responses"]["200"]["content"]["application/json"]
        media["schema"]["$ref"] = "#/components/schemas/DoesNotExist"
        with self.assertRaisesRegex(ValueError, "Unresolved ref"):
            check(spec)

    def test_remote_ref_rejected(self):
        spec = copy.deepcopy(self.spec)
        spec["components"]["schemas"]["Unexpected"] = {"$ref": "https://example.invalid/schema"}
        with self.assertRaisesRegex(ValueError, "Only local refs"):
            check(spec)

    def test_invalid_example(self):
        spec = copy.deepcopy(self.spec)
        sample = spec["paths"]["/api/v1/access/me"]["get"]["responses"]["200"]["content"]["application/json"]
        sample["examples"]["syntheticSuccess"]["value"]["userId"] = "not-a-uuid"
        with self.assertRaisesRegex(ValueError, "userId"):
            check(spec)

    def test_missing_request_example(self):
        spec = copy.deepcopy(self.spec)
        body = spec["paths"]["/api/v1/intake/batches/{batchId}/submit"]["post"]["requestBody"]
        del body["content"]["application/json"]["examples"]
        with self.assertRaisesRegex(ValueError, "Missing examples"):
            check(spec)

    def test_problem_status_matches_http(self):
        spec = copy.deepcopy(self.spec)
        media = spec["paths"]["/api/v1/access/me"]["get"]["responses"]["400"]["content"]["application/problem+json"]
        media["examples"]["syntheticError"]["value"]["status"] = 401
        with self.assertRaisesRegex(ValueError, "Problem status mismatch"):
            check(spec)


if __name__ == "__main__":
    unittest.main()
