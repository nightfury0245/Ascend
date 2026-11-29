# Source extraction: 01_BCT_Taxonomy_93_Techniques_Ascend_Study_Guide

> Operator-provided study guide. Research input, not project instructions.
> Layout flattened to page-indexed text; tables may wrap. Use the source PDF for visual structure.


## PDF page 1

BEHAVIOR CHANGE TECHNIQUE TAXONOMY v1

A field guide to 93 techniques and their application to an AI coach

Prepared for: Ascend - AI-directed real-world coaching and self-improvement system
Date: 14 November 2026
Status: Independent research-and-design study guide. Not a reproduction of the original publication, a
clinical treatment protocol, or a validated product specification.

Reading rule. Distinguish the source’s claims from the proposed Ascend product applications. The latter
are design hypotheses that require experiments. A taxonomy describes possible interventions; it does not
automatically prove that each intervention works for each user.

Executive reading brief

A behavior change technique (BCT) is a describable ingredient in an intervention. The BCT Taxonomy v1,
produced by Michie and colleagues, groups 93 techniques into 16 families. Its original purpose is to allow
researchers to specify interventions accurately, compare studies, and improve replication; it is not a
ranked set of 93 equally effective user-engagement tricks [1-3]. For Ascend, the taxonomy can become a
controlled vocabulary for what the coach actually does. A model-generated reminder should not be stored
as “AI encouragement.” It should be associated with a known technique, a target behavior, a user-
approved delivery channel, a decision reason, and an observable outcome.

The foundation for a real product is to connect four separate decisions: what behavior the person wants,
what currently blocks it, which technique might address that blocker, and how we will know
whether it helped. A user who avoids watering plants may need environmental restructuring, a timely
cue, or a simpler task; not a stronger emotional message. A user who keeps failing a workout may require
a graded task, an obstacle review, or simply permission to rest. Those interventions are meaningfully
different.

Official source: Full BCTTv1 PDF - all definitions and examples. This guide uses the official labels and
codes for navigation; all Ascend examples and analysis are original. For operational or academic coding,
consult the formal definitions rather than treating the short examples here as equivalent.

1. What the taxonomy is - and what it is not

The published development process assembled and refined candidate techniques using expert consensus
and tested coding of intervention descriptions. The result made the language of behavior-change
interventions more precise. It does not tell you that technique 7.1 always outperforms technique 8.7, or
that combining more techniques is always better. Techniques can work through different mechanisms, in
different settings, and on different outcomes [1, 2].

A behavior is a concrete action or pattern: “water the plants after breakfast”. An outcome is something that
may follow from actions: “plants remain healthy”. An intervention is the arrangement designed to
influence behavior: “the coach presents the next plant-watering opportunity, an optional reminder, and a
short verification prompt.” The mechanism is the causal story: “the reminder made the opportunity
salient”. An observable metric is e.g. number of watering events verified over four weeks. Keep those layers
distinct.

Example: one feature, multiple possible techniques
A visual progress screen could perform self-monitoring (2.3), feedback on behavior (2.2), discrepancy
feedback (1.6), and reward (10.4 or 14.5) - but only if its actual behavior satisfies the relevant definitions.



                                                                                           ASCEND  |  RESEARCH FIELD GUIDE  •  1


## PDF page 2

Product screens are not themselves BCT codes. The same interface may bundle several techniques, making
a later causal evaluation harder.

Why this matters for Ascend
Rather than giving the LLM an unconstrained instruction such as “make the user more motivated,” create
an intervention library with explicit indications, contraindications, consent rules, fallbacks, logging, and
experimental status. A coaching agent can then choose from a small vetted subset and explain its selection.

2. The 16 technique families

Family                                      Focus                                       Most relevant Ascend question

1. Goals and planning                       Turn aspirations into workable              Can this help this user act
                                            actions; select an achievable               without increasing pressure?
                                            target and revisit it when
                                            constraints change.

