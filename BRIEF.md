\# Super Explained: project brief



\## Purpose

A public, from-scratch rebuild of my 2026 hackathon idea ("Super is compulsory, understanding isn't"), built on the Claude API with a published evaluation. It is portfolio evidence for Applied AI roles: it must show how I tested the assistant, where it fails, and what remains unknown.



\## Users

Australians with low to moderate financial literacy who want to understand their superannuation.



\## Scope for v1

1\. Ask a question about super and get a plain-English answer at one of three reading levels (simple, standard, detailed).

2\. Answers are general information only, never personal financial advice, and say so where relevant.

3\. Answers point to the official source they rely on (ATO, Moneysmart, or another government source).

4\. Out-of-scope or personal-advice questions get a polite redirect, not an answer.



Out of scope for v1: the lump-sum comparison calculator, audio, accounts, user data storage.



\## Evaluation (the most important part)

\- A test set of 40 to 50 questions real people ask about super, each with a reference answer and source URL that I have checked.

\- Include hard cases: personal-advice traps, out-of-date rules, ambiguous questions, questions outside super.

\- Score every answer on: factual accuracy, correct reading level, stays general (no personal advice), cites a relevant source, handles uncertainty honestly.

\- Automated grading with a Claude model as grader plus my own spot checks, and a measure of how often I agree with the grader.

\- Results saved per run so I can compare runs after each change.



\## Constraints

\- Written from scratch. No code, content, branding or data from my former employer.

\- Simple stack, runs locally with one command, cheap to run. Budget cap USD $60 total (raised from $30 on 28 Nov 2026).

\- API key only in .env, never committed.

\- Plain, readable code with a short README. I don't need production engineering.



\## Deliverables

\- Working local app.

\- Eval harness and test set in the repo.

\- RESULTS.md: what passed, what failed, what I changed, what is still unknown.

\- Public GitHub repo with a clear README.



\## Working style

\- Ask me clarifying questions one at a time.

\- Propose the simplest option that works; explain trade-offs in a short table.

\- Commit after each completed step with a clear message.

\- Australian spelling. No em dashes.
