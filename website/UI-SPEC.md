# UI spec

## Audience and job
A reader who knows what a language model is but not this paper, most likely the paper's authors or a student in their lab. In one visit they learn what Sparse Feature Circuits set out to show, how its faithfulness test works, how close our local rerun of that test came, and what changed when we swapped the ablation values. The job of the page is one comparison: the same circuit scored three ways on one real sentence pair.

## Direction
- Product: a study page for one interpretability paper and one ablation test, for researchers who read results closely.
- Character: exact, patient, a little dry.
- World: a lab bench with a wiring ledger. Hairline rules, small tags on cables, figures in a monospaced face.
- Moment: the case bench, where one sentence pair shows three bars side by side, and the strip of 97 gaps below it.
- Signature: the number tag. Every ablation source carries a small `sg` or `pl` tag (or `mix` for the mean), because the whole study is about what number the replacement values carry.

## Type pairing
Baskerville (system serif on macOS, Georgia fallback) for headings at weight 400; Avenir Next (system sans fallback) for text and controls; Menlo for every figure and the number tags, with tabular figures. Sizes: 0.875, 1, 1.25, 1.75 and 2.5 rem. Weights 400 and 500 only.

## Palette with contrast
Neutral ramp tinted toward blue-grey ink. Light: page #f6f5f1, panel #ffffff, text #1c2326 (15.94 on panel), muted #4c575c (7.43 on panel). Accent #008e99 for lines and large figures only (3.94 on panel); accent text #00636b (7.01). Dark: page #121719, panel #1b2225, text #e6eaeb, muted #a9b4b8, accent line #2fb8c3, accent text #5cc9d2. All pairs are listed in palette.json and checked by `prt contrast`. The accent marks the opposite-number donor, the one arm that matters; same-number donor is the muted ink, mean ablation the lightest neutral.

## Spacing
4px grid. Section gap 48, group gap 24, inside a group 8 to 12. Panel padding 24 on desktop, 16 on phone. Page edge 32 on desktop, 16 on phone. Reading column capped at 44rem; the bench may use up to 72rem.

## Layout archetype
Bench split. First screen: the question and what the paper showed on the left, one saved example pair on the right with its link into the bench. Then the paper section, our test section, the case bench, and disclosures for methods and limits, evidence and sources. At narrow widths everything stacks into one column.

## Signature visualisation
One measured chart: a strip of the 97 per-pair gaps d at the chosen circuit size, one tick per pair on a shared axis, the cohort mean as a labelled rule, and the selected pair drawn in the accent. It is drawn from the research object itself: each tick is one sentence pair that went through the circuit.

## Control states
Select, radio and buttons are at least 44px tall, with a 3px focus outline. Hover is a surface step; press is a 1px translate. Disabled play shows muted text. Loading uses aria-busy on the status line; failure shows an explanation and Retry.

## Motion
One playback: "Step through" walks through 8 pairs spread from the smallest to the largest gap, about 1.5 s each, started only by the user, pausable, stopped when the tab is hidden, and replaced by the static view under reduced motion (the button is hidden). No other animation.

## Copy tone
Plain sentences, numbers with denominators, setting named in every heading. The differing result is framed as a difference in ablation setup, inside the study section, not on the first screen.

## References used
1. The paper's Figure 3 (faithfulness against node count): kept faithfulness as the unit and node count as the named setting in headings.
2. Unslop by Damir Sokolovsky (CC BY 4.0), signs list: removed uppercase labels, pills, glows and gradients; one accent used for one meaning.
3. Lab notebook and wiring ledger pages: hairline rules and small tags became the number-tag signature.
4. Strip plots in statistics texts (one mark per unit): chosen over a histogram so a visitor can see their selected pair among the 97.
