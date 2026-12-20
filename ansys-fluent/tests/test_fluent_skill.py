#!/usr/bin/env python3
"""Unit tests for ansys-fluent skill helper scripts."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import build_report  # noqa: E402
import case_audit  # noqa: E402
import doe_runner  # noqa: E402
import fluent_mesh_check  # noqa: E402
import gci_check  # noqa: E402
import mesh_plan  # noqa: E402
import parse_fluent_qa  # noqa: E402
import plot_fluent_monitors  # noqa: E402
import post_visualize  # noqa: E402


class TestMeshPlan(unittest.TestCase):
    def test_external_turbulent_plan(self) -> None:
        plan = mesh_plan.compute_mesh_plan(
            rho=1.225,
            mu=1.7894e-5,
            velocity=20.0,
            length=1.0,
            target_yplus=1.0,
            growth_rate=1.2,
            flow_type="external_flat_plate",
            assumptions=["Assumed standard sea-level air"],
        )
        self.assertGreater(plan["derived"]["reynolds_number"], 1e6)
        self.assertGreater(plan["derived"]["first_layer_height_m"], 0.0)
        self.assertLess(plan["derived"]["first_layer_height_m"], 1e-3)
        self.assertIn("Schlichting", plan["formulas"]["skin_friction"])
        self.assertEqual(plan["assumptions"], ["Assumed standard sea-level air"])
        self.assertEqual(plan["warnings"], [])

    def test_buffer_layer_warning(self) -> None:
        plan = mesh_plan.compute_mesh_plan(
            rho=1.0, mu=5.13e-6, velocity=1.0, length=2.0, target_yplus=15.0, flow_type="internal_pipe"
        )
        self.assertTrue(any("buffer layer" in w for w in plan["warnings"]))


class TestFluentMeshCheck(unittest.TestCase):
    def test_discover_fluent_from_awp_root(self) -> None:
        import os
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as td:
            fake_exe = Path(td) / "fluent" / "ntbin" / "win64" / "fluent.exe"
            fake_exe.parent.mkdir(parents=True, exist_ok=True)
            fake_exe.write_text("", encoding="utf-8")
            with mock.patch.dict(os.environ, {"AWP_ROOT231": td}, clear=True):
                exe, var = fluent_mesh_check.discover_fluent_exe()
                self.assertEqual(Path(exe).resolve(), fake_exe.resolve())
                self.assertEqual(var, "AWP_ROOT231")

    def test_parse_and_gate_pass_vs_fail(self) -> None:
        good_trn = """
        256520 hexahedral cells, zone 2
        Minimum Orthogonal Quality = 5.76400e-01
        Maximum Skewness = 4.21000e-01
        Maximum Aspect Ratio = 1.85000e+01
        """
        m_good = fluent_mesh_check.parse_fluent_mesh_transcript(good_trn)
        g_good = fluent_mesh_check.evaluate_gate(m_good)
        self.assertTrue(g_good["passed"])
        self.assertEqual(m_good["cell_count"], 256520)

        bad_trn = """
        3527849 tetrahedral cells, zone 2
        Minimum Orthogonal Quality = 2.80000e-02
        Maximum Skewness = 9.72000e-01
        """
        m_bad = fluent_mesh_check.parse_fluent_mesh_transcript(bad_trn)
        g_bad = fluent_mesh_check.evaluate_gate(m_bad)
        self.assertFalse(g_bad["passed"])
        self.assertEqual(len(g_bad["failure_reasons"]), 2)

        diff = fluent_mesh_check.compare_reports({"metrics": m_good}, {"metrics": m_bad})
        self.assertAlmostEqual(diff["min_orthogonal_quality"]["delta"], 0.5484, places=4)


class TestParseFluentQA(unittest.TestCase):
    def test_monitor_fluctuation(self) -> None:
        import tempfile

        sample = '"Title"\n("iter" "p_in")\n1 100.0\n2 100.2\n3 100.1\n'
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "monitors.out"
            p.write_text(sample, encoding="utf-8")
            res = parse_fluent_qa.parse_monitor_out(p, tail_n=10)
            self.assertEqual(res["row_count"], 3)
            self.assertIn("p_in", res["tail_stats"])
            self.assertLess(res["tail_stats"]["p_in"]["tail_fluctuation_pct"], 0.5)


class TestPlotFluentMonitors(unittest.TestCase):
    def test_parse_residuals_and_monitors(self) -> None:
        import tempfile

        trn_sample = """
          iter  continuity  x-velocity  y-velocity     energy     time/iter
             1  1.0000e+00  1.2345e-01  2.3456e-01  5.0000e-04  0:00:01   19
             2  4.5000e-01  5.1200e-02  8.9100e-02  1.2000e-04  0:00:01   18
        """
        mon_sample = '"Title"\n("iter" "dp_pa")\n1 120.5\n2 121.0\n3 120.8\n'
        with tempfile.TemporaryDirectory() as td:
            trn_p = Path(td) / "run.trn"
            mon_p = Path(td) / "mon.out"
            trn_p.write_text(trn_sample, encoding="utf-8")
            mon_p.write_text(mon_sample, encoding="utf-8")

            r_hdr, r_rows = plot_fluent_monitors.parse_transcript_residuals(trn_p)
            self.assertEqual(r_hdr, ["iter", "continuity", "x-velocity", "y-velocity", "energy"])
            self.assertEqual(len(r_rows), 2)

            m_hdr, m_rows = plot_fluent_monitors.parse_monitor_series(mon_p)
            self.assertEqual(m_hdr, ["iter", "dp_pa"])
            self.assertEqual(len(m_rows), 3)


class TestGCICheck(unittest.TestCase):
    def test_monotonic_gci_pass(self) -> None:
        # 2D 3-grid monotonic refinement (r21 = r32 = 1.5, true p ~ 2.0)
        res = gci_check.compute_gci(
            n_coarse=10000,
            n_medium=22500,
            n_fine=50625,
            phi_coarse=10.90,
            phi_medium=10.40,
            phi_fine=10.1778,
            dim=2,
            gci_gate_pct=3.0,
        )
        self.assertEqual(res["results"]["convergence_type"], "monotonic")
        self.assertAlmostEqual(res["results"]["apparent_order_p"], 2.0, delta=0.05)
        self.assertTrue(res["passed"])


class TestCaseAudit(unittest.TestCase):
    def test_detects_missing_outlet_and_first_order(self) -> None:
        sample = """
        Solver: 3ddp
        Model: SST k-omega
        Boundary: velocity-inlet
        Momentum   First Order Upwind
        """
        rep = case_audit.audit_fluent_summary(sample)
        self.assertEqual(rep["overall_status"], "RED")
        codes = {f["code"] for f in rep["findings"]}
        self.assertIn("MISSING_OUTLET", codes)
        self.assertIn("FIRST_ORDER_SCHEME", codes)


class TestDOERunnerAndVizAndReport(unittest.TestCase):
    def test_doe_plan_and_resume(self) -> None:
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            csv_p = root / "doe.csv"
            csv_p.write_text("case_id,velocity_m_s\nc1,5.0\nc2,10.0\n", encoding="utf-8")
            (root / "out" / "c1").mkdir(parents=True)
            (root / "out" / "c1" / "summary.json").write_text(json.dumps({"completed": True}), encoding="utf-8")

            cases = doe_runner.load_doe_table(csv_p)
            plan = doe_runner.plan_doe_runs(cases, root / "out", resume=True)
            self.assertTrue(plan[0]["skip"])
            self.assertFalse(plan[1]["skip"])

    def test_viz_plan_and_markdown_report(self) -> None:
        plan = post_visualize.build_viz_plan(Path("demo.cas.h5"), field="pressure", plane="yz", with_vectors=True)
        self.assertEqual(plan["creation_method"], "yz-plane")
        self.assertIsNotNone(plan["vector_png"])

        md = build_report.build_markdown_report(
            title="Test Report",
            mesh_check={"metrics": {"min_orthogonal_quality": 0.45}, "gate": {"passed": True}},
            gci_report={"results": {"gci_fine_21_pct": 0.8}, "passed": True},
        )
        self.assertIn("Overall Verification Verdict", md)
        self.assertIn("**PASS**", md)


if __name__ == "__main__":
    unittest.main()
