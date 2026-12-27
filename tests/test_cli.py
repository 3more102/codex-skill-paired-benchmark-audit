import itertools,json,pathlib,subprocess,sys,tempfile,unittest
from fractions import Fraction
ROOT=pathlib.Path(__file__).resolve().parents[1]
SCRIPT=ROOT/".agents/skills/paired-benchmark-audit/scripts/audit.py"
GOOD=(ROOT/"examples/paired_positive.csv").read_text()
BAD=(ROOT/"examples/paired_regression.csv").read_text()
H=GOOD.splitlines()[0]+"\n"
class TestAudit(unittest.TestCase):
    def run_cli(self,data=GOOD,*extra,code=0,n=12):
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/"test.csv"
            path.write_text(data)
            r=subprocess.run([sys.executable,str(SCRIPT),str(path),"--declared-pairs",str(n),
              "--minimum-speedup","1.1","--alpha","0.05",*extra],capture_output=True,text=True)
            self.assertEqual(path.read_text(),data)
        self.assertEqual(r.returncode,code,r.stderr+r.stdout)
        return json.loads(r.stdout)
    def test_positive_exact_and_repeat(self):
        r=self.run_cli()
        self.assertEqual(r,self.run_cli())
        s=r["timing_statistics"]
        self.assertEqual(s["median_speedup"],"1.25")
        self.assertEqual(s["above_threshold"],12)
        self.assertEqual(Fraction(s["one_sided_sign_test_exact"]),Fraction(1,4096))
        self.assertEqual(r["order_counts"],{"AB":6,"BA":6})
    def test_regression_one_outlier_does_not_rescue(self):
        r=self.run_cli(BAD,code=1)
        self.assertEqual(r["timing_statistics"]["above_threshold"],1)
        self.assertTrue(r["failures"])
    def test_independent_bruteforce_sign_test(self):
        rows=[f'{i},{"AB" if i%2 else "BA"},125,{100 if i<=10 else 125},PASS,PASS' for i in range(1,13)]
        r=self.run_cli(H+"\n".join(rows)+"\n")
        oracle=sum(sum(outcomes)>=10 for outcomes in itertools.product((0,1),repeat=12))
        self.assertEqual(Fraction(r["timing_statistics"]["one_sided_sign_test_exact"]),Fraction(oracle,4096))
    def test_correctness_failure_withholds_stats(self):
        r=self.run_cli(GOOD.replace("PASS,PASS","FAIL,PASS",1),code=1)
        self.assertEqual(r["correctness_failed_pairs"],[1])
        self.assertIsNone(r["timing_statistics"])
        self.assertNotIn("paired_speedup",r["pairs"][0])
    def test_ties_are_nonwins(self):
        r=self.run_cli(GOOD,"--minimum-speedup","1.25",code=1)
        self.assertEqual(r["timing_statistics"]["equal_threshold"],12)
        self.assertEqual(r["timing_statistics"]["above_threshold"],0)
        self.assertEqual(r["timing_statistics"]["one_sided_sign_test_exact"],"1")
    def test_one_order_group_median_gate(self):
        rows=[f'{i},{"AB" if i%2 else "BA"},125,{100 if i%2 or i<=48 else 125},PASS,PASS' for i in range(1,101)]
        r=self.run_cli(H+"\n".join(rows)+"\n",n=100,code=1)
        self.assertEqual(r["failures"],["BA median below minimum practical speedup"])
    def test_missing_trial(self):
        self.assertIn("recorded 11",self.run_cli("\n".join(GOOD.splitlines()[:-1])+"\n",code=2)["reason"])
    def test_extra_trial(self):
        self.assertIn("more recorded",self.run_cli(GOOD+"13,AB,10,8,PASS,PASS\n",code=2)["reason"])
    def test_duplicate_id(self):
        self.assertIn("duplicate",self.run_cli(GOOD.replace("2,BA,","1,BA,",1),code=2)["reason"])
    def test_unbalanced_order(self):
        self.assertIn("unbalanced",self.run_cli(GOOD.replace(",BA,",",AB,"),code=2)["reason"])
    def test_unknown_order(self):
        self.assertIn("AB or BA",self.run_cli(GOOD.replace(",AB,",",X,",1),code=2)["reason"])
    def test_nonfinite(self):
        self.assertEqual(self.run_cli(GOOD.replace(",105,",",NaN,",1),code=2)["status"],"INVALID")
    def test_zero_time(self):
        self.assertIn("positive",self.run_cli(GOOD.replace(",105,",",0,",1),code=2)["reason"])
    def test_bad_check_value(self):
        self.assertIn("PASS or FAIL",self.run_cli(GOOD.replace("PASS,PASS","UNKNOWN,PASS",1),code=2)["reason"])
    def test_extra_column(self):
        self.assertIn("six columns",self.run_cli(GOOD.replace("PASS,PASS","PASS,PASS,1",1),code=2)["reason"])
    def test_wrong_header(self):
        self.assertIn("header",self.run_cli(GOOD.replace("candidate_ms","other_ms",1),code=2)["reason"])
    def test_too_few_declared_pairs(self):
        self.assertIn("6..1000",self.run_cli(GOOD,n=5,code=2)["reason"])
    def test_bad_alpha(self):
        self.assertIn("less than 0.5",self.run_cli(GOOD,"--alpha","0.5",code=2)["reason"])
    def test_bad_speedup_threshold(self):
        self.assertIn("exceed 1",self.run_cli(GOOD,"--minimum-speedup","1",code=2)["reason"])
    def test_extreme_finite_times(self):
        rows=[f'{i},{"AB" if i%2 else "BA"},1e-900,5e-901,PASS,PASS' for i in range(1,13)]
        self.assertEqual(self.run_cli(H+"\n".join(rows)+"\n")["timing_statistics"]["median_speedup"],"2")
if __name__=="__main__": unittest.main()