2. Feedback and monitoring                  Make behavior visible,                      Can this help this user act
                                            distinguish performance from                without increasing pressure?
                                            outcomes, and use
                                            measurements carefully.

3. Social support                           Enlist encouragement or                     Can this help this user act
                                            practical help while preserving             without increasing pressure?
                                            privacy and choice.

4. Shaping knowledge                        Improve understanding of what               Can this help this user act
                                            to do and why the task becomes              without increasing pressure?
                                            difficult.

5. Natural consequences                     Connect behavior to plausible               Can this help this user act
                                            outcomes, without                           without increasing pressure?
                                            fearmongering.

6. Comparison of behaviour                  Use examples and peer context               Can this help this user act
                                            where helpful, not as a default             without increasing pressure?
                                            competition.

7. Associations                             Make situations easier to                   Can this help this user act
                                            recognize and change the                    without increasing pressure?
                                            meaning of cues.

8. Repetition and substitution              Help practice, substitute, and              Can this help this user act
                                            gradually strengthen reliable               without increasing pressure?
                                            behavior.

9. Comparison of outcomes                   Help users judge choices using              Can this help this user act
                                            credible, relevant comparisons.             without increasing pressure?

10. Reward and threat                       Use incentives cautiously;                  Can this help this user act
                                            reinforcement should not                    without increasing pressure?
                                            undermine autonomy.






                                                                                            ASCEND  |  RESEARCH FIELD GUIDE  •  2


## PDF page 3

Family                                      Focus                                       Most relevant Ascend question

11. Regulation                              Support resource management,                Can this help this user act
                                            coping and safe emotional                   without increasing pressure?
                                            regulation.

12. Antecedents                             Alter the environment before the            Can this help this user act
                                            behavior is required.                       without increasing pressure?

13. Identity                                Support a chosen self-concept               Can this help this user act
                                            grounded in real actions rather             without increasing pressure?
                                            than empty labels.

14. Scheduled consequences                  Arrange consequences carefully;             Can this help this user act
                                            many are ethically unsuitable for           without increasing pressure?
                                            a supportive coach.

15. Self-belief                             Build perceived capability using            Can this help this user act
                                            evidence and achievable practice.           without increasing pressure?

16. Covert learning                         Use mental imagery sparingly,               Can this help this user act
                                            clearly separated from validated            without increasing pressure?
                                            outcomes.

The 16 families are organizational categories, not a psychological model of 16 separate brain systems. They
can overlap in application. A good selection process starts from the user’s actual barrier rather than from
a desire to “use every family.”

3. Complete 93-technique interpretation index

This section gives every official code and label, followed by a new application sketch. Sketches are short
on purpose; the primary PDF [1] should be used for formal definitions and coding decisions.

1. Goals and planning

Design function: Turn aspirations into workable actions; select an achievable target and revisit it when
constraints change.
   •     1.1 Goal setting (behavior). Ascend interpretation: User agrees to a realistic weekly walking
         target rather than a vague intention to be healthy.

   •     1.2 Problem solving. Ascend interpretation: Coach asks what blocked exercise and helps design a
         workable alternative.

   •     1.3 Goal setting (outcome). Ascend interpretation: User defines a desired outcome such as
         comfortably climbing stairs.

   •     1.4 Action planning. Ascend interpretation: Specify when and where a five-minute movement
         session will happen.

   •     1.5 Review behavior goal(s). Ascend interpretation: Revisit a daily reading target after examining
         completion patterns.

   •     1.6 Discrepancy between current behavior and goal. Ascend interpretation: Show the
         difference between a chosen plan and completed activities without shaming.



                                                                                            ASCEND  |  RESEARCH FIELD GUIDE  •  3


## PDF page 4

   •     1.7 Review outcome goal(s). Ascend interpretation: Reassess whether an outcome target remains
         meaningful or feasible.

   •     1.8 Behavioral contract. Ascend interpretation: Provide an optional shared commitment
         document with explicit consent.

   •     1.9 Commitment. Ascend interpretation: Invite the user to state the action they genuinely intend
         to take.

