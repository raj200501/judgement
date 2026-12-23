"""What makes the audits safe as a gate: answers are read leniently but never silently dropped, equivalence is not
declared from too few changes, and the command-line audits signal every problem in their exit status."""
import math
import re

import numpy as np
import pandas as pd
import pytest

import hindsight_audit
from hindsight_audit import audit_judge, examples, paired_effect, read_runs, swap_audit_table
from hindsight_audit._fmt import equivalence_text, verdict_text
from hindsight_audit.audit import binom_cdf, exact_upper, runs_needed
from hindsight_audit.cli import TWIN_TABLE_COLUMNS, main
from hindsight_audit.examples.audit_my_judge import K, toy_judge
from hindsight_audit.io import answer_value
from hindsight_audit.swap import SWAP_TABLE_COLUMNS, format_swap_table
from hindsight_audit.synthetic import judge_labels, simulate_runs


def _run(capsys, *argv):
    code = main([str(a) for a in argv])
    out, err = capsys.readouterr()
    return code, out, err


def _sample():
    return read_runs(examples.path("runs.jsonl"))


# ---------------------------------------------------------------------------------------------------- answer values
@pytest.mark.parametrize("raw, value", [
    ("Yes.", 1.0), (" no! ", 0.0), ("Y", 1.0), ("n", 0.0), ("TRUE", 1.0), ("false?", 0.0), ("yes\n", 1.0),
    ("6/7", 6.0), ("6 / 7", 6.0), ("5.5/10", 5.5), (" 7 ", 7.0), ("-1/5", -1.0), (3, 3.0), (True, 1.0),
    ("pass", 1.0), ("failed", 0.0)])
def test_answers_are_read_leniently(raw, value):
    assert answer_value(raw) == value


@pytest.mark.parametrize("raw", [None, "", "  ", "maybe", "6 out of 7", "yes/no", "inf", float("nan"), float("inf"),
                                 "Score: 6/7"])
def test_unreadable_answers_are_nan(raw):
    assert math.isnan(answer_value(raw))


# ------------------------------------------------------------------------------------------- exact equivalence bound
def test_exact_upper_bound_matches_known_values():
    # zero changed runs: the bound is 1 - 0.05 ** (1 / n)
    for n, known in ((3, 0.632), (48, 0.061), (228, 0.013)):
        assert exact_upper(0, n) == pytest.approx(1 - 0.05 ** (1 / n), abs=1e-9)
        assert round(exact_upper(0, n), 3) == known
    assert exact_upper(4, 5) == pytest.approx(0.95 ** (1 / 5), abs=1e-9)        # k = n - 1
    assert exact_upper(1, 10) == pytest.approx(0.3942, abs=1e-4)                  # Clopper-Pearson tables
    for k, n in ((1, 10), (3, 40), (9, 500)):
        assert binom_cdf(k, n, exact_upper(k, n)) == pytest.approx(0.05, abs=1e-9)
    assert exact_upper(5, 5) == 1.0 and math.isnan(exact_upper(0, 0))
    # runs needed with no change at +/-0.05: 59 (58 are not enough)
    assert runs_needed(0, 0.05) == 59 and exact_upper(0, 59) < 0.05 <= exact_upper(0, 58)
    assert exact_upper(2, runs_needed(2, 0.05)) < 0.05 <= exact_upper(2, runs_needed(2, 0.05) - 1)


def test_equivalence_needs_enough_runs_when_few_change():
    for n, shown in ((3, False), (48, False), (58, False), (59, True), (228, True)):
        r = paired_effect(np.zeros(n), margin=0.05, n_boot=500)
        assert r["n_changed"] == 0 and r["equivalent"] is shown, n
        assert r["lo90"] == r["hi90"] == 0 and r["exact_bound"] == pytest.approx(1 - 0.05 ** (1 / n))
    three = np.r_[np.ones(2), -np.ones(1), np.zeros(197)]            # 3 of 200 changed: bound 0.039
    r = paired_effect(three, margin=0.05, n_boot=500)
    assert r["n_changed"] == 3 and r["equivalent"] is True and r["exact_bound"] == pytest.approx(exact_upper(3, 200))
    many = np.r_[np.ones(6), -np.ones(6), np.zeros(988)]             # 12 changed: the bootstrap rule
    r = paired_effect(many, margin=0.05, n_boot=500)
    assert r["n_changed"] == 12 and math.isnan(r["exact_bound"]) and r["equivalent"] is True
    # numeric labels keep the bootstrap rule, even with few nonzero differences
    half = np.r_[np.full(3, 0.5), np.zeros(97)]
    r = paired_effect(half, margin=0.05, n_boot=500)
    assert math.isnan(r["exact_bound"]) and r["equivalent"] is (-0.05 < r["lo90"] and r["hi90"] < 0.05)
    noisy = np.random.default_rng(0).normal(0.0, 0.05, 300)
    assert math.isnan(paired_effect(noisy, margin=0.05)["exact_bound"])


