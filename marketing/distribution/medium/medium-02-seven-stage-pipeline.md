# The 7-Stage Pipeline I'd Give Every Small Agency

> **Platform:** Medium · **Audience:** agencies and freelancers · **Angle:**
> business workflow · **Canonical:** none (distinct article).
> **Product links:** 1.

Most small agencies do not have a pipeline problem. They have a naming problem: everyone means something different by "lead", "prospect", "opportunity" and "client", so nothing can be counted and nothing gets followed up.

A pipeline fixes that by forcing shared words. Here is the seven-stage board I would hand any small agency on day one, and the rules that make it work.

## The stages

```
New Inquiry → Contacted → Qualified → Proposal Sent → Negotiation → Won → Lost
```

This is exactly what Leadora seeds by default, but the stages matter less than the rules:

| Stage | Meaning | Exit rule |
|---|---|---|
| New Inquiry | A prospect exists with contact data | You decided it is worth contacting |
| Contacted | At least one outreach message sent | They replied, or 7 days passed |
| Qualified | They replied and have a real need | You promised a proposal |
| Proposal Sent | A concrete offer is with them | They responded to it |
| Negotiation | Scope/price is being discussed | Signed or refused |
| Won | Money agreed | – |
| Lost | No, or no response after last nudge | Can be re-opened later |

## Three rules that make it stick

**1. One card, one business.** Duplicates destroy trust in the board. Deduplicate before the pipeline, not after.

**2. A stage change is an event, not a mood.** Moving a card to "Contacted" should correspond to an actual email, call or message. If the card is in the wrong place, you cannot count anything.

**3. Every column has an owner action.** If nobody does anything with "Proposal Sent", merge it into "Qualified". Empty stages are decoration.

## What the card must know

Minimum viable record:

- Business name, contact name, email, phone, website
- Category and city (for segmentation)
- Last contact date and last template
- Whether the email was sent, opened, failed
- A one-line note about the last conversation

The note is the most valuable field and the one everyone skips.

## The follow-up cadence

The board *is* the cadence:

- Day 0: first email, move to Contacted.
- Day 3: follow-up #1 (softer, different angle).
- Day 7: follow-up #2 (short, value-first).
- Day 14: last nudge, then Lost (or park in "Lost – revisit").
- Any reply: Qualified immediately.

The point is that "who do I follow up with today?" becomes a filter ("Contacted, last contact > 3 days"), not a memory test.

## Do not over-tool it

You do not need enterprise software to run this. You need something that enforces stages and stores contact history. A self-hosted tool like Leadora (open source, Django + React + SQLite) is one option: stages are editable records, the lead pool filters server-side, and email status shows on the cards. A shared spreadsheet with strict columns can survive one person for a while, but it cannot enforce the rules above.

Whatever you choose, the test is the same: can you answer "who should I contact today, and what happened last time?" in under a minute?

## Start tomorrow

1. Write your stage names on a wall.
2. Deduplicate your current list.
3. Move every existing prospect into exactly one stage.
4. Pick the three cards you will act on tomorrow.
5. At the end of the week, count how many moved.

The board is not the business. It is the thing that stops the business from leaking.

If you want to see how Leadora implements this, explore how Leadora can help organize your lead generation workflow: <https://github.com/saadaoui-salah/leadora>.
