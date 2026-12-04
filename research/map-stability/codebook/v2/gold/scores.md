# Scores (computed by score.py; n = 300 works)

## Reader against reader

- Same best region: 94.0% (90.7 to 96.2); Cohen's kappa on the best region 0.936
- Sets overlap (share a region): 100.0% (98.7 to 100.0); mean Jaccard 0.919
- Reader A's best in B's set: 99.0% (97.1 to 99.7); B's best in A's set: 98.3% (96.2 to 99.3)
- Reader against reader, scored like Jev (mean of both directions): 98.7% (97.7 to 99.5)
- Second regions given: A 102, B 105; 'None' as best: A 5, B 5

## Jev's top region against the readers

- Against reader A: 92.3% (88.8 to 94.8)
- Against reader B: 94.3% (91.1 to 96.4)
- **Mean of the two (headline): 93.3% (90.7 to 95.8)**
- Strict, right for both readers: 91.0% (87.2 to 93.7)
- Lenient, right for at least one: 95.7% (92.7 to 97.5)
- On the 300 works where the readers' sets overlap, Jev's top in the overlap: 91.0% (87.2 to 93.7)
- Exact match with a reader's best only: A 83.0% (78.3 to 86.8), B 85.0% (80.5 to 88.6); mean 84.0% (80.0 to 87.8)
- On the 282 works where both readers gave the same best region, Jev's top equals it: 86.5% (82.0 to 90.0)

## By Jev's confidence (top probability)

| Band | Works | Mean top p | Right (mean of readers) | Strict | Lenient | Exact best |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| top >= 0.7 | 211 | 0.90 | 97.6% (95.7 to 99.3) | 96.7% | 98.6% | 94.1% |
| 0.5 to 0.7 | 63 | 0.60 | 89.7% (83.3 to 95.2) | 84.1% | 95.2% | 64.3% |
| under 0.5 | 26 | 0.41 | 67.3% (50.0 to 82.7) | 61.5% | 73.1% | 50.0% |

By the map's bands: clear 209 works, 98.1% right; split 57 works, 93.0% right; lean 8 works, 68.8% right; nohome 22 works, 65.9% right; none 4 works, 50.0% right
Split works: Jev's top or second region in the reader's set, mean of readers: 99.1%

## Calibration

| Top p bin | Works | Mean top p | Right (mean) | Strict | Lenient | Exact best |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.2-0.3 | 2 | 0.26 | 100.0% | 100.0% | 100.0% | 100.0% |
| 0.3-0.4 | 8 | 0.36 | 81.2% | 75.0% | 87.5% | 62.5% |
| 0.4-0.5 | 16 | 0.46 | 56.2% | 50.0% | 62.5% | 37.5% |
| 0.5-0.6 | 30 | 0.54 | 85.0% | 80.0% | 90.0% | 43.3% |
| 0.6-0.7 | 33 | 0.65 | 93.9% | 87.9% | 100.0% | 83.3% |
| 0.7-0.8 | 41 | 0.75 | 92.7% | 90.2% | 95.1% | 79.3% |
| 0.8-0.9 | 49 | 0.85 | 95.9% | 93.9% | 98.0% | 91.8% |
| 0.9-1.0 | 121 | 0.97 | 100.0% | 100.0% | 100.0% | 100.0% |

ECE (10 bins): against the mean of readers 0.142; strict 0.118; lenient 0.165; exact best 0.079. Mean top p 0.792.

## By stream

talks 29 works, 94.8% right; venue 53 works, 96.2% right; arxiv 102 works, 95.1% right; news 88 works, 89.2% right; yc 25 works, 94.0% right; podcasts 3 works, 83.3% right

## Per region

