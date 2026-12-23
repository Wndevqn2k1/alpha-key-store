# Static key store for GitHub Raw

This directory is a **static key store**, not a hosted authentication service. It
is laid out so that one raw text file is fetched for one normalized key.

## What the current client actually requests

The behavior below is measured from the checked-in decompiled source at:

`03_source_patched/Saved/LuaDebug/LuaSource/DFM/BusinessEntrance/0.lua`

- `L27_1` normalizes the key by taking the part before `|`, removing whitespace,
  and converting it to uppercase (`5777-5849`).
- It calculates a SHA-256 digest and requests `base_url .. digest .. ".txt"`
  (`6350-6365`).
- The current `base_url` is a hard-coded Gist URL, not GitHub Raw:
  `https://gist.githubusercontent.com/hoaipro2/c4dadfcf16ce575f4dfc5991d52b2952/raw/`.
- The response body is parsed as `expiry|uuid` (`main.18.1.1`, represented by
  source lines `6375-6736`). `expiry` is either `NOEXP` or `YYYY-MM-DD`.
- `IOS_PLAYER` is treated as an empty/unbound UUID. In that case the client
  continues to its existing Google Apps Script bind path.

Therefore a file in this directory has the form:

```text
<sha256(normalized_key)>.txt
```

with body:

```text
NOEXP|IOS_PLAYER
```

or, for a dated key:

```text
2027-12-31|IOS_PLAYER
```

An actual UUID may be put after the pipe only when it was measured from the
client's existing bind state. Do not invent one: a mismatching UUID is rejected
as “Key da gan voi may khac”.

## Demo file

The repository contains one deliberately non-production demo entry:

- input key: `DEMO1-TEST2-KEY03`
- normalized key: `DEMO1-TEST2-KEY03`
- filename: `717cb1fe461ceff958d7eebe71c42478c8d7f15e4e7773d488f82517439a5477.txt`
- body: `NOEXP|IOS_PLAYER`

It is only for the local smoke check. Replace it with real entries locally and
do not publish real keys in a public repository.

## Generate a key file

From this directory:

```bash
python3 generate_key.py DEMO1-TEST2-KEY03 --expiry NOEXP
python3 generate_key.py ABCDE-12345-ZYXWV --expiry 2027-12-31 --uuid IOS_PLAYER
python3 generate_key.py ABCDE-12345-ZYXWV --expiry 2027-12-31 --uuid <measured-uuid>
```

The generator writes the digest-named file in the selected output directory and
prints the normalized key, digest, and payload. It does not contact a remote
service and does not create or guess a UUID.

Validate all entries before committing:

```bash
python3 verify_key_store.py .
```

## Local HTTP smoke server

GitHub does not execute Python; it serves committed files as static content. To
test the exact file layout locally:

```bash
python3 serve_local.py --root . --port 8787
curl --fail --silent --show-error \
  http://127.0.0.1:8787/717cb1fe461ceff958d7eebe71c42478c8d7f15e4e7773d488f82517439a5477.txt
```

The expected body is `NOEXP|IOS_PLAYER`.

## Uploading to GitHub

Commit the contents of this directory at the **repository root**. For a
repository owned by `OWNER` named `REPO` on branch `main`, the raw base URL is:

```text
https://raw.githubusercontent.com/OWNER/REPO/main/
```

The current game bytecode still points at the Gist URL above. Uploading this
directory to GitHub alone will not redirect the current build to GitHub. The
bytecode/source must be patched to use the GitHub Raw base URL, then rebuilt and
verified in the target build. This scaffold intentionally does not alter that
build-dependent URL.
