"""SPEC-001·SPEC-002 참고 구현. 회의록 M-01·M-02 결정을 따른다."""

def 정산(amount: int, discount_bps: int, status: str) -> tuple[int, int]:
    """SPEC-001 / M-01 안건 1 · SPEC-002 / M-02 안건 1 — (할인금액, 정산금액)을 돌려준다. 금액은 원 단위 정수."""
    if status == "CANCELLED":           # SPEC-002: 원금·상태 보존, 두 금액만 0
        return 0, 0
    # SPEC-001: 할인액을 먼저 원 단위로 반올림(0.5원 이상 올림), 그 다음 뺀다
    discount = (amount * discount_bps + 5000) // 10000
    return discount, amount - discount