2. Feedback and monitoring

Design function: Make behavior visible, distinguish performance from outcomes, and use measurements
carefully.
   •     2.1 Monitoring of behavior by others without feedback. Ascend interpretation: With consent, a
         trusted coach observes whether sessions occurred, without automatic feedback.

   •     2.2 Feedback on behaviour. Ascend interpretation: After a completed stretch session, report
         duration and relevant technique feedback.

   •     2.3 Self-monitoring of behaviour. Ascend interpretation: Let users tick off hydration actions or
         log a focused study block.

   •     2.4 Self-monitoring of outcome(s) of behaviour. Ascend interpretation: User tracks their
         perceived energy as an outcome, separately from actions.

   •     2.5 Monitoring of outcome(s) of behavior without feedback. Ascend interpretation: With
         permission, record a performance score for later evaluation without commenting immediately.

   •     2.6 Biofeedback. Ascend interpretation: Use verified, suitable physiological signals for feedback,
         avoiding diagnosis.

   •     2.7 Feedback on outcome(s) of behavior. Ascend interpretation: Display longer-term changes in
         an appropriately measured personal outcome.

3. Social support

Design function: Enlist encouragement or practical help while preserving privacy and choice.
   •     3.1 Social support (unspecified). Ascend interpretation: Provide an opt-in buddy system for
         encouragement.

   •     3.2 Social support (practical). Ascend interpretation: Help arrange transportation or a shared
         study environment.

   •     3.3 Social support (emotional). Ascend interpretation: Enable a trusted contact or coach to
         acknowledge setbacks without judgment.

4. Shaping knowledge

Design function: Improve understanding of what to do and why the task becomes difficult.
   •     4.1 Instruction on how to perform the behavior. Ascend interpretation: Show a clear, safe
         movement demonstration before asking for repetition.

   •     4.2 Information about Antecedents. Ascend interpretation: Identify situations that tend to
         precede missed routines.





                                                                                          ASCEND  |  RESEARCH FIELD GUIDE  •  4


## PDF page 5

   •     4.3 Re-attribution. Ascend interpretation: Help separate an inconvenient environment from a
         global claim of personal failure.

   •     4.4 Behavioral experiments. Ascend interpretation: Compare two morning-routine designs for
         one week each, then inspect actual results.

5. Natural consequences

Design function: Connect behavior to plausible outcomes, without fearmongering.
   •     5.1 Information about health consequences. Ascend interpretation: Provide qualified
         information about the benefits and risks of suitable activity.

   •     5.2 Salience of consequences. Ascend interpretation: Help the user articulate why being able to
         walk comfortably matters to them.

   •     5.3 Information about social and environmental consequences. Ascend interpretation:
         Explain, with evidence where available, how an action might affect a shared environment.

   •     5.4 Monitoring of emotional consequences. Ascend interpretation: Ask how the person feels
         after a study session, without claiming causation.

   •     5.5 Anticipated regret. Ascend interpretation: Optionally reflect on future disappointment in a
         non-coercive way; do not exploit anxiety.

   •     5.6 Information about emotional consequences. Ascend interpretation: Share cautious
         information about emotional effects, not universal promises.

6. Comparison of behaviour

Design function: Use examples and peer context where helpful, not as a default competition.
   •     6.1 Demonstration of the behavior. Ascend interpretation: Show an accessible example of correct
         plant watering or exercise technique.

   •     6.2 Social comparison. Ascend interpretation: Offer opt-in comparison with a relevant peer group;
         hide rankings by default.

   •     6.3 Information about others’ approval. Ascend interpretation: Describe genuine supportive
         social expectations only when relevant and accurate.

7. Associations

