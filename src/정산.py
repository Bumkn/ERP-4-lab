"""SPEC-001 / M-01 안건 1 · SPEC-002 / M-02 안건 1 — 정산 계산 (SPEC-003 ③ 수신 주문도 이 함수를 쓴다)."""


def settle(amount, discount_bps, status):
    """SPEC-001 / M-01 안건 1 · SPEC-002 / M-02 안건 1. (할인액, 정산액)을 원 단위 정수로 돌려준다.

    취소 주문은 원금을 바꾸지 않고 할인액과 정산액만 0원으로 한다.
    """
    if status == "CANCELLED":
        return 0, 0
    # 할인액을 먼저 0.5원 이상 올림한 뒤 원금에서 뺀다 (정수 연산)
    discount = (amount * discount_bps + 5000) // 10000
    return discount, amount - discount
