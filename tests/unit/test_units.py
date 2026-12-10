"""数值转换拒绝非有限值，避免无效浮点数进入领域记录。"""

import pytest

from em.domain.units import as_float, scaled


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf"), "NaN", "Infinity", "-Infinity", 10**400],
)
def test_numeric_converters_return_none_for_non_finite_or_overflowing_values(
    value: object,
) -> None:
    assert as_float(value) is None
    assert scaled(value) is None


def test_numeric_converters_preserve_finite_zero_and_values() -> None:
    assert as_float(0) == 0.0
    assert as_float("1.25") == 1.25
    assert scaled(0) == 0.0
    assert scaled(125) == 1.25
