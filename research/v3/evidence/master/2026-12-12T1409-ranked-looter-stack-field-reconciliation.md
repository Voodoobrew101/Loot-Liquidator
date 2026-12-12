# T0026 — ranked source-field reconciliation, 2026-12-12 14:09 UTC

Coordinator review of the Midnight worker's 13:10 checkpoint at research revision `959f63d0d820bcac1c2f1454a0fdb6e5107782e5`. Current branch read before this evidence commit: `6f7987723f4d521b6343443595c6d6cf0a918f55`. Main reviewed: `46f297c2d0da479b72a603d21ce36e0f8054b91a`. This is a narrow post-cutoff source-field change, not a recatalogue. No independent cohorts or measured casts added.

Three original LIVE Wowhead item-page HTML documents were fetched independently through a live raw-HTML reader (HTTP 200 each; maxAge=0). The embedded disenchanting Listview declares _totalCount and note itemdisenchanted_format. The exact compact data-array fragments below were transcribed from that returned source and their UTF-8 SHA-256 computed independently in Python. Hashes refer to the reproduced fragments, not the entire HTML response. All ten output IDs, count/outof and [1,1] positive-stack endpoints match the worker's reported rows. The rank crosswalk agrees with the already catalogued Corewright's rows (243602/243603 shard ranks 1/2, 243605/243606 crystal ranks 1/2). Website quality is item rarity, not reagent rank.

## 250019

Original: https://www.wowhead.com/item=250019/leafdrape-of-the-luminous-bloom

Returned preview URL: https://www.wowhead.com/item=250019/leafdrape-of-the-luminous-bloom?bonus=13335:12806

Source denominator 19; reproduced data fragment SHA-256 `214990cf0052b8f14cd9cc09925385aa3a45541c0591bbe55677dcab982cb9f7`.

```json
[{"classs":7,"displayName":"Dawn Crystal","flags2":-2147459072,"id":243605,"level":80,"name":"Dawn Crystal","quality":4,"slot":0,"source":[15],"subclass":12,"count":12,"stack":[1,1],"outof":19,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":12,"outof":19}}}}},{"classs":7,"displayName":"Dawn Crystal","flags2":-2147459072,"id":243606,"level":80,"name":"Dawn Crystal","quality":4,"slot":0,"source":[15],"subclass":12,"count":7,"stack":[1,1],"outof":19,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":7,"outof":19}}}}}]
```

Rank-linked source occurrence fractions (not independently established P(hit)): 243605: 12/19; 243606: 7/19. Positive-stack endpoints are one unit per listed positive stack; no histogram or independently established operation-level Q/H.

## 251204

Original: https://www.wowhead.com/item=251204/corewrights-zappers

Returned preview URL: https://www.wowhead.com/item=251204/corewrights-zappers?bonus=13440:12806

Source denominator 57; reproduced data fragment SHA-256 `4d1e9463293ba6251b9a680b2a3ce00af6f6f435f175967dfd7047b09ea316d2`.

```json
[{"classs":7,"displayName":"Radiant Shard","flags2":-2147459072,"id":243602,"level":80,"name":"Radiant Shard","quality":3,"slot":0,"source":[2,15],"subclass":12,"count":17,"stack":[1,1],"outof":57,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":17,"outof":57}}}}},{"classs":7,"displayName":"Radiant Shard","flags2":-2147459072,"id":243603,"level":80,"name":"Radiant Shard","quality":3,"slot":0,"source":[15],"subclass":12,"count":3,"stack":[1,1],"outof":57,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":3,"outof":57}}}}},{"classs":7,"displayName":"Dawn Crystal","flags2":-2147459072,"id":243605,"level":80,"name":"Dawn Crystal","quality":4,"slot":0,"source":[15],"subclass":12,"count":22,"stack":[1,1],"outof":57,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":22,"outof":57}}}}},{"classs":7,"displayName":"Dawn Crystal","flags2":-2147459072,"id":243606,"level":80,"name":"Dawn Crystal","quality":4,"slot":0,"source":[15],"subclass":12,"count":14,"stack":[1,1],"outof":57,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":14,"outof":57}}}}}]
```

Rank-linked source occurrence fractions (not independently established P(hit)): 243602: 17/57; 243603: 3/57; 243605: 22/57; 243606: 14/57. Positive-stack endpoints are one unit per listed positive stack; no histogram or independently established operation-level Q/H.

## 251202

Original: https://www.wowhead.com/item=251202/reflux-reflector

Returned preview URL: https://www.wowhead.com/item=251202/reflux-reflector?bonus=13440:12806

Source denominator 49; reproduced data fragment SHA-256 `c29e47fe08a340b3b615d01ec6eaf4d23f117f6253807182552085df7d821486`.

