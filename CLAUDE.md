# Rules for every session

Research prototype, simulation only. Owner: Andrew Azelton.

## Never
- Commit .env, keys, tunnel credentials, voice recordings, the agency formulary or WMS text.
- Touch a live checkout, a running service, its .env, or ~/pocket-web.
- Loosen a gate, or change signed words, doses or cards. Signing is the owner's act.
- Serve a missing, unsigned or uncited value. It holds.
- Leave signed content changed but unsigned. If a job needs that, stop and ask.
- Send project text to a cloud model, speech or embedding service from the product code.

## Every change
- One job per PR, in its own worktree, based on its target branch, never stacked.
- Failing test first, in its own commit. Full suite before pushing.
- Fix now only a wrong dose or a dangerous instruction. Log everything else as a finding in docs/log/.
- Doses, cards, routing and holds: replay with 0 newly released.
- Replay output goes in <worktree>/replay-out/, with absolute paths.
- Replay output never goes in /tmp, a shared folder or the main checkout.
- The dose check stays indication-specific.
- Wording and format changes must not change what is decided, held or dosed.
- An answer that moves between held and served is quoted in the report for the owner to approve.
- Test servers run on their own port, never the live service.
- If a model, key or file is missing, record it and stop that part. Never substitute.

## Merging
- The owner merges anything signed, anything on main, the public site and Pocket.

## Reporting
- End every job by saving a report to ~/report.txt: PR numbers, what changed, what failed, and what you need from the owner. Short and plain.
- Say anything you found that was not asked for.
