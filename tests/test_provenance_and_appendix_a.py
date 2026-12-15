"""Regression tests for TEP-GTE provenance chronology (#53) and Appendix A P(X,phi) formalism (#54)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_prediction_provenance_chronology_and_orbital_classification():
    reg = json.loads((ROOT / "results/prediction_provenance.json").read_text())
    history = {item["doi"]: item for item in reg["deposit_history_utc"]}

    # Complete Paper 1 early Zenodo history must be recorded
    for doi, expected_date in (
        ("10.5281/zenodo.17121655", "2025-09-15"),  # Paper 0 v0.4
        ("10.5281/zenodo.17127230", "2025-09-17"),  # Paper 1 v0.1 (first GNSS deposit)
        ("10.5281/zenodo.17148714", "2025-09-18"),  # Paper 1 v0.2
        ("10.5281/zenodo.17170350", "2025-09-21"),  # Paper 1 v0.3
        ("10.5281/zenodo.17170928", "2025-09-21"),  # Paper 1 v0.4
        ("10.5281/zenodo.17170965", "2025-09-21"),  # Paper 1 v0.5 (orbital test)
        ("10.5281/zenodo.17174802", "2025-09-22"),  # Paper 1 v0.6-alpha
    ):
        assert doi in history, f"Missing Zenodo version DOI {doi}"
        assert history[doi]["created"].startswith(expected_date)

    # First public GNSS analysis deposit must be Paper 1 v0.1 (2025-09-17), not v0.6-alpha
    assert "Paper 1 v0.1" in reg["ordering_summary"]
    assert "2025-09-17" in reg["ordering_summary"]
    assert "first public deposit of the GNSS analysis (Paper 1 v0.6" not in reg["ordering_summary"]

    # Orbital-velocity sign must map to Paper 1 v0.5 (2025-09-21) and NOT claim pre-registration
    orb = [e for e in reg["expectations"] if "orbital speed" in e["expectation"].lower()]
    assert len(orb) == 1
    assert orb[0]["doi"] == "10.5281/zenodo.17170965"
    assert orb[0]["deposit_utc"] == "2025-09-21"
    assert "a posteriori" in orb[0]["provenance"].lower()
    assert "stated-at-first-analysis-deposit" not in orb[0]["provenance"].lower()

    # Pre-analysis Paper 0 v0.4 entries must strictly precede Paper 1 v0.1
    pre_entries = [e for e in reg["expectations"] if e["provenance"] == "pre-analysis"]
    assert len(pre_entries) >= 4
    for entry in pre_entries:
        assert entry["deposit_utc"] < "2025-09-17"


def test_appendix_a_uses_operative_two_branch_pxphi_equations():
    app_a = (ROOT / "site/components/appendix_a_mathematical_formalism.html").read_text()
    # Operative action, kinetic invariant, two-branch P_,X, noncanonical stress tensor, and k-essence EOM
    assert "P(X,\\phi)" in app_a
    assert "P_{,X}(\\xi)" in app_a
    assert "k\\sqrt{\\xi} + 2\\xi" in app_a
    assert "X \\equiv -\\frac{1}{2} g^{\\mu\\nu} \\nabla_\\mu \\phi" in app_a
    assert "T_{\\mu\\nu}^{(\\phi)} = P_{,X}\\,\\nabla_\\mu\\phi\\,\\nabla_\\nu\\phi + P(X,\\phi)\\,g_{\\mu\\nu}" in app_a
    assert "\\nabla_\\mu \\left( P_{,X}\\,\\nabla^\\mu \\phi \\right) + P_{,\\phi} = -\\mathcal{Q}" in app_a
    assert "\\mathcal{S}_\\Sigma(\\xi) = P_{,X}^{-1}(\\xi)" in app_a
    # Canonical comparator explicitly labelled as comparator/limit
    assert "P_{\\text{can}}(X,\\phi) = K(\\phi)\\,X - V(\\phi)" in app_a


def test_directional_lee_calibration_and_traceability_manifest():
    # #79: no invalid directional-rank p < 10^-5 claims remain in TEP-GTE components
    for comp in ("abstract.html", "section_2_phenomenology.html", "section_7_conclusions.html"):
        txt = (ROOT / "site/components" / comp).read_text()
        assert "directional-rank permutation p" not in txt.lower()
        assert "5.5× over matched random dates" not in txt

    s2 = (ROOT / "site/components/section_2_phenomenology.html").read_text()
    assert "369.82 km/s" in s2
    assert "p = 0.882" in s2
    assert "r = +0.7377" in s2

    # #80: traceability manifest pins Paper 2 Step 2.2, Step 2.5, Step 2.6, Step 2.10, and Paper 8 SLR with SHA-256
    manifest = json.loads((ROOT / "results/provenance_manifest.json").read_text())
    links = {a["synthesis_link"]: a for a in manifest["artifacts"]}
    for required in (
        "results/paper_2_TEP-GNSS-II/step_2_2_geospatial_temporal_analysis_code.json",
        "results/paper_2_TEP-GNSS-II/step_2_5_dual_motion_geometry.json",
        "results/paper_2_TEP-GNSS-II/step_2_6_validation_tests_code.json",
        "results/paper_2_TEP-GNSS-II/step_2_10_velocity_calendar_discriminator.json",
        "results/paper_8_TEP-SLR/step_2_3_mwpc_analysis.json",
    ):
        assert required in links, f"Missing artifact in provenance_manifest.json: {required}"
        assert len(links[required]["sha256"]) == 64
        assert (ROOT / required).exists()

    readme = (ROOT / "results/README.md").read_text()
    assert "step_2_2_geospatial_temporal_analysis_code.json" in readme
    assert "step_2_5_dual_motion_geometry.json" in readme
    assert "step_2_10_velocity_calendar_discriminator.json" in readme
    assert "provenance_manifest.json" in readme

