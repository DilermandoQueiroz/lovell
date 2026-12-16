`bump("1.2.3.dev1", "prerelease")` crashes with an `AssertionError`. A development release has no
pre-release segment yet, so the next pre-release is the first one of the same release:
`"1.2.3a0"`. Existing pre-releases keep counting (`"1.2.3a1"` gives `"1.2.3a2"`), and a final
release still moves to the next patch (`"1.2.3"` gives `"1.2.4a0"`).
