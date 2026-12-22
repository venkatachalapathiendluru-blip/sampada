"""Decimal-only cashback plan calculations.

The proposed plan is: month 1 is a cooling period, then ``instalment_count`` (24)
monthly cashback instalments totalling 100% of the purchase amount. All arithmetic
uses ``decimal.Decimal`` with explicit rounding; the final instalment absorbs the
rounding remainder so the instalments always sum exactly to the total.
"""

from datetime import date

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

MONEY = Decimal("0.01")
DEFAULT_COOLING_PERIOD_MONTHS = 1
DEFAULT_INSTALMENT_COUNT = 24
DEFAULT_TOTAL_PERCENTAGE = Decimal("100")
ILLUSTRATIVE_DISCLAIMER = (
    "Illustrative calculation only. Actual eligibility, terms and payment obligations "
    "are subject to approved agreements and applicable conditions."
)


class CalculatorError(ValueError):
    pass


def to_money(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise CalculatorError("A valid decimal amount is required.")
    if amount <= 0:
        raise CalculatorError("Amount must be greater than zero.")
    return amount.quantize(MONEY, rounding=ROUND_HALF_UP)


def add_months(start, months):
    month_index = start.month - 1 + int(months)
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    # Clamp day to the last valid day of the target month.
    day = start.day
    while True:
        try:
            return date(year, month, day)
        except ValueError:
            day -= 1


def compute_plan(
    purchase_amount,
    *,
    cooling_period_months=DEFAULT_COOLING_PERIOD_MONTHS,
    instalment_count=DEFAULT_INSTALMENT_COUNT,
    total_cashback=None,
    total_percentage=DEFAULT_TOTAL_PERCENTAGE,
    start_date=None,
):
    principal = to_money(purchase_amount)
    if total_cashback is None:
        percentage = Decimal(str(total_percentage))
        total = (principal * percentage / Decimal("100")).quantize(MONEY, rounding=ROUND_HALF_UP)
    else:
        total = to_money(total_cashback)
    if total <= 0:
        raise CalculatorError("Total cashback must be greater than zero.")
    count = int(instalment_count)
    if count < 1 or count > 60:
        raise CalculatorError("Instalment count must be between 1 and 60.")
    cooling = int(cooling_period_months)
    if cooling < 0 or cooling > 60:
        raise CalculatorError("Cooling period must be between 0 and 60 months.")

    monthly = (total / count).quantize(MONEY, rounding=ROUND_HALF_UP)
    start = start_date or date.today()

    instalments = []
    allocated = Decimal("0.00")
    for number in range(1, count + 1):
        if number < count:
            amount = monthly
        else:
            amount = (total - allocated).quantize(MONEY, rounding=ROUND_HALF_UP)
        allocated = (allocated + amount).quantize(MONEY, rounding=ROUND_HALF_UP)
        # Month 1 is the cooling period; first instalment falls at the end of it.
        offset_months = cooling + (number - 1)
        due = add_months(start, offset_months) if offset_months > 0 else start
        instalments.append({"number": number, "amount": amount, "due_date": due})

    first_payment = instalments[0]["due_date"]
    final_payment = instalments[-1]["due_date"]

    return {
        "purchase_amount": principal,
        "total_cashback": total,
        "monthly_amount": monthly,
        "final_instalment_amount": instalments[-1]["amount"],
        "cooling_period_months": cooling,
        "instalment_count": count,
        "total_months": cooling + count,
        "start_date": start,
        "first_payment_date": first_payment,
        "final_payment_date": final_payment,
        "instalments": instalments,
        "disclaimer": ILLUSTRATIVE_DISCLAIMER,
    }


def serialize_plan(plan):
    return {
        "purchase_amount": str(plan["purchase_amount"]),
        "total_cashback": str(plan["total_cashback"]),
        "monthly_amount": str(plan["monthly_amount"]),
        "final_instalment_amount": str(plan["final_instalment_amount"]),
        "cooling_period_months": plan["cooling_period_months"],
        "instalment_count": plan["instalment_count"],
        "total_months": plan["total_months"],
        "start_date": plan["start_date"].isoformat(),
        "first_payment_date": plan["first_payment_date"].isoformat(),
        "final_payment_date": plan["final_payment_date"].isoformat(),
        "instalments": [
            {
                "number": item["number"],
                "amount": str(item["amount"]),
                "due_date": item["due_date"].isoformat(),
            }
            for item in plan["instalments"]
        ],
        "disclaimer": plan["disclaimer"],
    }