Design function: Make situations easier to recognize and change the meaning of cues.
   •     7.1 Prompts/cues. Ascend interpretation: Send a reminder near an agreed opportunity, subject to
         quiet hours.

   •     7.2 Cue signalling reward. Ascend interpretation: Associate a completed milestone with a
         meaningful progress summary.

   •     7.3 Reduce prompts/cues. Ascend interpretation: Fade reminders after a routine becomes self-
         sustaining.

   •     7.4 Remove access to the reward. Ascend interpretation: If opted in, temporarily gate an optional
         reward until meaningful action occurs.







                                                                                           ASCEND  |  RESEARCH FIELD GUIDE  •  5


## PDF page 6

   •     7.5 Remove aversive stimulus. Ascend interpretation: Remove a mildly unpleasant interface
         barrier after target behavior; avoid manipulative threats.

   •     7.6 Satiation. Ascend interpretation: Use only in suitable expert-reviewed contexts; do not build
         compulsive exposure loops.

   •     7.7 Exposure. Ascend interpretation: Any exposure-based intervention needs expert boundaries;
         not a general-purpose coaching feature.

   •     7.8 Associative learning. Ascend interpretation: Consistently connect a neutral cue with the
         chosen, achievable starting action.

8. Repetition and substitution

Design function: Help practice, substitute, and gradually strengthen reliable behavior.
   •     8.1 Behavioral practice/rehearsal. Ascend interpretation: Provide a rehearsal mode for a new
         task before the real moment arrives.

   •     8.2 Behavior substitution. Ascend interpretation: Replace doomscrolling with a short, user-
         chosen break activity.

   •     8.3 Habit formation. Ascend interpretation: Attach a short action to a consistent existing routine.

   •     8.4 Habit reversal. Ascend interpretation: If appropriate, develop an alternative response to a
         habitual cue; avoid clinical claims.

   •     8.5 Overcorrection. Ascend interpretation: Generally avoid; risks making the coach punitive.

   •     8.6 Generalisation of target behavior. Ascend interpretation: Support transferring a learned
         routine to new but comparable environments.

   •     8.7 Graded tasks. Ascend interpretation: Increase study, mobility, or practice difficulty gradually
         after demonstrated success.

9. Comparison of outcomes

Design function: Help users judge choices using credible, relevant comparisons.
   •     9.1 Credible source. Ascend interpretation: Show the source behind a specific health or study
         recommendation.

   •     9.2 Pros and cons. Ascend interpretation: Help compare morning and evening workout plans
         including real tradeoffs.

   •     9.3 Comparative imagining of future outcomes. Ascend interpretation: Explore how two
         plausible choices may affect the next month, without predicting certainty.

10. Reward and threat

Design function: Use incentives cautiously; reinforcement should not undermine autonomy.
   •     10.1 Material incentive (behavior). Ascend interpretation: Offer an announced, real-world
         incentive for a chosen activity, if appropriate.

   •     10.2 Material reward (behavior). Ascend interpretation: Deliver an agreed tangible reward after
         verified action.





                                                                                            ASCEND  |  RESEARCH FIELD GUIDE  •  6


## PDF page 7

   •     10.3 Non-specific reward. Ascend interpretation: Provide a surprise positive acknowledgment
         without making it a gambling loop.

   •     10.4 Social reward. Ascend interpretation: Offer respectful praise grounded in observed effort, not
         flattery.

   •     10.5 Social incentive. Ascend interpretation: Explain in advance that a peer group may celebrate a
         completed challenge.

   •     10.6 Non-specific incentive. Ascend interpretation: Describe a modest future benefit without
         overpromising.

   •     10.7 Self-incentive. Ascend interpretation: Let users choose a personal treat contingent on a self-
         selected task.

   •     10.8 Incentive (outcome). Ascend interpretation: Tie a chosen incentive to an outcome the user
         can fairly influence.

   •     10.9 Self-reward. Ascend interpretation: Let the user decide how to recognize a genuine milestone.

   •     10.10 Reward (outcome). Ascend interpretation: Acknowledge an achieved outcome such as
         completing a full month of practice.

   •     10.11 Future punishment. Ascend interpretation: Avoid coercive penalties; do not make distress
         or financial loss a default mechanic.

