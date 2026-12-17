# Atomic laboratory commits

Publish the implementation, tests, and CI workflow changes in **one commit**.
Avoid individual file updates that trigger Actions on incomplete intermediate states.

Using GitHub Git Data API: create one tree based on the current main commit;
create one commit with main as its parent; update main once with an expected
HEAD SHA. Verify the Actions runs for that exact new commit and provide direct
run links with their actual conclusions.
