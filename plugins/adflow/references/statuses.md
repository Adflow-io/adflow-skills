# Keeping statuses in Adflow up to date

**Role in the machine:** every skill that takes a concept or a brief to its next step also updates the status there, so
the overview in Adflow shows where the work really is. Skills: `concept`, `video-brief`, `designer-brief`,
`inspiratie-remake`, `footage-to-brief`, `video-montage`, `static-qa`, `meta-launch-prep`.

**Client-agnostic.** This file contains no client data.

## What each status means

| Status | Meaning |
|---|---|
| Backlog | An idea or a draft. Nobody works on it yet |
| Todo | Approved and ready to be picked up |
| In progress | Someone is working on it |
| Review | The work is delivered and waits for feedback |
| Revision | There is feedback, the maker delivers a new version |
| Ready | Approved, the creatives can be launched |
| Done | Finished: the ads are in Meta, or the delivery is used |

Review and Ready are the signals other people work from: a strategist looks for briefs in Review, a media buyer for
briefs on Ready. So do not skip them when someone else takes the next step.

## Which status after which step

| What just happened | Creator brief | Editor or designer brief | Concept |
|---|---|---|---|
| Concept made, no brief yet | | | Backlog |
| Brief written, user still has to approve it | Backlog | Backlog | stays |
| Brief approved and ready for the maker | Todo | Todo | In progress |
| Maker has started, or part of the files is in | In progress | In progress | In progress |
| All files delivered, nobody has judged them yet | Review | Review | In progress |
| Feedback given, a new version is needed | Revision | Revision | In progress |
| Delivery complete and accepted by the user | Done | | In progress |
| All creatives the brief asks for approved | | Ready | Ready, when every brief is Ready or Done |
| Launch ready in Drafts, not sent | | stays Ready | stays |
| Every planned ad of the brief arrived in Meta | | Done | Done, when no brief is open |

These are the default names. Read which statuses the brand's other concepts and briefs use. Do the brand's AI
instructions describe its own flow, follow that. Never invent a status; no fitting one means: leave it and say so.

## Rules
1. **Update it as part of the step.** No separate question: the user's OK on the step is also the OK for the status. Do
   it after the step has worked, not before.
2. **Read the current status first, and only move forward,** in the order of the first table. It is already further,
   or the item is cancelled or archived: leave it. The one step back is Revision to Review, when a new version is in;
   anything else only when the user asks.
3. **Only the items of this step:** the brief you worked on and the concept above it. Never other briefs or concepts.
4. **Done needs proof.** Count the variants the brief asks for against what is there and approved. An open point, a
   missing variant or an ad that is still being sent: not Done. "Queued" is not arrived.
5. **The concept follows its briefs.** Read all its briefs before you set it to Done. A brief that is still open keeps
   the concept from Done; name that brief.
6. **Status only.** Do not change the assignee, due date, priority or cycle along with it, unless the user asked.
7. **Read it back and report it in one line,** for example: "Status: editor brief 12.2 to Done, concept 12 stays In
   progress (brief 12.3 is open)." Changing it failed: say so, and do not call it updated.

## Files (assets) and ads
- **Files have a review status in Adflow** (Not reviewed, In review, Approved, Needs changes, Rejected). Set it only
  when the connection offers a way to do that, and only after the user approved that exact file. No way to set it: name the files and ask
  the user to approve them in Adflow. Never fake it with a tag or a comment, and never say that it was done.
- **Ads get their status from the launch and from Meta.** Do not set it by hand. Read it, and report what it says.
