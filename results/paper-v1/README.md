# GI-Bench paper results · paper-v1

This snapshot contains Tables 2–4 and the aggregate results behind Supplementary Tables A5–A8.
Use the files in this directory to check the paper independently of later leaderboard updates.
The files contain no images, individual answers, case identifiers or per-image ratings.
You can check reported cells and comparison families. Even with images and reference
annotations, you cannot replay the original pairings, ratings or resampling without
the private individual responses and scores.

| Table | Data file | Rows | Unit of analysis |
|---|---|---:|---|
| 2 | [Full dataset](table2_full_dataset.csv) | 12 | Study model |
| 3 | [Reader study scores](table3_reader_study.csv) | 20 | Study model, anonymous reader or group mean |
| 4 | [Dimensions](table4_dimensions.csv) | 40 | Each Table 3 entry by Q4 or Q5 |
| A5 | [Image selection and scoring](image_selection_sensitivity.csv) | 192 | Model, question, image set and scoring method |
| A6 | [Localization sensitivity](coordinate_sensitivity.csv) | 180 | Model, image set and scenario |
| A7 | [Reader study](reader_study_comparisons.csv) | 264 | Model, reader group, question, analysis and rater |
| A8 | [Scoring bias](judge_bias.csv) | 216 | Respondent, question, score and pair of raters |
| A8 | [Ranking stability](ranking_stability.csv) | 1,154 | Rank, rank correlation or adjacent pair |

## Reading the files

The CSV files use UTF-8, commas and a header row. `NA` denotes an inapplicable field and
`NE` an estimate that could not be calculated. Intervals use `[lower, upper]`.
A6 retains the unrounded aggregate values. A5, A7 and A8 use the displayed precision.
A P value of `<0.001` is an upper bound. Tests and ranks use unrounded values.

Each `Model` is one of the 12 study models. `Question` or `Q` identifies anatomical localization
(Q1), lesion localization (Q2), diagnosis (Q3), findings (Q4) or recommendations (Q5).
The Q4 and Q5 composite is the arithmetic mean of five ratings on a 1–5 scale.
The primary rater is gpt-5 (J), the second rater is deepseek-v4-pro (K) and
`expert_mean` (E) is the mean of three independent expert ratings.

The `Full` image set has 1,000 images from 1,000 patients across 20 lesion categories.
The `Intersection` set (947) excludes the 53 images with at least one explicit API error
across the 12 models and five tasks. Other types of invalid answers may remain.
The `Reader study` set contains the first three images per category in filename order
from the intersection set (60 images).

## Tables 2–4 · Primary results

Table 2 uses Full. Tables 3 and 4 use Reader study. Accuracy and Q2 overall
mIoU and recalls divide by all images, including failures. Macro-F1 averages
class F1 equally. See A5 and A6 for task rules. Scores use paper display
precision (three decimals). In Table 3, * marks a difference versus Trainee
and † versus Junior at unrounded Holm P < 0.05 across all 120 primary tests.

Valid gives each question's valid count (models show count/total). For Q4
and Q5, J's mean ± sample SD uses valid images for that question, including
each of the five dimensions and the per-answer composite. Original J ratings
were unblinded. Supplementary J ratings for the 53 excluded images and K
ratings used blinded text only. Each group averages three readers' metrics
equally. Its SD measures variation between their means. Group counts are
inapplicable (NA or —). Paired inference uses the separate A7 denominators.

## A5 · Image selection and scoring

`Images` counts images in the specified `Image set` after any common-valid restriction.
For Q1–Q3 the `Analysis` is `All`. The `Primary metric` is accuracy for Q1 and Q3,
overall mean intersection over union (mIoU) for Q2 and mean composite score for Q4 and Q5.
`Macro-F1 or Recall@0.5` gives macro-F1 for Q1 and Q3 and recall at IoU ≥ 0.5 for Q2.
`Recall@0.75` uses IoU ≥ 0.75.

For Q4 and Q5, `Valid only` averages each model's valid answers. `Zero imputed` assigns zero
to missing or invalid answers. `Common valid` includes only cases with valid answers from all
12 models to that question (933 for Q4 and 903 for Q5). `Valid ratings` counts valid answers
before imputation. `SD` is the sample standard deviation of the scores included in the analysis.
`Rank` orders models by descending mean score within each question, image set and analysis,
with tied models sharing the average rank.

## A6 · Localization sensitivity

Each of the 12 models has five rows per image set. The prompt did not specify units.
We used the first parsable box in text order. We converted x then y to original image
pixels before scoring against the smallest rectangle enclosing all expert boxes.
If either axis reversed, we added the last two converted values to the start as width
and height. We retained fractional coordinates and did not clip boxes to image bounds.

