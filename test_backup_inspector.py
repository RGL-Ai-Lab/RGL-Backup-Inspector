import unittest
from copy import deepcopy
from backup_inspector import inspect
S={"id":"a"*64,"tree":"b"*64,"hostname":"example-host","tags":["daily"],"paths":["/example"],"time":"2026-01-01T00:01:00+00:00"}
U={"LoadState":"loaded","ActiveState":"inactive","Result":"success","ExecMainCode":"1","ExecMainStatus":"0","InvocationID":"c"*32,"ExecMainStartTimestamp":"2026-01-01T00:00:00+00:00","ExecMainExitTimestamp":"2026-01-01T00:02:00+00:00"}
NOW=1767225780
class Tests(unittest.TestCase):
    def run_case(self,changes=None,snap=None,age=3600):
        return inspect([deepcopy(S) if snap is None else snap],{**U,**(changes or {})},"example-host","daily",["/example"],NOW,age)
    def test_good(self):
        r=self.run_case();self.assertEqual(r["status"],"CORRELATED");self.assertFalse(r["restore_tested"])
    def test_partial(self):self.assertEqual(self.run_case({"ExecMainStatus":"3"})["status"],"FAILED")
    def test_failed(self):self.assertEqual(self.run_case({"Result":"exit-code"})["status"],"FAILED")
    def test_running(self):self.assertEqual(self.run_case({"ActiveState":"activating"})["status"],"RUNNING")
    def test_missing_invocation(self):self.assertEqual(self.run_case({"InvocationID":""})["status"],"UNKNOWN")
    def test_wrong_path(self):self.assertEqual(self.run_case(snap={**S,"paths":["/other"]})["status"],"UNKNOWN")
    def test_wrong_host(self):self.assertEqual(self.run_case(snap={**S,"hostname":"other"})["status"],"UNKNOWN")
    def test_invalid_tree(self):self.assertEqual(self.run_case(snap={**S,"tree":"bad"})["status"],"UNKNOWN")
    def test_mismatch(self):self.assertEqual(self.run_case(snap={**S,"time":"2025-12-31T23:59:00Z"})["status"],"MISMATCH")
    def test_stale(self):self.assertEqual(self.run_case(age=30)["status"],"STALE")
    def test_signal(self):self.assertEqual(self.run_case({"ExecMainCode":"2"})["status"],"UNKNOWN")
    def test_missing_service(self):self.assertEqual(self.run_case({"LoadState":"not-found"})["status"],"UNKNOWN")
if __name__=="__main__":unittest.main()
