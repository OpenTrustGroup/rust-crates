# Forked external Rust crates

Crates vendored here rather than under `vendor/` because their source differs
from the version published on crates.io.

`vendor/` is generated output: `cargo vendor` rewrites it wholesale on every
`fx update-rustc-third-party` run, so an edit made there survives only for as
long as something keeps re-applying it. A crate that needs a source change is
redirected out of the vendored set instead, by an entry in the
`[patch.crates-io]` section of `//third_party/rust-crates/Cargo.toml`:

```toml
[patch.crates-io]
tokio = { path = "forks/tokio" }
```

Nothing re-applies a patch, and nothing has to: the sources here are ordinary
checked-in files. The flip side is that a version roll re-applies the change by
hand, so keep each fork's divergence as small as it can be.

Reach for a fork only when the gap is genuinely in the crate's source. A cfg or
a rustflag belongs in a `[gn.package]` entry above the generated marker in
`Cargo.toml`, and an environment variable belongs in the regenerator, where
neither costs a fork. `mio` and `json5` are configured that way today.

## What each fork must carry

A `fuchsia.patch` in its root: the complete delta against the published crate,
as `diff -u` with `a/` and `b/` prefixes. It must apply with `patch -p1` to the
pristine crates.io source for the version in `Cargo.lock` and reproduce the
fork exactly. That file is the answer to "what did we change here" — without it
the divergence is invisible, because a fork arrives as one bulk commit with no
upstream history to diff against.

Regenerate it whenever the fork changes:

```
diff -u --label a/<file> <pristine>/<file> --label b/<file> forks/<crate>/<file> \
    >> forks/<crate>/fuchsia.patch
```

And a `README.fuchsia`, answering:

* What is this crate used for?
* Are there any use restrictions? i.e. only for development hosts
* What differs from upstream? Include a changelog if feasible.
* Are there any restrictions to how it should be rolled?
* Is there anything else which makes this dependency "special"?

It must also carry a license file, named by that `README.fuchsia`.

## Marking what changed

Mark a divergence in the source the way the rest of the tree marks a port, so
`git grep` finds it without a diff against crates.io. See the porting workflow
in `//AGENTS.md`.

A change that fills a gap the crate leaves on this platform is an ordinary
edit: make it in place and leave a plain English comment saying what it does
and why upstream has nothing. Do not add a marker; the diff shows the extent.
`forks/tokio` adds a Fuchsia arm to `get_peer_cred` this way.

A feature this platform cannot support is different. Put
`// [PORT-BLOCKED] <reason>` immediately before the original code, preserved in
a `/* ... */` block, and keep the replacement or skip path next to it.
`forks/rand` disables a `pthread_atfork` failure check that way, because
Fuchsia has no `fork()`.

Preserve the crate's existing comments either way.

## Rolling a fork to a new version

The published crate has to come from `cargo vendor`, so temporarily stop
redirecting it:

1. Comment out the crate's line in `[patch.crates-io]`.
2. Run `fx update-rustc-third-party`. The pristine crate lands in
   `vendor/<crate>`.
3. Delete the contents of `forks/<crate>`, keeping `README.fuchsia` and the
   license file.
4. Move `vendor/<crate>/*` into `forks/<crate>/`.
5. Re-apply the divergence with `patch -p1 < forks/<crate>/fuchsia.patch`,
   fixing up any rejects by hand, then regenerate `fuchsia.patch` against the
   new pristine source and update the `README.fuchsia` changelog.
6. Uncomment the line from (1).
7. Run `fx update-rustc-third-party` again, which drops `vendor/<crate>` and
   points the generated `BUILD.gn` back at the fork.

Confirm the result: `BUILD.gn` should give the crate a `crate_root` under
`forks/`, and `vendor/<crate>` should be gone. Applying `fuchsia.patch` to a
fresh copy of the crates.io release for the version in `Cargo.lock` should
reproduce `forks/<crate>` exactly — that round trip is the check that the
recorded delta is complete.