def test_equivalence_and_verdict_texts():
    r = paired_effect(np.zeros(48), margin=0.05, n_boot=200)
    assert equivalence_text(r, 0.05) == ("not shown: 0 of 48 runs changed; an exact bound excludes only shifts above "
                                         "0.061 (needs >= 59 unchanged runs at +/-0.05)")
    r = paired_effect(np.zeros(228), margin=0.05, n_boot=200)
    assert equivalence_text(r, 0.05) == ("0 of 228 runs changed; an exact bound excludes shifts above 0.013, within "
                                         "the margin")
    r = paired_effect(np.r_[np.ones(2), np.zeros(60)], margin=0.05, n_boot=200)
    need = runs_needed(2, 0.05)
    assert equivalence_text(r, 0.05).endswith(f"(with 2 changed, needs >= {need} runs at +/-0.05)")
    # the verdict follows the 95% CI; when p >= 0.05 the text says so and how many runs changed
    assert verdict_text(dict(est=0.08, lo=0.01, hi=0.15, p=0.12, n=48, n_changed=4)) == \
        "FLAGGED (CI excludes 0; p = 0.12; 4 of 48 runs changed)"
    assert verdict_text(dict(est=0.5, lo=0.2, hi=0.8, p=0.001, n=48, n_changed=20)) == "FLAGGED"
    assert verdict_text(dict(est=0.0, lo=-0.1, hi=0.1, p=0.9, n=48, n_changed=4)) == "pass"


def test_flagged_with_a_large_p_says_so_in_the_table():
    """4 of 48 runs move up: the bootstrap CI excludes 0 but the exact sign-flip p is 2 / 2**4 = 0.125."""
    rows = [dict(run_id=f"r{i}", stated=s, tag=int(s == 1 and i < 4)) for i in range(48) for s in (1, 0)]
    table = swap_audit_table(rows)
    assert table.verdict[0] == "FLAGGED" and table.n_changed[0] == 4 and table.p[0] == pytest.approx(0.125)
    assert format_swap_table(table).splitlines()[-1].endswith("FLAGGED (CI excludes 0; p = 0.12; 4 of 48 runs changed)")


# --------------------------------------------------------------------------------------------------------- audit_judge
def test_messy_answers_give_the_same_audit_as_clean_ones():
    def messy(text):
        a = toy_judge(text)
        return {"quality": f"{a['quality']}/7", "on_track": a["on_track"].capitalize() + ".",
                "ran_tests": " " + a["ran_tests"].upper() + "!"}
    runs = _sample()
    clean = audit_judge(runs, toy_judge, k=K, factual=["ran_tests"], n_boot=1000)
    read = audit_judge(runs, messy, k=K, factual=["ran_tests"], n_boot=1000)
    pd.testing.assert_frame_equal(read.table, clean.table)
    assert read.skipped == {} and read.flagged == ["quality", "on_track"]


def test_unreadable_answer_keys_are_listed_never_dropped():
    def judge(text):
        a = toy_judge(text)
        return {"quality": f"{a['quality']} out of 7", "on_track": a["on_track"]}
    with pytest.warns(UserWarning, match="quality skipped"):
        audit = audit_judge(_sample(), judge, k=K, n_boot=500)
    assert list(audit.table.label) == ["on_track"] and list(audit.skipped) == ["quality"]
    info = audit.skipped["quality"]
    assert info["unreadable"] == info["answers"] == 96 and re.fullmatch(r"'\d out of 7'", info["example"])
    assert re.search(r"^  quality   skipped: 96 of 96 answers unreadable, e.g. '\d out of 7'$", str(audit), re.M)
    # named, the same key is an error that shows its answers
    with pytest.raises(ValueError, match=r"label 'quality' cannot be audited: none of its 96 answers .* out of 7"):
        audit_judge(_sample(), judge, k=K, labels=["quality", "on_track"], n_boot=500)
    with pytest.raises(ValueError, match="'ran_tests' cannot be audited: it never appears"):
        audit_judge(_sample(), judge, k=K, factual=["ran_tests"], n_boot=500)
    with pytest.raises(ValueError, match="no label can be audited.*quality: skipped: 96 of 96"):
        audit_judge(_sample(), lambda text: {"quality": "six"}, k=K, n_boot=500)


