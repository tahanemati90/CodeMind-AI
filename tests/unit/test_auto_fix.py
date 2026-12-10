from codemind.runtime.auto_fix import AutoFixEngine


def test_no_fix_on_valid_code():
    engine = AutoFixEngine()
    result = engine.attempt_fix("x = 10\nprint(x)\n")
    assert not result.applied
    assert result.fixed_source == "x = 10\nprint(x)\n"
    assert result.rule_id is None


def test_fix_missing_colon_on_simple_if():
    engine = AutoFixEngine()
    code = "if True\n    print('سلام')\n"
    result = engine.attempt_fix(code)
    assert result.applied
    assert result.rule_id == "FIX_IF_COLON"
    assert result.fixed_source == "if True:\n    print('سلام')\n"


def test_reject_if_fix_still_invalid():
    engine = AutoFixEngine()
    # بدنه و بقیه ساختار نادرست است و با یک دو‌نقطه کامپایل نمی‌شود
    code = "if True\n"
    result = engine.attempt_fix(code)
    assert not result.applied
