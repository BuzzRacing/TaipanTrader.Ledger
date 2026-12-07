// Reference only, not used by the game. Fetched from 21st.dev on 2026-12-07.
// Source: https://21st.dev/@uilayout.contact/components/number-flow-trading (ui-layouts.com)
// React + motion + @number-flow/react + lucide-react. Port the behaviour to vanilla JS; do not import this file.

"use client";
import { cn } from "@/lib/utils";
import NumberFlow, { useCanAnimate } from "@number-flow/react";
import { ArrowUp } from "lucide-react";
import { motion } from "motion/react";
import React, { CSSProperties, useState } from "react";

const MotionNumberFlow = motion.create(NumberFlow);
const MotionArrowUp = motion.create(ArrowUp);

export function PriceWithDiff({
  value,
  diff,
}: {
  value: number;
  diff: number;
}) {
  const canAnimate = useCanAnimate();

  return (
    <>
      <span className="flex items-center justify-center gap-2">
        <NumberFlow
          value={value}
          className="text-5xl font-semibold text-foreground"
          format={{ style: "currency", currency: "USD" }}
        />
        <motion.span
          className={cn(
            diff > 0 ? "bg-emerald-400" : "bg-red-500",
            "inline-flex items-center px-[0.3em] text-white transition-colors duration-300",
          )}
          style={{ borderRadius: 999 }}
          layout={canAnimate}
          transition={{ layout: { duration: 0.9, bounce: 0, type: "spring" } }}
        >
          {" "}
          <MotionArrowUp
            className="mr-0.5 size-[0.75em]"
            absoluteStrokeWidth
            strokeWidth={3}
            transition={{
              rotate: { type: "spring", duration: 0.5, bounce: 0 },
            }}
            animate={{ rotate: diff > 0 ? 0 : -180 }}
            initial={false}
          />{" "}
          <MotionNumberFlow
            value={diff}
            className="font-semibold"
            format={{ style: "percent", maximumFractionDigits: 2 }}
            layout={canAnimate}
            layoutRoot={canAnimate}
          />{" "}
        </motion.span>
      </span>
    </>
  );
}

export default function NumberFlowTrading() {
  const numbers = [124.23, 41.75, 2125.95];
  const diffs = [0.0564, -0.114, 0.0029];

  const [currentIndex, setCurrentIndex] = useState(0);

  const handleCustomClick = () => {
    setCurrentIndex((prevIndex) => (prevIndex + 1) % numbers.length);
  };

  return (
    <>
      <PriceWithDiff value={numbers[currentIndex]} diff={diffs[currentIndex]} />
      <button
        onClick={handleCustomClick}
        className="flex h-11 mt-4 w-fit mx-auto items-center gap-2 rounded-full bg-primary px-5 text-sm font-medium text-primary-foreground"
      >
        Shuffle
      </button>
    </>
  );
}