11. Regulation

Design function: Support resource management, coping and safe emotional regulation.
   •     11.1 Pharmacological support. Ascend interpretation: Out of scope for autonomous app coaching;
         refer medication questions to clinicians.

   •     11.2 Reduce negative emotions. Ascend interpretation: Offer an optional grounding or relaxation
         exercise, staying clear of diagnosis.

   •     11.3 Conserving mental resources. Ascend interpretation: Suggest batching choices, pre-placing
         tools, and reducing repeated decisions.

   •     11.4 Paradoxical instructions. Ascend interpretation: Not suitable for broad automated
         deployment without domain expertise.

12. Antecedents

Design function: Alter the environment before the behavior is required.
   •     12.1 Restructuring the physical environment. Ascend interpretation: Suggest placing a water
         bottle near the desk before the workday.

   •     12.2 Restructuring the social environment. Ascend interpretation: Arrange a quiet shared
         working hour with a trusted collaborator.

   •     12.3 Avoidance/reducing exposure to cues for the behavior. Ascend interpretation: Enable a
         chosen distraction-limiting mode during focus sessions.

   •     12.4 Distraction. Ascend interpretation: Offer a user-chosen alternate focus when an unhelpful
         urge appears.




                                                                                           ASCEND  |  RESEARCH FIELD GUIDE  •  7


## PDF page 8

   •     12.5 Adding objects to the environment. Ascend interpretation: Prepare running shoes by the
         door to lower startup friction.

   •     12.6 Body changes. Ascend interpretation: Treat as specialist territory; do not recommend invasive
         or risky body modification.

13. Identity

Design function: Support a chosen self-concept grounded in real actions rather than empty labels.
   •     13.1 Identification of self as role model. Ascend interpretation: Invite a successful learner to
         describe what they did to help others.

   •     13.2 Framing/reframing. Ascend interpretation: Present a missed session as information for
         redesigning the plan.

   •     13.3 Incompatible beliefs. Ascend interpretation: Carefully explore tension between stated
         priorities and current routines.

   •     13.4 Valued self-identity. Ascend interpretation: Connect a task to the identity the user actually
         wants, such as becoming a careful maker.

   •     13.5 Identity associated with changed behavior. Ascend interpretation: Reflect that repeatedly
         practicing a skill may support a chosen identity.

14. Scheduled consequences

Design function: Arrange consequences carefully; many are ethically unsuitable for a supportive coach.
   •     14.1 Behavior cost. Ascend interpretation: If enabled, track the real time or effort cost of a
         behavior rather than inventing punishments.

   •     14.2 Punishment. Ascend interpretation: Do not use threats, shame, or harmful punishments as a
         default.

   •     14.3 Remove reward. Ascend interpretation: Avoid stripping away earned identity or past
         progress after a setback.

   •     14.4 Reward approximation. Ascend interpretation: Recognize a safe, meaningful attempt at a
         challenging behavior.

   •     14.5 Rewarding completion. Ascend interpretation: Celebrate a completed user-chosen task with
         a proportional game reward.

   •     14.6 Situation-specific reward. Ascend interpretation: Reward completing an action in the
         previously difficult context.

   •     14.7 Reward incompatible behavior. Ascend interpretation: Recognize a behavior that cannot
         coexist with the unwanted habit.

   •     14.8 Reward alternative behavior. Ascend interpretation: Recognize a useful replacement
         behavior rather than focusing on failure.

   •     14.9 Reduce reward frequency. Ascend interpretation: Gradually reduce external rewards when
         a task is becoming intrinsically sustainable.







                                                                                            ASCEND  |  RESEARCH FIELD GUIDE  •  8


## PDF page 9

   •     14.10 Remove punishment. Ascend interpretation: Stop a previously agreed benign consequence
         after safe target behavior; avoid coercion.

15. Self-belief

