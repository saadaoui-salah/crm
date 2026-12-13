# The Outreach Workflow That Runs Itself (Without Spamming Anyone)

> **Platform:** Medium · **Audience:** freelancers, agencies, sales professionals
> · **Angle:** accessible workflow · **Canonical:** none (distinct article).
> **Product links:** 1.

Automation is a multiplier. If your outreach is thoughtful, automation gives you more thoughtful outreach. If it is spam, automation gives you more spam, faster, and a burned domain.

Here is the workflow I would automate, in order, and the parts I would leave to a human.

## The loop

```
Organize → Write → Preview → Send paced → Track → Follow up → Learn
```

## 1. Organize (automate)

Before writing a word, filter the prospect pool: has an email, matches the category, in the target city, not already contacted. Deduplicate addresses. Suppress opt-outs. Move the batch into a stage.

If you cannot answer "who exactly will receive this?", you are not ready to send.

## 2. Write (human)

A template is not a message. Keep it short:

- One specific reason you are writing.
- One question.
- A real signature.

Use placeholders only for facts you actually have: company name, website, category. If the first name is unknown, say "Hi there" instead of inventing one. Fake familiarity is the fastest way to be ignored.

## 3. Preview (automate)

A dry run should list: how many leads, how many are ineligible and why (no email, invalid, duplicate, already sent, already seen), and a few fully rendered messages.

Read the preview. Every time. Broken placeholders and weird fallbacks are only visible when rendered.

## 4. Send paced (automate)

Send in small batches with a delay between messages. A burst of 300 identical emails is the classic spam signature. Leadora's docs recommend roughly 20–30 cold emails per hour, well below provider caps (Gmail: 500/day free, 2,000/day Workspace).

Automate the pacing, not the decision of who to include.

## 5. Track (automate, interpret carefully)

Open tracking is an image fetch. It tells you an image loaded, not that a human read your message. Treat opens as a hint:

- Sent + not opened after a week → try a different subject.
- Opened multiple times, no reply → the message is read but not compelling.
- Replied → the only real signal.

## 6. Follow up (automate the state)

Make the pipeline your follow-up engine:

- Non-responders after 3 days → next template.
- Use "only not seen" so people who already opened do not receive the identical nudge.
- Two follow-ups maximum, then stop.
- Any reply → move forward, immediately.

## 7. Learn (human)

Once a week, look at: replies per stage, which template got responses, which segment stalls. Change one thing at a time.

## What never to automate

- Buying lists.
- Guessing email addresses.
- Ignoring opt-outs.
- Sending without a preview.
- Sending to people who cannot plausibly want what you sell.

## Compliance, briefly

Not legal advice: US CAN-SPAM requires honest headers, a physical address and a working opt-out; EU GDPR requires a lawful basis and transparency; Canada's CASL is stricter about consent. Business outreach using published business contacts is not a free pass to ignore any of it.

## The tools

You can do this with an inbox, a spreadsheet and discipline. It gets easier with a tool that keeps stages and email state together. Leadora (open source, self-hosted) implements the pipeline, templates, dry run, paced sends and tracking described here. Explore how Leadora runs your outreach: <https://github.com/saadaoui-salah/leadora>.

Automate the workflow. Keep the judgment.
