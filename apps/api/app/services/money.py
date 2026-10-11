from decimal import Decimal

CRORE_INR = Decimal("10000000")


def crore_to_inr(amount: str) -> str:
    rupees = Decimal(amount) * CRORE_INR
    if rupees == rupees.to_integral_value():
        return str(int(rupees))
    return format(rupees, "f")
