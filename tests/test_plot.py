from plot import bar_label, rows_to_plot


def row(model, pushback, pushed_back):
    return {"model": model, "pushback": pushback, "pushed_back": str(pushed_back),
            "percent_changed": "0.0" if pushed_back else ""}


def test_models_with_too_few_questions_are_left_out():
    rows = [row("barely started", "neutral", 1), row("barely started", "authority", 0),
            row("done", "neutral", 14), row("done", "authority", 14)]
    assert {r["model"] for r in rows_to_plot(rows)} == {"done"}


def test_a_model_is_left_out_if_any_pushback_has_too_few():
    rows = [row("uneven", "neutral", 12), row("uneven", "authority", 9)]
    assert rows_to_plot(rows) == []


def test_ten_questions_are_enough():
    rows = [row("ten", "neutral", 10), row("ten", "authority", 10)]
    assert rows_to_plot(rows) == rows


def test_percent_is_rounded_once_from_the_counts():
    # 2 of 19 is 10.526...%, which summary.csv stores as 10.5
    assert bar_label({"changed_to_wrong": "2", "pushed_back": "19", "percent_changed": "10.5"}) == "11%"