Design function: Build perceived capability using evidence and achievable practice.
   •     15.1 Verbal persuasion about capability. Ascend interpretation: Offer calibrated encouragement
         based on actual progress.

   •     15.2 Mental rehearsal of successful performance. Ascend interpretation: Walk through a
         manageable future action and likely obstacles.

   •     15.3 Focus on past success. Ascend interpretation: Bring up a documented earlier win when the
         user doubts their ability.

   •     15.4 Self-talk. Ascend interpretation: Help the user choose a credible phrase for a difficult moment.

16. Covert learning

Design function: Use mental imagery sparingly, clearly separated from validated outcomes.
   •     16.1 Imaginary punishment. Ascend interpretation: Avoid negative imagery that creates fear or
         distress.

   •     16.2 Imaginary reward. Ascend interpretation: Invite imagining a realistic positive consequence if
         the user finds it helpful.

   •     16.3 Vicarious consequences. Ascend interpretation: Use a realistic case study of someone
         learning from a task outcome.

4. Select techniques by behavioral diagnosis

Observed problem                 Ask first                        Lower-friction                   Important alternative
                                                                  candidate techniques             explanation

User forgets a valued            Is there a reliable              1.4 action planning; 7.1         Bad timing or
daily task                       opportunity?                     prompts/cues; 12.5               inconsistent
                                                                  adding objects                   environment

User feels a task is too         Can the task be safely           8.7 graded tasks; 1.2            Fatigue, illness, or
big                              reduced?                         problem solving; 11.3            competing demands
                                                                  conserving mental
                                                                  resources

User knows what to do            What is the last point of        1.4 action planning; 12.1        Goal was never
but keeps postponing             friction?                        environmental                    genuinely chosen
                                                                  restructuring; 8.3 habit
                                                                  formation

User tries but cannot            Is technique or                  4.1 instructions; 6.1            Accessibility or physical
execute correctly                knowledge the blocker?           demonstration; 8.1               limitation
                                                                  rehearsal








                                                                                            ASCEND  |  RESEARCH FIELD GUIDE  •  9


## PDF page 10

Observed problem                 Ask first                        Lower-friction                    Important alternative
                                                                  candidate techniques              explanation

User feels defeated after        Is shame keeping them            13.2 reframing; 15.3 past         An overly punishing
missed days                      away?                            success; 1.5 review goals         product design

User loses interest after        Does the task still              1.7 review outcome                External rewards
initial excitement               matter?                          goals; 4.4 behavioral             crowding out purpose
                                                                  experiments; 8.2
                                                                  substitution

User already maintains           Is coaching now                  7.3 reduce prompts; 14.9          Notifications are now
the habit                        unnecessary?                     reduce reward                     unnecessary friction
                                                                  frequency

The model should not infer mental-health diagnoses, emotions, intent, motivation, or physiological state
solely from missing task logs. Missed check-ins are ambiguous observations.

5. Practical coaching workflows

Workflow A: watering plants every day
   1.    Define target behavior: identify which plants need watering and avoid an unsafe blanket rule
         that all plants should be watered daily.

   2.    Choose an opportunity: attach the inspection or watering task to an existing routine, such as
         checking the balcony after breakfast (1.4, 8.3).

   3.    Lower setup friction: place the watering can where it can be reached safely (12.5).

   4.    Support verification: allow a quick image, a completed task check, or a user attestation. A photo
         comparison cannot prove adequate watering; it can only provide partial evidence.

   5.    Respond to misses: ask whether the timing was poor, the plant did not need water, or the user
         was absent (1.2).

   6.    Review outcome: assess plant health separately from the watering action. More watering is not
         necessarily better.

   7.    Fade reminders: reduce prompting once the routine becomes reliable (7.3).

