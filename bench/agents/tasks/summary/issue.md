`short_help` cuts a command's help to its first sentence, but it treats every word ending in a
period as the end of a sentence: `short_help("Compare apples vs. oranges in detail.")` returns
`"Compare apples vs."`. A period ends the sentence only when it closes the text or the next word
does not start in lowercase; otherwise it belongs to an abbreviation. Truncation to `limit`
with `"..."` keeps working as before.
