# brag plan: dash2pipe launch video

Built with the /brag-slim workflow (Sonnet 5.5 path of latent-spaces/brag). Music and effects are synthesised for this video (no bundled tracks, so no attribution needed).

**What it is:** dash2pipe turns a dashboard screenshot into a guessed data model, SQL per metric and a runnable DuckDB pipeline, then checks the SQL against the numbers on screen.
**For:** data engineers and analysts who look at a dashboard and wonder how it is built.
**Different because:** it checks itself and says when a query is wrong. It also says plainly that the output is an inference.
**Tone:** polished with punch (default tone, tightened): hard cuts on the beat, a color wipe at each cut, one idea per scene.
**Format:** landscape 1920x1080, 30 fps, 22 s, 120 bpm (1 beat = 0.5 s, every cut on a beat).
**Look:** the site's own identity: Bricolage Grotesque, JetBrains Mono for data, ink #0f1320, paper #eceff5, ultramarine #2733ff, marker #ffe14d.
**Real thing shown:** the bundled (invented) Skyline Cloud dashboard, the real round-trip numbers from `checks.json`, the real CLI output.
**Honesty rules:** the dashboard is an invented sample and the video says so; the wrong query is labelled as planted; nothing claims a real company's schema.

| # | Time | Beats | Scene | On screen |
|---|---|---|---|---|
| 1 | 0.0 - 3.0 | 6 | Hook (ink) | "Every dashboard hides a database." words land one by one; the sample dashboard pops up under it |
| 2 | 3.0 - 7.0 | 8 | Reveal (paper) | wordmark **dash2pipe**, "Screenshot in. Data blueprint out.", three output chips land on beats |
| 3 | 7.0 - 13.0 | 12 | Highlight: it checks itself (ink) | the receipt: MRR match, ARPA match, Active Customers 320 vs 20 mismatch (shake, red), churn unchecked. Caption: the planted-wrong query is caught |
| 4 | 13.0 - 18.0 | 10 | Highlight: runs anywhere (paper) | terminal types `dash2pipe demo --sample saas --out out`, real output prints. Caption: your machine, your key, the demo needs none |
| 5 | 18.0 - 22.0 | 8 | Punchline + outro (ultramarine) | "It tells you when it's wrong." then the marker tag "Inference, not the real schema." then name, open source, MIT |

**Readability check (0.3 s per word, counted from fully on screen):** S1 headline 5 words fully in at 1.0 s, held to 3.0 s. S2 subline 5 words in at 0.9 s, held 3.1 s. S3 caption 7 words in at 4.2 s, held 1.8 s. S4 caption 8 words in at 2.7 s, held 2.3 s. S5 line 1 in at 1.0 s, tag in at 1.7 s, outro in at 2.7 s, held 1.3 s.

**Sound:** A minor, 120 bpm. Kick on every beat, clap on 2 and 4 from scene 2, hats from scene 2, bass follows Am F C G, one bar each, soft pad, pluck arpeggio from scene 3. Effects share the key: UI ticks on chips, an A5+E6 chime on each match, a low minor-second buzz on the mismatch, a rising whoosh into every cut, a ringing A minor chord at the end. Everything is on one grid counted from frame 0.

**Share caption:** see `share-copy.txt`.