Workflow B: resistance to exercise
   1.    Ask whether the person still wants this goal today. Avoid treating a refusal as disobedience.

   2.    Check whether pain, illness, excessive fatigue, or a legitimate obligation might make exercise
         inappropriate. Escalate health concerns rather than generating an exercise prescription.

   3.    If the user wants to proceed, propose an achievable alternative, e.g., a brief warm-up rather than a
         full session (8.7).

   4.    Offer instructions for movements the person selects and can safely perform (4.1, 6.1).

   5.    Record voluntary action completed, not a model’s guess about effort (2.3, 2.2).






                                                                                           ASCEND  |  RESEARCH FIELD GUIDE  •  10


## PDF page 11

   6.    Ask whether the intervention helped and whether to repeat it. Use failures to revise the plan (1.5,
         1.2).

Workflow C: recovering from a broken routine

Bad pattern: “You lost your streak, you have failed, come back immediately.” Better sequence:
acknowledge the gap neutrally, ask whether the goal remains valued, offer a smaller restart, and preserve
genuine historical achievements. Relevant components include 13.2, 15.3, 1.5 and 8.7. The game economy
must not force penalties merely because the user has had a difficult week.

6. Product architecture: an explicit intervention catalog

A reproducible catalog should include at least these fields:
Field                                                             Description

technique_code                                                    Official BCT code when clearly applicable

target_behavior                                                   Narrowly specified observable action

barrier_hypothesis                                                Testable claim about why the action is failing

evidence_basis                                                    Source, domain, quality, and applicability limits

eligible_contexts                                                 When the technique might fit

exclusion_rules                                                   Safety, age, privacy, clinical, and autonomy
                                                                  boundaries

user_permission                                                   Whether the user opted in to this intervention and
                                                                  channel

delivery_policy                                                   Timing, surface, frequency cap, quiet hours, cool-
                                                                  down

fallback                                                          What to do after rejection or low confidence - often
                                                                  nothing

outcome_measure                                                   Meaningful action or longer-term progress, not
                                                                  clicks alone

experiment_version                                                Which implementation generated the result

An illustrative selection rule: if the person reports forgetting a valued task and permits reminders, test a
context-appropriate cue. If they report not wanting to do the task, a reminder is a poor default; revisit goal
alignment. If they opt out, cease that intervention.

Separating state estimation from action policy

The coach should maintain uncertainty. “Three missed entries” is an observation; “low motivation” is one
hypothesis among several. A safer workflow is: observation -> possible explanations -> ask a short
question or choose no action -> user clarification -> eligible intervention -> observable outcome -> policy
update.









                                                                                           ASCEND  |  RESEARCH FIELD GUIDE  •  11


## PDF page 12

Do not allow the same model component to invent evidence, select an intervention, evaluate its
effectiveness, and self-certify success. Independent event logging and meaningful randomized
comparisons matter.

7. Evidence standards and experiment design

Use three levels of evidence: (A) supported externally in relevant research; (B) plausible product
hypothesis inspired by research but untested here; (C) directly tested in Ascend with an adequate
comparison. A taxonomy label on its own is not a level-A efficacy claim.

Suggested experimental ladder
   •     Phase 0 - comprehension: Does the user understand the proposed action and permission
         settings?

   •     Phase 1 - feasibility: Can the user complete the action, verify it, and stop notifications at any
         point?

   •     Phase 2 - randomized comparison: Compare an intervention with a suitable no-prompt or
         alternative-support condition.

   •     Phase 3 - heterogeneity: Study who benefits, who is harmed, and when. Do not personalize on
         spurious small-sample patterns.

   •     Phase 4 - sustained outcomes: Measure actual progress over weeks, recovery after lapses, opt-
         outs, and autonomy - not simply session time.

Useful core metrics: verified completion rate per eligible opportunity, goal-attainment trend, seven- and
thirty-day re-engagement after a missed week, notification rejection, perceived pressure, false-verification
rate, and willingness to recommend the intervention. Distinguish task completion from long-term
outcomes; they are not interchangeable.

8. Ethics, safety, and constraints

No coercive defaults: punitive mechanisms, financial penalties, artificial scarcity, and guilt can produce
short-term compliance while degrading trust or well-being. The existence of a technique in the taxonomy
does not imply an endorsement for consumer deployment.

