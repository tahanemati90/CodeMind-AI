from codemind.engine import AnalysisEngine


def test_fix_and_verify_success():
    engine = AnalysisEngine()
    broken_code = "if 2 > 1\n    print('اصلاح شد')\n"

    fix_res, exec_res, diagnostics = engine.fix_and_verify(broken_code)

    assert fix_res.applied
    assert fix_res.rule_id == "FIX_IF_COLON"
    assert exec_res.exit_code == 0
    assert exec_res.stdout == "اصلاح شد\n"
    assert diagnostics == []


def test_fix_and_verify_unfixable():
    engine = AnalysisEngine()
    broken_code = "def (\n"

    fix_res, exec_res, diagnostics = engine.fix_and_verify(broken_code)

    assert not fix_res.applied
    assert exec_res.exit_code != 0
    assert len(diagnostics) > 0
