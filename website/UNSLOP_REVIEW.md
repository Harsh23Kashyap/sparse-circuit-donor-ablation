# Unslop review

Signs list: Unslop by Damir Sokolovsky, CC BY 4.0, commit 620163e (references/signs.md). Screens reviewed as images: desktop home, tablet at 200% text, phone at 250% text (3 of the 14 QA screenshots).

## Found and fixed
- Copy: automatic hyphenation split words at line ends ("fea-tures", "de-velopment") in the lede and lists. Hyphenation is now manual for paragraphs, list items and definitions.
- Type: at 200% text the arm scores wrapped inside the number ("0.90" then "0"). Figures no longer wrap and the result list uses the full column.
- Layout: at 250% text the bar labels squeezed beside the bars, and the export note's code path pushed the page wider than the phone. Bar rows stack label, bar and value on phones; code wraps anywhere.
- Layout shift: the footer moved when the saved results arrived (CLS 0.08). The main column now holds at least one screen height, so the shift happens below the fold.

## Checked and absent
No gradients, glows, blobs, glass cards, emoji, sparkle icons, pill badges, uppercase tracked labels, exclamation marks or hype words. Headings use weight 400. One accent, used for the opposite-number donor (bar, tag, tick, figure) and the two primary actions. One chart with one highlight colour; other marks are neutral steps. No motion except the user-started step-through, which is hidden under reduced motion.

## Not done
The tablet and phone screenshots were not reopened after the last fixes (screenshot budget of 3 used); the QA rerun passed 40 of 40 checks, including the enlarged-text overflow and narrow-column checks.