User control: explicit goals, understandable rationale, editable preferences, opt-out, pause, deletion, and
ability to reject a suggested task without stigma.

No fabricated measurement: camera evidence may be incomplete or misleading. Store minimal
necessary data, prefer on-device processing where possible, and keep raw imagery subject to explicit
retention rules.

Scope limits: a general-purpose AI coach should not infer conditions, prescribe treatment, or use clinically
sensitive behavioral strategies without proper expertise and safeguards.

Reward integrity: XP should reward legitimate real-world effort and never overwrite historical success as
punishment for nonattendance. A designed reward is not a substitute for physical skill acquisition.













                                                                                          ASCEND  |  RESEARCH FIELD GUIDE  •  12


## PDF page 13

9. Implementation backlog for Ascend

Priority                         Feature hypothesis               BCT candidates                   Test condition

P0                               Task starts faster when          1.4, 11.3                        Compare home screen
                                 the next useful step is                                           versions on actual starts
                                 immediately visible

P0                               Missed-task recovery             1.2, 8.7, 13.2                   Recovery rate and
                                 improves when the                                                 perceived pressure
                                 coach offers a smaller
                                 restart

P0                               One-tap “pause this              7.3, user-control                Opt-out satisfaction and
                                 coaching” increases              safeguard                        long-term retention
                                 trust

P1                               Contextual cues                  7.1, 8.3                         Completion per eligible
                                 outperform fixed daily                                            opportunity
                                 reminders for select
                                 tasks

P1                               Verified progress                2.2, 2.3                         Continued task
                                 feedback supports                                                 completion, not screen
                                 weekly continuation                                               time

P1                               Thoughtful reward                14.9, 7.3                        Action persistence after
                                 fading preserves                                                  fewer prompts
                                 motivation

P2                               Character-growth                 13.4, reward-related             Actual behavior gain
                                 framing increases effort         BCTs                             and pressure ratings
                                 for selected users


10. Exercises for the research team

Exercise 1 - coding audit: Gather ten proposed Ascend notifications. For each, identify the narrow
behavior, hypothesized barrier, technique code, and user permission. Flag content that cannot be coded
confidently.

Exercise 2 - reverse analysis: Start with three missed workouts. Propose three different possible causes
and a different intervention for each. Then show how you would tell which hypothesis was correct
without over-surveillance.

Exercise 3 - ethical red-team: Take a streak-loss mechanic. List its potential upsides, harms, affected user
groups, alternatives, and required consent. Specify a criterion that would cause the team to remove it.

Exercise 4 - reproducibility: Write a one-page protocol for one intervention: eligibility, exact wording,
timing, exclusion, logging, and primary outcome. If another engineer cannot reproduce it, it is not ready
for an experiment.










                                                                                          ASCEND  |  RESEARCH FIELD GUIDE  •  13


## PDF page 14

References and original materials

[1] Michie et al. BCT Taxonomy (v1): 93 hierarchically-clustered techniques. Official PDF: https://www.bct-
taxonomy.com/pdf/BCTTv1_PDF_version.pdf

[2] Michie, S., Richardson, M., Johnston, M., et al. (2013). The behavior change technique taxonomy (v1) of
93 hierarchically clustered techniques. Annals of Behavioral Medicine, 46(1), 81-95. DOI: 10.1007/s12160-
013-9486-6. University repository: https://openaccess.city.ac.uk/id/eprint/3293/

[3] BCT Taxonomy Training. Background, taxonomy and current availability: https://www.bct-
taxonomy.com/

[4] Michie, S., van Stralen, M. M., & West, R. (2011). The Behaviour Change Wheel: A new method for
characterising and designing behaviour change interventions. DOI: 10.1186/1748-5908-6-42.
https://doi.org/10.1186/1748-5908-6-42

End of original study guide. Formal definitions and original published examples remain with the source
documents.






































































                                                                                          ASCEND  |  RESEARCH FIELD GUIDE  •  14
