"""Negative control of the shared-request guard: an in-place change of self.frozen / FROZEN fails that test only."""
import sys, unittest
sys.path.insert(0, sys.argv.pop(1))
import test_run, test_relay

class Mutating(test_run.ControlTests):
    def test_a_mutates_nested_roster(self):
        self.frozen["roster"][0]["seconds"] += 1
    def test_b_sees_restored_request(self):
        self.assertEqual(self.frozen, test_run._PRISTINE)
        self.assertIs(self.frozen, test_run._FROZEN)

class RelayMutating(test_relay.RelayRequestTests):
    def test_a_mutates_relay_block(self):
        test_relay.FROZEN["stdout_relay"]["slot"] = "X"
    def test_b_sees_restored_request(self):
        self.assertEqual(test_relay.FROZEN, test_relay.PRISTINE)

loader = unittest.TestLoader()
suite = unittest.TestSuite()
for cls in (Mutating, RelayMutating):
    for name in ("test_a_mutates_nested_roster", "test_b_sees_restored_request", "test_a_mutates_relay_block"):
        if hasattr(cls, name) and name in cls.__dict__:
            suite.addTest(cls(name))
    suite.addTest(cls("test_b_sees_restored_request"))
result = unittest.TextTestRunner(verbosity=2).run(suite)
print("failures:", [(t.id(), tb.strip().splitlines()[-1]) for t, tb in result.failures])
print("errors:", len(result.errors))
