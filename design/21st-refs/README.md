# 21st.dev references

Fetched 2026-12-07 for porting ideas into Crimson Ledger's vanilla JS. Nothing here is loaded by the game.

| File | Source | What it does | Port notes |
|---|---|---|---|
| `number-ticker.tsx` | [Number Ticker](https://21st.dev/@danielpetho/components/basic-number-ticker) | Counts a number from A to B with an ease-in-out tween, startable on demand. | Not a rolling odometer: it counts up through the values. Easy to port with `requestAnimationFrame` and an easing function; no library needed. Good for cash after a sale and end-of-voyage totals. |
| `number-flow-trading.tsx` | [Number Flow Trading](https://21st.dev/@uilayout.contact/components/number-flow-trading) | Price that changes with rolling digits, plus a pill with an arrow that flips and changes colour on up/down. | The rolling digits come from the NumberFlow library, which also has a framework-free version (check it before porting). Swap the pill's emerald/red for `--jade` / `--vermilion`, the USD format for the game's currency, and lucide's arrow for an inline SVG. |
