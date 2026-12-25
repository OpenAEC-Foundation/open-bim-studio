# Local worksharing pilot

[Issue #132](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/132)
is a later roadmap item. This is a proposal for the future owner of
`collaborate/`. Studio currently merges edits at save time. It does not
broadcast changes to other editors.

## What we can already test

Two editors start with the same pair of walls. Eva changes one height and
Sam changes the other. The file should contain both heights after both
saves, regardless of who saves first. An unknown decimal must survive with
every digit. If Eva deletes the wall Sam edits, or both add different walls
at the same path, the second save must stop and name the affected path.

Run the [storage tests](../../exchange/ifcx/save/src/tests/peers.rs)
from the repository root with the pinned dependency.

```sh
cargo test --locked --manifest-path exchange/ifcx/save/Cargo.toml
```

These tests pass two projections and successive file contents to the real
[save adapter](../../exchange/ifcx/save/src/lib.rs). They exercise merge
decisions in memory. They cannot establish atomicity across processes,
latency or delivery of live updates.

## Proposed first session

Use a single local coordinator for each document. A peer mesh would need
to reconcile divergent histories after each partition. One coordinator
can order accepted transactions, allocate new IDs and reject stale edits
before anyone publishes them. Start with two processes on one computer.
Keep networking disabled for ordinary sessions.

1. The host chooses a project and starts a private session. A second
   editor joins with an invitation scoped to that project. An invitation
   grants no access to arbitrary file paths. Send a project identifier,
   revision and snapshot. Check the schema before accepting changes.
2. On commit, send the session ID, a unique operation ID, base revision,
   touched elements, read dependencies and proposed values. Include
   endpoints and hosts when an edit depends on them. Never send live
   pointers or temporary selection and camera state.
3. Use optimistic ownership per element for the pilot. Accept independent
   updates. For a changed dependency or overlapping edit, preserve the
   local draft, show both revisions and identify the conflicting element.
   Reject the entire transaction if any reference becomes invalid.
4. Persist the accepted revision and operation ID together before
   acknowledging it. Broadcast the accepted values in revision order.
   Ignore retries of an accepted operation. Recover a revision gap from
   a fresh snapshot before allowing another commit.
5. Apply each remote transaction once. Keep it separate from local undo.
   Undo proposes a compensating change against the latest revision and can
   itself conflict. Losing contact freezes shared commits. Offer a private
   recovery copy and display which edits were acknowledged.

The [model journal](../../bim/bim_model.dl) tracks changed IDs and may
restart on undo. The [evaluator](../../elements/planar/bim_evaluate.dl)
uses list identity and a cursor. Those are useful for refreshing geometry.
The coordinator needs its own revision sequence and transaction data.

## Boundaries and rollout

- Test on loopback first. For LAN work, prefer explicit invitations with
  authenticated, encrypted connections and expiry. Defer automatic
  discovery until office administrators can control it. Keep the existing
  automation server bound to loopback.
- The coordinator alone publishes IFCX through `ifcx-save`. Check for
  external edits immediately before replacement. Stop on conflicts.
  Preserve untouched bytes and third-party fields under #178 and #181.
- Publish a consistent checkpoint to IFC Git for history under #120.
  SuperCloud Docs is a separate publishing target that requires user
  confirmation. Neither target participates in ordering live edits.

## Acceptance before enabling the pilot

| Test with two actual editors | Required observation |
|---|---|
| Edit different walls without manual saves | Both sessions show both changes and the same revision. Record time to display on each side. |
| Edit the same wall, then delete a host while a dependent opening changes | The second operation is refused with its path. No partial edits or orphaned elements remain. |
| Create two objects from identical starting snapshots | Both get distinct persistent identities. Reopening retains both. |
| Undo a local edit after receiving a remote one | Only the intended local change is reversed. |
| Disconnect after commit but before acknowledgement | Reconnecting and retrying produces one change and one undo record. |
| Stop the host during publication | The latest acknowledged revision can be recovered. The previous complete IFCX remains readable. |
| Join with an expired invitation or a different project | No model data is disclosed or changed. |

Before implementation, the owner and maintainer must agree on coordinator
hosting, element-level conflicts versus finer ownership and the LAN
invitation policy. Record that decision and the two-editor results on #132.