| `Scenario` | Scoring rule |
|---|---|
| `first_box_v1` | Primary analysis. If all four values lie in [0, 1], multiply x by image width and y by height. Otherwise treat the values as pixel coordinates in the original image. |
| `uniform_norm_1000` | Keep unit fractions. If any value exceeds 1,000, read the whole box as pixels. Otherwise multiply x by width/1,000 and y by height/1,000. |
| `short_side_768` | For gpt-4o, assume proportional downscaling without enlargement. Cap the long side at 2,048 pixels then the short side at 768 and invert that scaling. |
| `fixed_frame_896` | For medgemma-27b-it, assume a fixed 896 × 896 frame. Multiply x by width/896 and y by height/896. |
| `multibox_zero` | Assign zero IoU to the entire response if it contains two or more parsable boxes. Keep the primary conversion and both denominators. |

`Applied rule` identifies the rule used for the model. In each resizing scenario all
other models retain their primary scores for ranking. Actual internal sizes are unknown.
`Images` is the denominator of `Overall mIoU`, `Recall@0.5` and `Recall@0.75`. Unparsable
responses and explicit reports of no lesion score zero. `Parsable boxes` counts responses
with at least one parsable box and is the denominator of `Conditional mIoU`, including misses.
`Parsable-box rate` divides that count by `Images`. Readers had to draw a box. Models could
report no lesion, so the conditional means may describe different images.

`Unit`, `Thousandths` and `Pixels` count first boxes under the three mutually exclusive
branches of `uniform_norm_1000`. `Multi-box responses` counts responses with at least two
parsable boxes. `Multi-box rate` divides this count by `Images`. `Extra boxes` counts
all parsable boxes after the first. These counts repeat across scenarios. Sum them once
per model and set. The full set has 10 multi-box responses in 12,000 and 15 extra boxes.
Primary scoring imposed no separate penalty per extra box. The study cannot estimate
false-positive rates on normal images.

`Rank` orders models by descending overall mIoU within a set and scenario, averaging
ties. `mIoU change` and `Rank change` subtract the corresponding primary values.
Negative rank changes indicate improvement. On the 60 reader-study images, `Junior mean`
and `Trainee mean` average three readers' overall mIoU each. `Junior gap` and `Trainee gap`
subtract those means from the model's overall mIoU. Each direction is `above`, `equal`
or `below`. `Junior gap change` and `Trainee gap change` subtract the primary gap for the
same model and group. These eight reader fields are `NA` outside the reader study.
Sensitivity comparisons are descriptive.

## A7 · Reader study

`Group` identifies one of two groups of three readers. `Paired n` counts images scored for
the model and all three readers. `Difference` is the model score minus the matched group mean,
averaged within each lesion category and then equally across the 20 categories.
`Fixed 95% CI` and `Raw p` come from paired, two-sided t inference with 19 degrees of freedom,
conditional on the participating readers.

The `Primary` analysis uses the A5 primary metrics and J for Q4 and Q5. `Holm p` adjusts for
all 120 primary comparisons. Q2 tests use only overall mIoU under `first_box_v1`.
Significance requires unrounded Holm P < 0.05.
`ORH 95% CI` and `ORH df` give the random-reader
Obuchowski–Rockette–Hillis interval and degrees of freedom. `LORO range` gives the minimum
and maximum differences after leaving out each reader in turn on the same paired images.
The 144 `Sensitivity` comparisons repeat Q4 and Q5 for each `Rater` (J, K or E), including
the primary rater to permit comparisons on the same cases. These P values are unadjusted.

## A8 · Scoring bias and ranking stability

Both files share a schema. `Respondent` names a model or a reader identified only by group
and number. `Board` includes the 12 study models, all 18 respondents or the 10 models remaining
after excluding gpt-5 and gpt-4o. For the study models, `Common valid` uses 57 images for Q4
and 58 for Q5. `Unfiltered` includes ratings for all answers regardless of validity.

- **Bias**. For each `Source` contrast, `Estimate` is the first rating minus the second,
  averaged over `n` paired valid answers. `Metric or scope` identifies the composite score
  or the image evidence dimension. The descriptive `95% CI` uses a leave-one-category-out
  jackknife standard error and a t critical value without adjustment for multiple comparisons.
- **Rank**. `Estimate` is the mean composite score from the indicated source across `n` included
  answers. `Rank or bootstrap median` gives the observed average rank.
- **Rank correlation**. `Estimate` gives Spearman ρ or Kendall τ-b for the two sources.
  `Rank or bootstrap median` and `95% CI` give the median and 2.5th–97.5th percentiles of
  the valid bootstrap estimates.
- **Adjacent pair**. `Estimate` is the observed score gap between `Respondent` and `Other` in
  adjacent rank levels under the first source. `Reversal rate` is the proportion of valid
  draws with opposite orders. A within-source comparison uses the observed order as reference.
  A cross-source comparison compares both sources in the same draw. `Ties` counts draws
  with a tie in either order. Ties remain in the denominator.

For correlations and adjacent pairs, `n` counts valid draws from 20,000 bootstrap samples
of 20 lesion categories drawn with replacement (NumPy `default_rng`, seed 20261209).
Each draw retains all included images from each sampled category. Draws must include data for
every respondent on the board and correlations must be finite.
