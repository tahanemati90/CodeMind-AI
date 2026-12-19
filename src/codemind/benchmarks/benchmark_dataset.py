from codemind.benchmarks.benchmark_models import BenchmarkCase

SYNTHETIC_DATASET = [
    BenchmarkCase(
        case_id="clean_01",
        source_code="def add(a, b):\n    return a + b\n",
        expected_codes=[],
        category="clean",
        description="Simple clean function"
    ),
    BenchmarkCase(
        case_id="clean_02",
        source_code="x = [1, 2, 3]\nprint(x[1])\n",
        expected_codes=[],
        category="clean",
        description="Valid list indexing"
    ),
    BenchmarkCase(
        case_id="clean_03",
        source_code="x = 10\nif x > 5:\n    print('Ok')\n",
        expected_codes=[],
        category="clean",
        description="Normal if condition"
    ),
    BenchmarkCase(
        case_id="cm001_01",
        source_code="print(undefined_var)\n",
        expected_codes=["CM001"],
        category="variable",
        description="Undefined variable usage"
    ),
    BenchmarkCase(
        case_id="cm002_01",
        source_code="result = 42 / 0\n",
        expected_codes=["CM002"],
        category="logic",
        description="Zero division error"
    ),
    BenchmarkCase(
        case_id="cm003_01",
        source_code="if val == None:\n    pass\n",
        expected_codes=["CM003"],
        category="style",
        description="Equality comparison with None"
    ),
    BenchmarkCase(
        case_id="cm004_01",
        source_code="if True:\n    x = 1\n",
        expected_codes=["CM004"],
        category="logic",
        description="Constant True condition"
    ),
    BenchmarkCase(
        case_id="cm005_01",
        source_code="while True:\n    x = 1\n",
        expected_codes=["CM005"],
        category="logic",
        description="Infinite loop without exit"
    ),
    BenchmarkCase(
        case_id="cm006_01",
        source_code="a = [1, 2]\nprint(a[5])\n",
        expected_codes=["CM006"],
        category="logic",
        description="Index out of bounds on constant list"
    ),
    BenchmarkCase(
        case_id="cm007_01",
        source_code="def check(x):\n    if x > 0:\n        return True\n",
        expected_codes=["CM007"],
        category="logic",
        description="Incomplete return paths"
    )
]
