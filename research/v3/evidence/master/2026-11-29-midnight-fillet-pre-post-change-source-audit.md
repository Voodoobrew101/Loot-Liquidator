# Midnight cooking salvage: pre-change exact source vector and post-change applicability hold

Reviewed 2026-11-29T19:06:29.264Z; research head before evidence addition `e74c114e2bb8b34682b0a0762d19fd0194369e46`. Existing published evidence only. No game experiments, pricing snapshot, or runtime changes. This is a source-review note, deliberately not a machine-admitted drop row: historical regime and present recipe-selector applicability require distinct review.

## Original published early-access study

- Original: https://www.reddit.com/r/woweconomy/comments/1rj46tb/thalassian_filet_and_a_tiny_bit_of_data/ — u/-WhatAreYouHiding-, published 2026-03-02. Author later warns of changed yields around 2026-03-27. Exact at-cast build not supplied.
- Author reports Cooking skill 100 + 13 equipment, 5% displayed Resourcefulness. Author says output means exclude Resourcefulness procs; do not infer actual net consumption or count reprocessed refunds.
- Output is Thalassian Filet, now Fillet, item 253403 (https://www.wowhead.com/item=253403/thalassian-fillet). Original post links Cooking recipe 1259655 (https://www.wowhead.com/spell=1259655/thalassian-fillet), whose current tooltip states one fish per cast, skill/rarity-dependent output and salvage effect 103. This supports identity and original one-fish interpretation, not every current selector/batch.
- Source-provided counts, preserved separately by input:
 
| Input | Item ID | Source-reported fish | Output units | Source-reported average per fish |
|---|---:|---:|---:|---:|
| Shimmer Spinefish | 238370 | 112 | 565 | 5.045 (rounded) |
| Sin'dorei Swarmer | 238365 | 400 | 2041 | 5.1025 |
| Sunwell Fish | 238384 | 300 | 1509 | 5.03 |
| Lucky Loa | 238376 | 1000 | 5053 | 5.053 |

Input identity cross-checks: https://www.wowhead.com/fr/item=238370 ; https://www.wowhead.com/item=238365/sindorei-swarmer ; https://www.wowhead.com/ptr/item=238384/sunwell-fish (PTR catalog identity only); https://tradeskillmaster.com/retail/us/items/238376 (identity only, not rate or price).

Shimmer Spinefish original outcome counts: `{"3":23,"4":19,"5":24,"6":22,"7":24}`. Count sum 112; weighted units 565; arithmetic matches author. Source says 112 fish and records each outcome, not explicitly zero or failed attempts; do not infer any separate zero bin or all-attempt success probability. Other three cohorts are aggregate totals only. No per-species probability or histogram inferred. Source also separately reports 24 Resourcefulness events in 1700 crafts each saving one fish. Do not assign those events across individual species, substitute 5% displayed stat for empirical frequency, or add saved fish to output. 1700 is source-stated refund denominator and is not the combined 1812 nominal fish across all four cohorts. Preserve as separate input-saving field.

## Changed regime and conflicting current references

- Original author edit flags change around March 27. Independent commenter Donyil reports March 27 ranges: Root Crab and Sin'dorei Swarmer 1–3; Sunwell Fish and Restored Songfish 2–5; Shimmer Spinefish and Hollow Grouper 1–3; Blood Hunter 3–9. No N, exact skill, histogram or verified output means. The suggested Blood Hunter mean is expectation, not a measured average.
- Related thread https://www.reddit.com/r/woweconomy/comments/1s5besi/salvage_fish_to_thalassian_filet_fixed_nerfed/ is by the same Donyil; do not count as separate independent observation from that author's comment. crabovan corroborates named Sin'dorei Swarmer 1–3, Restored Songfish 2–5, Hollow Grouper 1–3; blayndle reports Lucky Loa 3–6 and Blood Hunter 4–9. N, build and comparable profile unknown. crabovan's 5.5 average explicitly refers to pre-change context, not current.
- Wowhead item 253403, Phandera edited comment: after the change, about 1.8 per white/green fish and 3.6 per blue fish, no named mix, counts or exact build. MrsVanguard reports three fillets per Shimmer Spinefish in a separate comment, N/date/build/skill not explicit. These conflict with using one uniform rarity or historical mean. Do not multiply or combine.
- https://warcraft.wiki.gg/wiki/Thalassian_Fillet describes five inputs and fixed five output, whereas current native recipe tooltip says one fish with variable output. Hold the batch/selector conflict; it could be a stale wiki entry or a different recipe variant, not evidence of an exact current recipe. Do not turn either into a universal yield. No official exact change date recovered in targeted search.

## Pipeline disposition

Main `7f992f5ecbd9ee6f1d46b91f778c83ea8b8f6c78` tools/research_methods.py allows generic Craft with explicit compatible profession, exact recipeID/expansionID, consumed item, batch and scoped profile; it does not define a Fillet method. Main code search for recipe 1259655, output 253403, source thread IDs 1rj46tb/1s5besi and Shimmer Spinefish returned no results; filename search of current research role/master evidence found no dedicated fillet record. This is a bounded search, not exhaustive proof of absence. Existing backlog team sources are not replayed. New historical measurements are preserved here; they are not current applicable estimates or an automatically admitted ordinary craft recipe. Keep old and new epoch separate. Need exact native current recipe selector/batch, build and scoped output data with actual consumed counts; inspect actual generic Craft valuation/action integration before enabling. Never invent an observed current cast or apply legacy 5/filet rate to all current fish.
