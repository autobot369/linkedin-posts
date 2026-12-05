<!-- Sample: every person, product and event here is invented. -->

I spent two days chasing a bug in a sync job.

The fix wasn't more code. It was less.

A retry wrapper I'd added "just in case" was sending every request twice.

What I'd do differently:
→ Question the code I wrote to be safe
→ Log what is actually sent
→ Delete first, then debug

This won't fix every bug. It fixed this one.

What's the best thing you ever deleted?

#engineering #debugging