```json
[{"classs":7,"displayName":"Radiant Shard","flags2":-2147459072,"id":243602,"level":80,"name":"Radiant Shard","quality":3,"slot":0,"source":[2,15],"subclass":12,"count":11,"stack":[1,1],"outof":49,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":11,"outof":49}}}}},{"classs":7,"displayName":"Radiant Shard","flags2":-2147459072,"id":243603,"level":80,"name":"Radiant Shard","quality":3,"slot":0,"source":[15],"subclass":12,"count":2,"stack":[1,1],"outof":49,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":2,"outof":49}}}}},{"classs":7,"displayName":"Dawn Crystal","flags2":-2147459072,"id":243605,"level":80,"name":"Dawn Crystal","quality":4,"slot":0,"source":[15],"subclass":12,"count":21,"stack":[1,1],"outof":49,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":21,"outof":49}}}}},{"classs":7,"displayName":"Dawn Crystal","flags2":-2147459072,"id":243606,"level":80,"name":"Dawn Crystal","quality":4,"slot":0,"source":[15],"subclass":12,"count":13,"stack":[1,1],"outof":49,"itemSeasonPhaseData":{"0":{"0":{"0":{"count":13,"outof":49}}}}}]
```

Rank-linked source occurrence fractions (not independently established P(hit)): 243602: 11/49; 243603: 2/49; 243605: 21/49; 243606: 13/49. Positive-stack endpoints are one unit per listed positive stack; no histogram or independently established operation-level Q/H.

## Exact cutoff decision reconciliation

- 250019: cutoff source wowhead:item=250019, 2026-11-06T1718-three-dawn-crystal-looter-cohorts.jsonl lines 5–6 (blob 3d380bf9e4586741f546d0036eb6b30f3a2dc200), REJECTED_CURRENT_NUMERICAL because anonymous output identities and missing positive quantities. November 20 rows 0517-005/006 repeat the same 19 and 12/7. New source rows resolve two output IDs and positive-stack endpoints; not proof of the same historical rank assignment or an additional cohort.
- 251204: cutoff LIVE 2026-11-01T0907-disenchant-12-looter-cohorts.jsonl lines 34–37 (blob ab92238c4a16b5bfb0838250f6ef76dceadd895b), exact existing rank/count vector 243602=17, 243603=3, 243605=22, 243606=14, N=57. All four already MODEL_AND_SOURCE_FACT as zero-confidence historical dropChance priors in model evidence:reviewed-backlog:deb:994b521d5b0636a63f69. They are not new rank IDs or occurrence fractions. Only the [1,1] endpoints are newly verified compared with those rows' null min/max. PTR N=46 remains a separate historical source-fact vector, not an additional cohort.
- 251202: cutoff PTR 2026-11-01T1110-eight-disenchant-looter-cohorts.jsonl lines 1–4 (blob af836e639c37ad19578c95b856d9b0b5a4f370fe) and 2026-11-02T0312-de-gear-and-march-hotfixes.jsonl lines 5–8 (blob 7eaf163f4411a5a9fe301fd5b1c0bf48d60bedb9) supply named sourceOccurrenceFraction facts (N=34) but no priced model. The new LIVE N=49 rows resolve four linked IDs and stack endpoints, not the anonymous historical PTR row identity. Never subtract PTR from LIVE, assume independent cohorts, or infer missing 2 rows as no-output operations.

Catalogue decisions blob b820d68e9447acd484e78831dd534b8d30c7f79f; admitted models blob 3f0fd30d8f548059cc7e59094775106effbee70e. November 20 repeated source hold file blob 9dce9bbb3c4e782303e663d6701d90b05e2c25f4.

## Build-review handoff

Ten observed *website positive-stack endpoints*, six new rank-linked rows relative to the identified cutoff scope, four existing live identity/count matches. All are source-table context; none are independently counted completed casts, actual at-cast ilvl/bonus, skill, specialization, build, date, stack distribution or zero outcomes. Source sum 19, 56, 47 versus denominators 19, 57, 49 does not establish exhaustive outcome coverage or exclusivity. The preview bonus is a page selection, not an observation attribute. No empirical P(hit), measured Q, histogram or new confidence. Conditional one unit per listed positive stack is supported as a literal source field, but not necessarily total material units in a complete processing event.

A defensible *candidate* historical reference model is source fraction times one unit, with no empirical sample weight, explicit unknown profile and denominator semantics, and no override of better evidence. For 251204, the existing prior must be amended field-wise rather than added. For 250019 and 251202 only the affected source scopes warrant reopening under the owner's current catalogue policy. Do not map these aggregate source counts to a specific current gear band or live eligibility without reviewed normalization; retain named/linked facts even if the economic prior cannot be safely admitted. Main build review preserves uncounted reference rows as metadata and relies on reviewed catalogue/compiled consumer gates; simply adding another reference JSONL does not prove these fields enter valuation. No automatic catalogue edits, source-history replacement or runtime snapshots here. Scope-specific reviewer/adapter admission and actual offline valuation/rendering remain outstanding. No runtime tests executed; Python checked row identity uniqueness, positive endpoints and count bounds and reproduced fragment hashes. New independent cohorts=0; new numerical baseline admissions=0.
