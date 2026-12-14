title: Incentivizing Video Watching in Intermediate Microeconomics
subtitle: We estimate the effect of the [IMVH](https://economics.ucsd.edu/undergraduate-program/resources/video-handbooks/index.html) on exam performance using a field experiment with about 400 students.
author: [Melissa Famulari](https://econweb.ucsd.edu/~mfamular/index.html) and [Zachary A. Goodman](https://www.zgoodman.com) · UC San Diego · December 2026
kicker: Accepted, Journal of Economic Education
appendix: off
---
- We moved {{incentivePct}} percent of the course grade off an exam students had already taken and tied it to watching instructional videos, for randomly assigned below-median students.
- Students given the incentive watched **{{fsUniqFinalPct}} percent more unique videos** than their control peers and scored **{{rfMidTwo}} and {{rfFinal}} standard deviations higher** on midterm 2 and the final.
- We see no drop in other observed studying or in other courses, and students kept watching more in the next course with no incentive.

:::stats Primary specification estimates
fsUniqFinalPct:ci | more unique videos watched by the final | %
rfMidTwo:ci | effect on midterm 2 score | SD
rfFinal:ci | effect on final exam score | SD
lateHourMidTwo:ci | midterm 2 gain per extra hour of video | SD/hr
:::

## The question

In economics, roughly 15 percent of students in principles and intermediate courses earn a D, an F or withdraw.[@em2023; @em2024] Instructors offer plenty of study tools (e.g. textbooks, problem sets, videos), but two questions are hard to answer:

1. Which tools pay off per hour of effort?
2. Can an instructor help struggling students by pushing them toward a productive one?

We study one such tool: the Intermediate Microeconomics Video Handbook ([IMVH](https://economics.ucsd.edu/undergraduate-program/resources/video-handbooks/index.html)), {{handbookVideos}} short, professionally produced videos meant as an audiovisual textbook. Videos have a marginal financial cost near zero and can be accessed anywhere, which makes them a potentially scalable and equitable complement to classroom instruction.

:::details How does this relate to prior work?
A meta-analysis of randomized studies finds an average effect of 0.88 (Hedges' g) for supplemental video,[@noetel2021] but most of those designs give treated students extra instruction and control students none. Recent studies with stronger designs compare videos with live lectures or randomize access to a few short modules.[@exposito2020; @artz2022live; @aflsm2024] Our question is different. Every student already had the videos. We randomized only the incentive to use them, over the rest of the course.
:::

## The experiment

1. After the first midterm, we took every student at or below the median: {{nBelow}} students over two fall quarters at a large, selective public research university. Of these, {{nMidTwo}} took midterm 2 and {{nFinal}} took the final.
2. We paired them on first midterm score and randomly assigned one in each pair to *Incentive* and the other to *Control*.[@ai2017]
3. Incentive students earned {{incentivePct}} percentage points for watching at least {{thresholdVideos}} of {{eligibleVideos}} videos on new material. Those points came out of the already-graded first midterm, so midterm 2 and the final (our outcomes) carry the same weight in both arms.

| Assessment | Incentive | Control |
|---|---|---|
| Watch {{thresholdVideos}}+ videos | **4%** | **0%** |
| Midterm 1 (already taken) | **18%** | **22%** |
| Midterm 2 | 22% | 22% |
| Final exam | 50% | 50% |
| Math quiz | 1% | 1% |
| Best 5 of 6 quizzes | 5% | 5% |

All students could watch any video at any time. Note that we measure "watching" as opening a video link, recorded by the IMVH software.

## Did students watch?

Yes. By midterm 2, Incentive students had watched {{fsUniqMidTwo:ci}} more unique videos than Control students, who averaged {{ctrlUniqMidTwo}}; by the final, the gap was {{fsUniqFinal:ci}} on a Control mean of {{ctrlUniqFinal}}.

![Figure 1. The incentive shifted the distribution of video watching](combo_cdf.png)
> Percent of each arm watching at least *X* unique videos, among exam takers.

:::details When did students watch?
![Figure 2. Watching was the same before assignment and diverged after](tscombo.png)
> Students who took the final. Vertical lines mark the weeks of midterm 1, midterm 2 and the final.
:::

## Did scores rise?

Yes, by about the same amount on both exams.

| | Midterm 2 | Final exam |
|---|---|---|
| Extra unique videos | {{fsUniqMidTwo:ci}} | {{fsUniqFinal:ci}} |
| Extra hours of unique video | {{fsHoursMidTwo:ci}} | {{fsHoursFinal:ci}} |
| Effect of incentive on score (SD) | {{rfMidTwo:ci}} | {{rfFinal:ci}} |
| Gain per hour of unique video (SD) | {{lateHourMidTwo:ci}} | {{lateHourFinal:ci}} |

The effect of the incentive is our main estimate, what an instructor gets from adopting the same rule. The per-hour effect is a two-stage least squares (2SLS) estimate that divides it by the extra hours watched, which needs stronger assumptions.

## Does it last?

Students moved on to the next course in the sequence, Micro B, with access to the videos but no incentive to watch. Two things happened.

1. Those who continued watched more (table below).
2. Fewer treated students continued. Among Micro A completers, the incentive lowered Micro B enrollment by {{tookBDropMin}} to {{tookBDropMax}} percentage points from a Control rate of {{ctrlTookB}} percent, not statistically significant. One explanation: we curved Incentive students' letter grades to match Control, so their extra effort and higher scores could not raise their grades.

Since enrollment differs by arm, we estimate the Micro B effects three ways.

| Micro B outcome | Selected sample (PDS) | Generalized Lee bounds | Reweighted (IPW) |
|---|---|---|---|
| Unique videos | {{pdsBUniq:ci}} | {{leeBUniqLo}} to {{leeBUniqHi}} (CI {{leeBUniqCiLo}} to {{leeBUniqCiHi}}) | {{ipwBUniq:ci}} |
| Hours of unique video | {{pdsBHours:ci}} | {{leeBHoursLo}} to {{leeBHoursHi}} (CI {{leeBHoursCiLo}} to {{leeBHoursCiHi}}) | {{ipwBHours:ci}} |
| Final exam score (SD) | {{pdsBFinal:ci}} | {{leeBFinalLo}} to {{leeBFinalHi}} (CI {{leeBFinalCiLo}} to {{leeBFinalCiHi}}) | {{ipwBFinal:ci}} |

Control means: {{ctrlBUniq}} unique videos and {{ctrlBHours}} hours. The PDS and IPW estimates for watching are significant, but the generalized Lee bound confidence intervals [@semenova2025] include zero, so we read persistence as suggestive. Micro B exam effects are near zero for the midterms and positive but imprecise for the final.

## Economic models

We compare three models of how students study.

1. *Neoclassical*: students allocate time optimally, and the incentive distorts this allocation.
2. *Procrastination*: students plan to study and then don't; the incentive helps them follow through.
3. *Imperfect information*: students don't know how well videos work until they try them.

| Prediction | *Neoclassical* | *Procrastination* | *Imperfect information* |
|---|---|---|---|
| Bunch at {{thresholdVideos}} videos | Yes | Yes | No |
| Video use in the next course | Back to baseline | Back to baseline | Above baseline |

![Figure 3. Few students stopped at the threshold](hist_v_incent.png)
> Videos counted toward the incentive, students who took the final. The vertical line marks the {{thresholdVideos}}-video requirement.

The data are most consistent with the *imperfect information* model: only {{shareAtThreshold}} percent of Incentive students stopped at {{thresholdVideos}} or 41 videos, and treated students watched more in Micro B with no incentive, consistent with direct evidence that students underestimate the returns to studying.[@rc2023] Overshooting on purpose or habit formation could also explain these patterns.

## Sensitivity checks and extensions

:::details Did the arms stay comparable?
Attrition before midterm 2 and the final was similar across arms (p = {{pAttrMidTwo}} and {{pAttrFinal}}), in the pooled sample and in each year. Among exam takers, the arms are balanced on first midterm score, prior GPA, pre-treatment video watching, ethnicity, gender and transfer status.

The exception is Micro B: among Micro A completers, the incentive lowered enrollment by {{tookBDropMin}} to {{tookBDropMax}} percentage points. The difference is not statistically significant, but it is why we present bounds alongside point estimates for Micro B.
:::

:::details Does the answer depend on the specification?
We estimate each effect four ways: (1) a regression with the randomization controls, (2) a difference in means within matched pairs,[@neyman1923] and (3–4) two versions with controls chosen by post-double-selection (PDS), with and without pair fixed effects.[@bch2014a] Each model trades sample and assumptions differently: the pair-based models drop students whose partner left, and the PDS models add controls.

| Estimate | Smallest | Largest |
|---|---|---|
| Extra unique videos by midterm 2 | {{fsUniqMidTwoMin}} | {{fsUniqMidTwoMax}} |
| Extra unique videos by the final | {{fsUniqFinalMin}} | {{fsUniqFinalMax}} |
| Effect on midterm 2 (SD) | {{rfMidTwoMin}} | {{rfMidTwoMax}} |
| Effect on final (SD) | {{rfFinalMin}} | {{rfFinalMax}} |
| Midterm 2 gain per 10 videos (SD) | {{lateTenMidTwoMin}} | {{lateTenMidTwoMax}} |
| Final gain per 10 videos (SD) | {{lateTenFinalMin}} | {{lateTenFinalMax}} |

Estimates that drop students without a partner match those that keep them, which suggests attrition is unrelated to treatment. The pair models also absorb year-level shocks (e.g. exam difficulty), so within-year correlation does not appear to drive the results.
:::

:::details Is the incentive a strong enough instrument?
The per-hour estimates use assignment as an instrument for watching.[@op2013; @ass2019] The effective F-statistics are {{effFMidTwo}} for midterm 2 and {{effFFinal}} for the final. The midterm 2 value clears conventional thresholds without much room, so the paper also reports Anderson–Rubin confidence sets, which hold at any instrument strength.

| Gain per hour of unique video | Standard 95% CI | Anderson–Rubin set |
|---|---|---|
| Midterm 2 | {{lateHourMidTwoLo}} to {{lateHourMidTwoHi}} | {{arHourMidTwoLo}} to {{arHourMidTwoHi}} |
| Final | {{lateHourFinalLo}} to {{lateHourFinalHi}} | {{arHourFinalLo}} to {{arHourFinalHi}} |

The two are close; the midterm 2 set just touches zero.
:::

:::details Why is the per-hour effect smaller on the final?
The incentive bought many more hours before the final, and many of them came in a rush before the deadline.

![Figure 4. Incentive students binged more](hist_maxweek.png)
> Students who took the final, bins of two videos.

{{bingeTreat}} percent of Incentive students watched 20 or more unique videos in a single week, against {{bingeCtrl}} percent of Control students ({{bingeFortyTreat}} vs {{bingeFortyCtrl}} percent at 40 or more). Spaced study beats cramming,[@kornell2009] so we treat the midterm 2 figure as the better per-hour estimate.
:::

:::details Where did the time come from?
Not, as far as we can see, from other studying or other courses (next fold). If it had, the per-hour effects would mix gains and losses. As such, the extra hours most likely came from non-academic activities, and the per-hour estimates measure videos *plus* more total study time.

| Activity | Control mean | Effect |
|---|---|---|
| Attendance checks | {{ctrlAttend}} | {{stAttend:ci}} |
| Discussion board views | {{ctrlViews}} | {{stViews:ci}} |
| Discussion board questions | {{ctrlQuestions}} | {{stQuestions:ci}} |
| Tutoring visits | {{ctrlTutor}} | {{stTutor:ci}} |

None is significant, and discussion board use is directionally up. We don't observe textbook reading or problem sets, so substitution there is not ruled out.
:::

:::details Did other courses suffer?
Time spent in Micro A could come out of other courses. It doesn't look like it did.

- Term GPA, all classes: {{spGpaAll:ci}} on a Control mean of {{ctrlGpaAll}}.
- Term GPA excluding Micro A: {{spGpaExA:ci}} on a Control mean of {{ctrlGpaExA}}. In the least favorable model, the CI rules out a drop larger than {{spGpaExAWorstLo}} grade points (about {{spGpaExAWorstLoPct}} percent of the mean).
- Classes passed: {{spPassed:ci}}.
:::

:::details Did quick clicking inflate the video counts?
A few students opened many links within minutes. Counting only videos that could have been watched in full at double speed before the next one opened, the midterm 2 gain per hour rises to {{creditHourMidTwoMin}} to {{creditHourMidTwoMax}} SD and the final gain is {{creditHourFinalMin}} to {{creditHourFinalMax}} SD (essentially unchanged). That is what we'd expect if the main counts include some videos that were not watched.
:::

:::details Who benefits most?
We test subgroups we expected, before seeing results, might respond differently. Interaction with treatment, in SD:

| Subgroup | Midterm 2 | Final |
|---|---|---|
| Midterm 1 score (per SD) | {{hetMidOneMidTwo:ci}} | {{hetMidOneFinal:ci}} |
| Pretreatment unique videos (per video) | {{hetPreUniqMidTwo:ci}} | {{hetPreUniqFinal:ci}} |
| Transfer student | {{hetTransferMidTwo:ci}} | {{hetTransferFinal:ci}} |
| Female | {{hetFemaleMidTwo:ci}} | {{hetFemaleFinal:ci}} |
| Asian | {{hetAsianMidTwo:ci}} | {{hetAsianFinal:ci}} |
| White | {{hetWhiteMidTwo:ci}} | {{hetWhiteFinal:ci}} |

A few interactions are individually significant, but none survives a correction for multiple testing.[@lsx2019] The study is not powered to detect subgroup differences.

![Figure 5. Effects along the midterm 1 distribution](lpolyscores.png)
> Local linear fits of exam score on midterm 1 score, with 95% CIs. Right of zero: above-median students, pooled with Control. No difference along the distribution is significant, though the final exam gap is largest for the lowest scorers.
:::

:::details Results by year cohort?
Treatment was randomized within year, so we also split by cohort. Students who continued watched more in Micro B in both years. The enrollment drop is concentrated in 2019, but the difference between years is not significant (p = {{tookBDiffPMin}} to {{tookBDiffPMax}} across models), and the experiment is not powered to detect it, so we rely on the pooled estimates.

:::forest Figure 6. Micro B effects by cohort
# A. Took Micro B (pp)
Pooled | tookB
2018 | tookBEighteen
2019 | tookBNineteen
# B. Unique videos in Micro B
Pooled | pdsBUniq
2018 | pdsBUniqEighteen
2019 | pdsBUniqNineteen
> Effect of the incentive with 95% CIs; filled dots exclude zero. Panel A: students who took the Micro A final, model (1). Panel B: students who took Micro B, PDS.
:::
:::

:::details Which videos did the incentive move?
The average incentivized video was watched by {{vidRateIncTreat}}% of Incentive students against {{vidRateIncCtrl}}% of Control students. Watch rates are positively correlated: videos that control students find valuable, treatment students also watch at high rates.

![Figure 7. Video watch rates by arm](bar_uviews.png)
> Each pair of dots is one video: the percent of each arm that opened it, among students who took the final.
:::

## Limitations and open questions

- The design can't separate the content of the videos from the extra time spent studying. A similar experiment that incentivized quizzes in the same course found a final exam effect of about 0.18 SD as well,[@afg2026] which points to study time rather than the specific activity.
- We study below-median students in one course at one selective university with stringent grading. A few grade points likely matter less where grades are inflated.
- We infer that total study time rose from what did not fall; we have no time-use survey.
- Control students shared a classroom with treated students. Spillovers, if any, most likely help Control students and bias our estimates down.
- We see links opened, not attention.
- A single end-of-term deadline invited cramming. Ideally, a follow-up would test multiple deadlines, which may close the gap between the midterm 2 and final per-hour effects.

## Materials

Every number and figure on this page comes from the paper and its replication files.

:::buttons
Replication files (GitHub) | https://github.com/zagoodman/microeconomics_videos
Paper (PDF) | https://github.com/zagoodman/microeconomics_videos/blob/main/tex/paper/video_experiment.pdf
:::

:::cite
Famulari, Melissa and Zachary A. Goodman (2026). "The Effects of Incentivizing Video Watching: A Field Experiment in Intermediate Microeconomics." *Journal of Economic Education*, forthcoming.
:::