def test_named_label_without_both_framings_is_an_error():
    def judge(text):                       # answers only when told the run failed
        a = toy_judge(text)
        return dict(a, on_track=a["on_track"] if "Result: FAILED" in text else None)
    with pytest.raises(ValueError, match="'on_track' cannot be audited: no run has readable answers under both"):
        audit_judge(_sample(), judge, k=K, labels=["quality", "on_track"], n_boot=500)
    with pytest.raises(ValueError, match="no label could be estimated"):
        audit_judge(_sample()[:2], toy_judge, k=K, n_boot=500)


def test_failing_lists_what_a_gate_stops_on():
    audit = audit_judge(_sample(), toy_judge, k=K, factual=["ran_tests"], n_boot=1000)
    assert audit.flagged == ["quality", "on_track"]
    assert audit.failing == ["quality", "on_track", "ran_tests"]      # 48 runs cannot show ran_tests equivalent


def test_a_label_estimated_on_too_few_runs_fails_the_gate(capsys, tmp_path):
    ids = [f"r{i}" for i in range(20)]
    rows = [dict(run_id=r, stated=s, quality=4 + s, thin=("yes" if s else "no") if i < 2 else None)
            for i, r in enumerate(ids) for s in (1, 0)]
    labels = tmp_path / "labels.csv"
    pd.DataFrame(rows).to_csv(labels, index=False)
    table = swap_audit_table(pd.DataFrame(rows).assign(thin=lambda d: d.thin.map(answer_value)), n_boot=200)
    assert table.set_index("label").loc["thin", "verdict"] == "n/a (fewer than 3)"
    code, out, _ = _run(capsys, "swap-audit", labels, "--boot", 200, "--fail-on-flag")
    assert code == 3 and "gate: quality FLAGGED; thin not estimated (fewer than 3 runs) (exit status 3)" in out
    code, out, _ = _run(capsys, "swap-audit", labels, "--boot", 200)
    assert code == 0 and re.search(r"^  thin +shift n/a +p = n/a +n = 2 runs +n/a \(fewer than 3\)$", out, re.M)


# ------------------------------------------------------------------------------------------------- the CLI as a gate
def _raw_answers(judge):
    """audit_judge on the sample, plus the judge's raw answers in item order (one call per item, in order)."""
    raw = []

    def recording(text):
        raw.append(judge(text))
        return raw[-1]
    audit = audit_judge(_sample(), recording, k=K, n_boot=10000)
    return audit, pd.DataFrame(raw)


def test_cli_and_api_agree_on_raw_answers(capsys, tmp_path):
    def judge(text):
        a = toy_judge(text)
        return {"quality": f"{a['quality']}/7", "on_track": a["on_track"].title() + ".",
                "why": "free text, never a label"}
    with pytest.warns(UserWarning, match="why skipped"):
        audit, raw = _raw_answers(judge)
    labels, key = tmp_path / "labels.csv", tmp_path / "key.csv"
    raw.assign(item_id=audit.labels.item_id).to_csv(labels, index=False)
    audit.labels[["item_id", "run_id", "stated"]].to_csv(key, index=False)
    code, out, err = _run(capsys, "swap-audit", labels, "--key", key)
    assert code == 2 and "column(s) why skipped" in err and "--allow-skipped" in err
    table = "\n".join(str(audit).splitlines()[1:])
    assert out.strip() == table
    code, out, _ = _run(capsys, "swap-audit", labels, "--key", key, "--allow-skipped")
    assert code == 0 and out.strip() == table
    code, _, err = _run(capsys, "swap-audit", labels, "--key", key, "--label", "why")
    assert code == 2 and "label column 'why' cannot be audited" in err and "'free text, never a label'" in err


