import pytest

from gibench_eval.agreement import Response, scoring_bias


def response(image, respondent, expert, primary, second, status="valid", disease=None):
    def vector(value):
        return [value] * 5 if isinstance(value, int) else value

    scores = dict.fromkeys(("expert1", "expert2", "expert3"), vector(expert))
    scores.update(primary=vector(primary), second=vector(second))
    return Response(disease or image, image, respondent, status, scores)


def select(rows, **keys):
    result, = [row for row in rows if all(row.get(key) == value for key, value in keys.items())]
    return result


def test_paired_bias_direction_and_delete_disease_interval():
    rows = scoring_bias("Q5", [response("x", "a", 1, 2, 3), response("y", "a", 2, 5, 1),
                               response("z", "a", 4, 4, 4, "text_refusal")])
    row = select(rows, dimension="composite", source_a="primary", source_b="expert_mean")
    assert row["n_pairs"] == 2
    assert row["n_total"] == 3 and row["valid_answer_rate"] == 2 / 3
    assert row["mean_diff"] == 2
    assert row["ci_lower"] == pytest.approx(2 - 12.706205)
    assert select(rows, dimension="dim1", source_a="second", source_b="primary")["mean_diff"] == -1.5


@pytest.mark.parametrize("status", ["pending", "missing", "unknown"])
def test_unresolved_records_block_analysis(status):
    with pytest.raises(ValueError, match=status):
        scoring_bias("Q4", [response("x", "a", 3, 3, 3, status)])


def test_reject_incomplete_or_duplicated_pairs():
    r = response("x", "a", 3, 3, 3)
    with pytest.raises(ValueError):
        scoring_bias("Q4", [r, r])
    with pytest.raises(ValueError):
        scoring_bias("Q4", [r, response("y", "b", 3, 3, 3)])
    del r.scores["second"]
    with pytest.raises(ValueError):
        scoring_bias("Q4", [r])


def test_separate_dimensions_consensus_and_leave_one_expert_out():
    from gibench_eval.agreement import agreement

    rows = agreement("Q4", [response("x", "a", 1, [5, 1, 1, 1, 1], 1),
                            response("y", "a", 5, [1, 5, 5, 5, 5], 5)])
    def point(dim, metric, **keys):
        return select(rows, dimension=dim, metric=metric, **keys)["estimate"]

    assert point("dim1", "weighted_kappa_linear", source_a="second", source_b="primary") == -1
    assert point("dim2", "krippendorff_alpha_ordinal") == 1
    assert point("composite", "mae", source_a="primary") == pytest.approx(.8)
    assert point("dim1", "delta_mae", source_a="primary", fold="loo_mean") == 4
    assert point("composite", "icc_a1", source_a="second", source_b="expert_mean") == 1
    assert all(row["n_pairs"] == 2 for row in rows)


def test_block_draws_keep_all_images_and_ties_in_reversal_denominator():
    from gibench_eval.agreement import ranking_stability

    records = [response("x", "a", 5, 1, 5), response("x", "b", 3, 3, 3),
               response("y", "a", 2, 3, 2), response("y", "b", 3, 3, 3),
               response("z", "a", 4, 3, 4, disease="y"), response("z", "b", 4, 3, 4, disease="y")]
    rows = ranking_stability("Q4", records)
    pair = select(rows, row_type="adjacent_pair", source_a="expert_mean", source_b="primary")
    assert pair["tie_count"] == 5020
    assert pair["reversal_rate"] == 14980 / 20000
    for metric in ("spearman_rho", "kendall_tau_b"):
        corr = select(rows, metric=metric, source_a="expert_mean", source_b="primary")
        assert corr["n_valid_boot"] == 14980
        assert corr["estimate"] == corr["boot_median"] == corr["ci_lower"] == corr["ci_upper"] == -1


def test_tied_ranks_empty_board_and_sensitivity_sets():
    from gibench_eval.agreement import ranking_stability

    panel = [response("x", "a", 3, 3, 3), response("x", "b", 3, 3, 3),
             response("y", "a", 5, 5, 5, "provider_rejection"), response("y", "b", 2, 2, 2)]
    common = ranking_stability("Q5", panel, "common_valid")
    assert all(r["rank"] == 1.5 for r in common if r["row_type"] == "rank")
    assert all(r["n_valid_boot"] == 0 for r in common if r["row_type"] == "rank_corr")
    for scope, mean in [("valid_only", 3), ("unfiltered", 4)]:
        row = select(ranking_stability("Q5", panel, scope), row_type="rank", respondent="a", source_a="primary")
        assert row["mean_score"] == mean and row["valid_answer_rate"] == .5
    panel[0] = Response("x", "x", "a", "technical_failure", {})
    assert scoring_bias("Q5", panel)[0]["mean_diff"] == "NE"
    with pytest.raises(ValueError):
        ranking_stability("Q5", panel, "unfiltered")
    assert all(r["status"] == "ne" for r in ranking_stability("Q5", panel, "common_valid"))


def test_constant_scores_have_no_icc_or_jackknife_interval():
    from gibench_eval.agreement import agreement

    panel = [response(i, "a", 2, 3, 3) for i in ("x", "y")]
    rows = agreement("Q4", panel)
    assert select(rows, metric="icc_a1", dimension="composite", source_a="second",
                  source_b="primary")["estimate"] == "NE"
    assert scoring_bias("Q4", panel)[0]["status"] == "ci_ne"
