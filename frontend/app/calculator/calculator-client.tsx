"use client";

import { useSearchParams } from "next/navigation";
import { PlanCalculator } from "@/components/marketing/plan-calculator";

export function CalculatorClient() {
  const searchParams = useSearchParams();
  const amount = Number(searchParams.get("amount") || "0");
  return <PlanCalculator initialAmount={amount > 0 ? amount : undefined} />;
}
