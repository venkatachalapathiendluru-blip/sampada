export type Instalment = {
  number: number;
  due_date: string;
  amount: string;
  status?: string;
};

export type Calculation = {
  purchase_amount: string;
  instalment_count: number;
  monthly_amount: string;
  final_instalment_amount: string;
  total_payable: string;
  total_discount: string;
  total_percentage?: string;
  plan_name?: string;
  plan_status?: string;
  cooling_period_months?: number;
  first_payment_date?: string;
  final_payment_date?: string;
  instalments: Instalment[];
  disclaimer: string;
};

const PAISE = 100;

export function toPaise(value: number): number {
  return Math.round(value * PAISE);
}

export function fromPaise(paise: number): number {
  return paise / PAISE;
}

export type LocalPlan = {
  count: number;
  monthly: number;
  final: number;
  total: number;
  schedule: { number: number; amount: number; due_date: string }[];
};

export const REFERENCE_AMOUNT = 1_000_000;

export function computePlan(amount: number, count = 24, coolingMonths = 1, startISO?: string): LocalPlan {
  const totalPaise = toPaise(amount);
  const monthlyPaise = Math.round(totalPaise / count);
  const finalPaise = totalPaise - monthlyPaise * (count - 1);
  const start = startISO ? new Date(startISO) : new Date();
  start.setDate(1);
  const schedule = Array.from({ length: count }, (_, index) => {
    const date = new Date(start);
    date.setMonth(start.getMonth() + coolingMonths + index);
    return {
      number: index + 1,
      amount: fromPaise(index === count - 1 ? finalPaise : monthlyPaise),
      due_date: date.toISOString().slice(0, 10),
    };
  });
  return {
    count,
    monthly: fromPaise(monthlyPaise),
    final: fromPaise(finalPaise),
    total: fromPaise(totalPaise),
    schedule,
  };
}