| Region | Jev puts here | Precision | Readers' best here (A+B) | Recall | Enough to tell | Recall misses go to |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| AI business and jobs | 29 | 86% | 48 (23+25) | 94% | yes | design 2, agents 1 |
| AI models and compute | 27 | 100% | 55 (27+28) | 87% | yes | agents 3, business 2, chatbots 2 |
| Building AI agents | 25 | 92% | 55 (29+26) | 78% | yes | security 3, models 2, behaviour 2 |
| Health and accessibility | 22 | 95% | 48 (24+24) | 85% | yes | coding 2, design 2, business 2 |
| AI coding | 21 | 100% | 45 (23+22) | 84% | yes | business 3, design 2, security 2 |
| Society and policy | 20 | 88% | 32 (16+16) | 91% | yes | none 2, business 1 |
| Trust and reliance | 20 | 90% | 35 (17+18) | 94% | yes | society 2 |
| UI and product design | 20 | 82% | 28 (14+14) | 96% | yes | chatbots 1 |
| VR, wearables and sensing | 19 | 100% | 46 (25+21) | 76% | yes | health 2, agents 2, learning 2 |
| AI in education | 18 | 100% | 34 (17+17) | 100% | yes |  |
| Creative AI and games | 13 | 92% | 28 (14+14) | 82% | yes | models 2, chatbots 2, business 1 |
| Security and privacy | 12 | 96% | 25 (11+14) | 76% | yes | society 2, xr 2, agents 1 |
| Model behaviour and evals | 12 | 100% | 24 (12+12) | 83% | yes | trust 4 |
| Research and writing tools | 10 | 85% | 23 (12+11) | 65% | yes | design 4, society 4 |
| Chatbots and companions | 9 | 100% | 18 (8+10) | 72% | too few | design 2, models 2, business 1 |
| Robots and self-driving | 9 | 100% | 19 (9+10) | 89% | too few | health 1, society 1 |
| Data visualization | 6 | 100% | 15 (7+8) | 80% | too few | behaviour 2, research 1 |
| Voice and speech | 4 | 100% | 12 (7+5) | 67% | too few | business 2, trust 1, design 1 |
| None of these | 4 | 50% | 10 (5+5) | 40% | too few | creative 2, research 2, society 2 |

## Most common confusions (Jev's top, reader's best, count of reader-work pairs)

- UI and product design -> Research and writing tools: 3
- AI business and jobs -> AI coding: 3
- Health and accessibility -> VR, wearables and sensing: 2
- None of these -> Society and policy: 2
- Creative AI and games -> None of these: 2
- UI and product design -> AI coding: 2
- Research and writing tools -> None of these: 2
- Society and policy -> None of these: 2
- Trust and reliance -> Model behaviour and evals: 2
- None of these -> Building AI agents: 2
- Building AI agents -> VR, wearables and sensing: 2
- Society and policy -> Research and writing tools: 2

## Clearest disagreements (Jev wrong for both readers: 13 works; readers agreeing first, then by Jev's top p)

- S219 (talks) "A Practitioner's Guide to Graphs": Jev none 0.77 (then agents 0.18); A agents; B agents. Notes: A None; B None
- S137 (news) "AV1@Scale: Film Grain Synthesis, The Awakening": Jev creative 0.75 (then models 0.22); A none; B none. Notes: A video codec, not really AI; B video codec feature, not AI
- S034 (arxiv) "HARP: The Human--AI Research Platform": Jev design 0.56 (then research 0.29); A research; B research. Notes: A None; B None
- S223 (venue) "Scaling Context-Aware Task Assistants that Learn from Demonstration and Adapt through Mixed-Initiative Dialogue": Jev agents 0.53 (then design 0.14); A xr; B design/xr. Notes: A sensor-based task assistant; B sensing-based task assistant, mixed-initiative dialogue
- S300 (yc) "Artificial Societies": Jev society 0.51 (then research 0.26); A business/research; B business/research. Notes: A simulated populations for decisions; B simulated populations sold to enterprises
- S061 (arxiv) ""Low Frequency Tweeters Have More to Say!" A New Approach to Identify Importance of Tweets": Jev none 0.49 (then society 0.25); A society; B society. Notes: A social feed ranking, little AI; B social media feed ranking
- S188 (news) "LLMs corrupt your documents when you delegate": Jev trust 0.47 (then research 0.24); A behaviour; B behaviour. Notes: A None; B None
- S045 (arxiv) "Foundation Models for Cross-Domain EEG Analysis Application: A Survey": Jev health 0.42 (then xr 0.31); A xr; B xr. Notes: A None; B None
- S185 (news) "The Third Hard Problem": Jev society 0.41 (then none 0.27); A none; B none. Notes: A title only, subject unclear; B title only, subject unknowable
- S121 (news) "The Mythical Man-Month in the Age of AI": Jev business 0.40 (then coding 0.29); A coding; B coding. Notes: A None; B None
