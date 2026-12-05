I checked 100 search keywords for a small tool I could build.

Zero passed.

I wanted a side project: small utilities that could rank on Google. Before writing any app code, I set the pass rules, then tested 50 US keywords and 50 across Singapore, India, Malaysia and the Philippines.

Every results page had an AI Overview. None of the 100 cleared my bar, so I stopped that plan.

It stung a little. It also cost under $8, and I hadn't built the wrong thing.

So I've open-sourced the checker: kill-before-build.

The idea is simple. The AI finds and reads the evidence, but it doesn't get to decide. Plain code does.

→ Scraped quotes are checked word for word against saved records
→ Spending on paid data is capped
→ Verdicts are logged, so rejected ideas don't quietly come back

It has limits. Code can prove a quote exists, not what it means. And a pass isn't proof of demand, only a reason to run a real test.

It's a Claude Code skill plus a few Python scripts, MIT licensed:
https://github.com/autobot369/kill-before-build

What's an idea you wish you'd killed sooner?

(Screenshots show invented examples.)

#buildinpublic #sideprojects #opensource
