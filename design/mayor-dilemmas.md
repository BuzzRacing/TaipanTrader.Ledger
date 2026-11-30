# Mayor's Dilemmas (built 29 Nov 2026)

Rare, big commissions that replaced the routine yearly and short offers. One cargo, two buyers in two other ports, one
deadline. The Captain commits on the screen: A, B or Decline.

Code: `mayor_dilemmas.py` (the library), `mayor_commission.py` (rules and the back-stab deck),
`mayor_commission_text.py` (words), `web/mayor-commission.js` and `.css` (screen). Tests: `tests/contracts_test.py`.
Preview: Admin > Scene Theatre > Mayor's Dilemma.

## The library

| # | Dilemma | Cargo | Choice A (10% of worth) | Choice B (40% of worth) | The sting |
|---|---|---|---|---|---|
| 1 | The Hungry Harbour | Rice | Feed the famine: +25 standing there, a perk | The Mayor's friend | B: -15 in the famine port |
| 2 | Fever in the Quarter | Spices | Hospital: +25, tax holiday | Perfumer | B: -15 in the fever port |
| 3 | Out of the Ashes | General Cargo | Burned waterfront: +25, port share | New pleasure house | B: -15 in the burned port |
| 4 | Two Brides | Silk | Governor's bride: +15, port share | Mayor's sister | Either: -15 in the other port |
| 5 | The Garrison's Kettle | Tea | Soldiers: +25, protection | Auction house | B: -15 in the garrison port |
| 6 | Guns for Whom? | Arms | Militia: +25, protection | Private collector | B: -26 in the militia port |
| 7 | The State Banquet | Porcelain | Envoy: +25 there, +8 home, port share | Collector | B: -15 at home |
| 8 | The Run on the Bank | Gold | Bank: +25, 12-month tax holiday | Speculator | B: -15 in the bank's port |
| 9 | Festival Night | Opium (family: Fireworks) | Physician: +25, perk, licensed past customs | Back room, **50%** | B: normal customs risk |
| 10 | The Typhoon Run | General Cargo | Nearest port: +8 home | Farthest port | B: one month less |

- B also gives +8 home standing where the buyer is the Mayor's friend (not in 7).
- A perk that cannot be given (no room for a share) becomes another one.
- Dilemmas 1, 2, 3, 5 lift the cargo's price in port A with a market shortage.
- No dilemma repeats until all have had a turn.

## Rules (all in Admin)
- At home, in a month with no other story, at least 12 months apart, none before month 12.
- Cargo: 0.3 of the hold, limited so buying it costs at most 25% of net worth, at least 10 units.
- 4 months to deliver. A missed job pays nothing and costs 10 home standing.

## The back-stab deck (declining)
One card, 1 to 2 months later. The screen warns: "I do remember who disappoints me."

| Card | Weight | Blow |
|---|---|---|
| Standing | 25 | -15 at home |
| Robbery | 25 | 10-25% of silver and bank |
| Price gouge | 25 | On arrival, buying costs 4x until you sail |
| Seizure | 20 | A quarter of the cargo aboard |
| Jail | 5 | 1 month |

New cards: add to `CARDS` and `_blow` in `mayor_commission.py`, a weight in `config.py`, and their words.
