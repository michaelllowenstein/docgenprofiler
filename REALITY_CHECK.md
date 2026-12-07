# Reality check: local OpenText xPression/Exstream install

Short version: there is no legitimate self-serve trial of the real xPression
or Exstream Design and Production product. These are license-gated enterprise
installs (app server + design database + license file), not something you
download from a public page. OpenText's own developer community's standard
answer to "where's the free developer edition" is: if you're working for a
client with an active support contract, you can get access to the full
product download -- otherwise, no.

What's actually useful to you without client access:
- OpenText's hosted guided demo/tour pages -- UI vocabulary only, not hands-on.
- Publicly available Exstream "Getting Started" / Design and Production
  documentation -- Exstream is xPression's sibling/successor in the same CCM
  family, and most of the vocabulary (Design Manager, Designer, design
  database, design objects, check-in/check-out) carries over directly.
- OpenText developer forums -- occasional real troubleshooting threads.

Realistic path to actual hands-on xPression access: the client, once you're
engaged. That's normal for this category of software.

So: don't spend prep time chasing an install you can't get. Spend it on this
archive instead -- it drills the transferable skill (template-defect triage,
migration/version-upgrade validation, cross-runtime output parity, batch vs.
on-demand generation) using open tooling, so you walk in already fast at the
actual diagnostic work, regardless of which specific product's UI you're
looking at on day one.

See ../claude/OpenText_xPression_Crash_Course.md (project doc) for the fuller
terminology/architecture writeup, and ../claude/docgen-profiler_Runbook_and_Local_Setup.md
for the original spec this archive implements.
