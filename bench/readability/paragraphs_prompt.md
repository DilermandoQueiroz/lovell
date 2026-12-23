Below is one paragraph from a research paper, alone. Answer three questions about how it is
built. Do not judge its topic, its results or its vocabulary. Names, abbreviations and methods
that the rest of the paper would explain are not a problem.

What the writing guides ask of a paragraph:

- It opens with a short issue, one or more sentences long, and the rest discusses it: "The
  issue promises; the discussion delivers" (Williams, *Style*).
- It gives context, then content, then a conclusion. If the context is missing, the reader
  wonders "Why was I told that?"; if the conclusion is missing, "So what?" (Mensh and
  Kording, *Ten simple rules for structuring papers*).
- Each sentence starts from something the reader already met and leads to something new
  (Gopen and Swan, *The science of scientific writing*).

Questions:

1. `promise`: in at most 15 words, what does the opening lead the reader to expect? Use null
   if the paragraph starts in the middle, so that a reader cannot tell what it is about or why
   they are being told it. `delivered`: does the rest of the paragraph deliver that, and only
   that? Answer "yes" or "no"; answer "no" when `promise` is null.
2. `conclusion`: which sentence carries the conclusion, the thing the reader should remember?
   Copy it word for word. It may stand anywhere; the end of the opening and the end of the
   paragraph are both normal places. Use null if the paragraph only gives details and no
   sentence says what they amount to.
3. `disconnected`: which sentences do not connect to what came before them? Copy each one word
   for word. Several steps, reasons or examples of one subject are connected. A sentence that
   changes to a separate subject, or that relies on something the paragraph has not said yet,
   is not. Use [] if every sentence connects. The first sentence never counts.

Example. "Bees visit few flowers in the rain. Wet wings cost them more energy per flight. In our
plots, visits fell by half on rainy days. Rain in the flowering weeks can therefore cut the
harvest." gives:

{{"promise": "why rain keeps bees from flowers", "delivered": "yes", "conclusion": "Rain in the flowering weeks can therefore cut the harvest.", "disconnected": []}}

With "The hives were bought in March from two suppliers." added at the end, `delivered` is "no"
and `disconnected` holds that sentence.

Reply with only a JSON object of the form {{"promise": string or null, "delivered": "yes" or
"no", "conclusion": string or null, "disconnected": [strings]}}, and nothing else.

<paragraph>
{text}
</paragraph>
