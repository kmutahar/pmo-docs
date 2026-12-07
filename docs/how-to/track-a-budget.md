# How to track a budget and report on it

Use this guide to record what you planned, approved and spent, then draft a budget report that rates the forecast red, amber or green.

**Prerequisites:** An initialised `pmo/` folder with valid registers. For every budget field, see [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml) and the [registers reference](../reference/registers.md).

## 1. Set the currency

Add the project currency to `pmo/config.yaml`, or ask your agent to:

```yaml
project:
  currency: USD
  exchange_rates: { EUR: 1.08 }
```

Add `exchange_rates` only if you have amounts in another currency. Each rate is the number of project currency units in 1 unit of that currency. If one row was booked at a fixed rate, set `rate` on that row instead.

## 2. Record the budget rows

Ask your agent to log each cost line:

```text
add a budget item: hosting, category opex, estimate 100 to 250 (medium 150), approved 150, period 2026-03
```

- `low`, `medium` and `high` are estimates. `medium` is the baseline in the report.
- `approved` is the agreed amount. Without it, a row has no variance.
- If the cost belongs to a contract in the `vendors` register, give its `VND-` id as `vendor`.
- Leave an amount nobody has given you empty. Amounts take numbers only.

## 3. Record spend

Update the existing row instead of adding a new one:

```sh
pmo/bin/pmo register set budget B-001 actual=90 committed=20
```

`actual` is the total spent so far on the row, and `committed` is what is contracted but not yet spent. When money moves from committed to spent, change both. The forecast is the two added together.

To drop a cost line, cancel it. Totals and the report leave cancelled rows out:

```sh
pmo/bin/pmo register set budget B-002 status=cancelled
```

## 4. Check the totals

```sh
pmo/bin/pmo render_views
```

Open `pmo/views/budget.md`. The last row, `Total (USD)`, converts every amount to the project currency. Fix wrong amounts in the register before you draft the report.

## 5. Draft and finish the report

Ask your agent:

```text
draft the 2026-03 budget report
```

Or generate it from the terminal:

```sh
pmo/bin/pmo generate budget-report 2026-03
```

The report covers every row that is not cancelled, including rows from other months. The month names the report, and `Variance by period` splits the amounts by each row's `period`.

Under `Changes affecting the budget`, list the accepted change requests that change cost, or write `- None`. The agent does this for you; from the terminal, replace the `{{change}}` line yourself.

Then [finish the document](draft-and-finish-a-document.md#4-finish-the-document).

> **Warning:** The generator never overwrites an existing report. If amounts change, ask your agent to refresh the draft; do not delete it.

## 6. Act on the rating

The `Summary` section compares the forecast total with the approved total. For the limits of each colour, see the [document types reference](../reference/document-types.md#status-and-delivery-8).

- **Amber or red:** start with the `Over budget` list. Then look for rows that have spend but no `approved` amount: they raise the forecast total without raising the approved total.
- **To approve more money:** [record a change request](track-tasks-and-risks.md#4-handle-a-date-owner-or-scope-change) and update `approved` once it is accepted, so the next report can list it.
- **`not set`:** no row has an `approved` amount, or no row has `actual` or `committed`.

## Verify the result

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo structure_check "pmo/documents/2026-03 - Budget report.md"
```

Expect `registers valid, views current` and `0 file(s) with structure errors`. In the report, the `Approved` and `Actual` amounts add up to the matching values in the total row of `pmo/views/budget.md`.

## Troubleshooting

- **`actual 'TBD' must be a number`:** Replace the text with a number, or empty the field.
- **`currency GBP has no rate`:** Add `GBP` under `project.exchange_rates`, or set `rate` on that row.
- **`currency ... needs a project currency`:** Set `project.currency` (step 1).
- **`rate is not needed`:** Remove `rate` from a row that is already in the project currency.

## Related

- Reference: [Registers reference](../reference/registers.md), [Configuration reference](../reference/configuration.md#project), [Document types reference](../reference/document-types.md)
- How-to: [How to track tasks, risks and other register entries](track-tasks-and-risks.md), [How to draft and finish a document](draft-and-finish-a-document.md)