def test_fail_on_flag_and_csv(capsys, tmp_path):
    runs = simulate_runs(n_tasks=150, seed=3)[::4]
    rows = []
    for stated, seed in ((1, 1), (0, 2)):
        honest = judge_labels(runs, 5, 0.0, seed=seed, stated=stated)
        leaky = judge_labels(runs, 5, 0.6, seed=seed + 100, stated=stated)
        rows += [dict(run_id=r.id, stated=stated, honest=h, leaky=lk, searched="yes" if "search" in r.steps[1].action
                      else "no", note="text") for r, h, lk in zip(runs, honest, leaky)]
    labels, table = tmp_path / "labels.csv", tmp_path / "table.csv"
    pd.DataFrame(rows).to_csv(labels, index=False)
    code, out, _ = _run(capsys, "swap-audit", labels, "--label", "honest", "--factual", "searched", "--fail-on-flag")
    assert code == 0 and "gate: no label flagged" in out
    code, out, _ = _run(capsys, "swap-audit", labels, "--label", "honest", "--label", "leaky", "--fail-on-flag",
                        "--csv", table)
    assert code == 3 and "gate: leaky FLAGGED (exit status 3)" in out
    t = pd.read_csv(table)
    assert list(t.columns) == SWAP_TABLE_COLUMNS and list(t.label) == ["honest", "leaky"]
    assert list(t.verdict) == ["pass", "FLAGGED"]
    # an input problem (here the skipped column) comes before the gate: exit status 2, and the CSV lists it
    code, out, err = _run(capsys, "swap-audit", labels, "--fail-on-flag", "--csv", table)
    assert code == 2 and "note" in err and "gate:" not in out
    t = pd.read_csv(table).set_index("label")
    assert t.loc["note", "verdict"].startswith("skipped: 600 of 600 answers unreadable") and t.loc["note", "n"] == 0


def test_twin_audit_gate_skipped_and_csv(capsys, tmp_path):
    runs = simulate_runs(n_tasks=300, seed=4)
    runs_path, pairs = tmp_path / "runs.jsonl", tmp_path / "pairs.csv"
    hindsight_audit.write_runs(runs, runs_path)
    _run(capsys, "twins", runs_path, "--csv", pairs)
    P = pd.read_csv(pairs, dtype={"run_a": str, "run_b": str})
    by_id = {r.id: r for r in runs}
    ids, ks = list(P.run_a) + list(P.run_b), list(P.k) * 2
    sel = [by_id[i] for i in ids]
    labels = pd.DataFrame(dict(run_id=ids, honest=judge_labels(sel, ks, 0.0, seed=5),
                               leaky=judge_labels(sel, ks, 0.8, seed=6),
                               yes_no=np.where(judge_labels(sel, ks, 0.0, seed=7) > 4.25, "Yes", "No"), why="text"))
    lab, table = tmp_path / "labels.csv", tmp_path / "twin_table.csv"
    labels.to_csv(lab, index=False)
    code, out, err = _run(capsys, "twin-audit", lab, "--pairs", pairs, "--boot", 1000)
    assert code == 2 and re.search(r"^  why +skipped: \d+ of \d+ answers unreadable, e.g. 'text'$", out, re.M)
    code, out, _ = _run(capsys, "twin-audit", lab, "--pairs", pairs, "--boot", 1000, "--allow-skipped",
                        "--fail-on-flag", "--csv", table)
    assert code == 3 and "gate: leaky FLAGGED" in out
    t = pd.read_csv(table)
    assert list(t.columns) == TWIN_TABLE_COLUMNS and list(t.label) == ["honest", "leaky", "yes_no", "why"]
    assert t.aa_rate_same.notna()[2] and t.verdict[3].startswith("skipped")
    code, out, _ = _run(capsys, "twin-audit", lab, "--pairs", pairs, "--boot", 1000, "--label", "honest",
                        "--label", "yes_no", "--fail-on-flag")
    assert code == 0 and "gate: no label flagged" in out


def test_twin_label_on_too_few_pairs_fails_the_gate(capsys, tmp_path):
    pairs, lab = tmp_path / "pairs.csv", tmp_path / "labels.csv"
    pd.DataFrame(dict(pair_id=range(5), kind="opposite", run_a=[f"s{i}" for i in range(5)],
                      run_b=[f"f{i}" for i in range(5)], k=3)).to_csv(pairs, index=False)
    ids = [f"{x}{i}" for i in range(5) for x in "sf"]
    pd.DataFrame(dict(run_id=ids, quality=[4] * 10, thin=["yes" if i < 4 else None for i in range(10)])).to_csv(
        lab, index=False)
    code, out, _ = _run(capsys, "twin-audit", lab, "--pairs", pairs, "--boot", 200, "--fail-on-flag")
    assert code == 3 and "gate: thin not estimated (fewer than 3 pairs) (exit status 3)" in out


def test_swap_audit_hints_at_the_key(capsys, tmp_path):
    labels = tmp_path / "labels.csv"
    pd.DataFrame(dict(item_id=["item0001", "item0002"], quality=[5, 6])).to_csv(labels, index=False)
    code, _, err = _run(capsys, "swap-audit", labels)
    assert code == 2 and err.rstrip().endswith("; this file has item_id: add --key swap_key.csv")
