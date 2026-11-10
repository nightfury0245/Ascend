---
source_file: 03_Ascend_Smart_Photo_Proof_SHA_and_Verification_Spec.docx
source_package: Ascend Product Research and Architecture Package
source_date: 2026-11-10
source_archive_sha256: 59813E5F6FA5F7BF3A342B509AC2E43FC1A82F754C0B856A35C5271150C72E6B
conversion: imported Word source converted to Markdown; tables preserved as Markdown where applicable
---

ASCEND / ENGINEERING SPECIFICATION

# Ascend \| Smart Photo Proof & SHA Specification

Evidence-aware verification for recurring chores, workouts, learning, and real-life milestones.

10 November 2026 • Version 1.0 • Concept and design specification

SCOPE NOTE These documents describe the founder’s intended Ascend concept and independently researched market/technology evidence. The live website was accessible, but its interactive application could not be audited from publicly readable content. Features listed as proposed are not claimed to be shipped.

## Executive decision

Build a task-aware evidence pipeline, not a universal “photo equals completed” classifier. The system should identify exact replay using SHA-256, near-duplicates using perceptual fingerprints, the same location/object using scene-level matching, and relevant state changes using task-specific visual logic. It must communicate uncertainty and retain a self-report path.

CRITICAL LIMITATION A water glass in a photo proves that a glass was visible; it does not prove the water was consumed. A photo of a plant does not prove it was watered. Static photographs are often insufficient for temporal actions.

## 1. Functional scope

Works with user-added recurring tasks and AI-issued quests.

Optional guided live capture for photo-suitable activities.

Compares each attempt with recent task-specific history rather than the user’s entire camera roll.

Detects exact and perceptual reuse without falsely treating unchanged scenes as dishonest.

Stores an evidence outcome plus a concise reason, and can request an additional capture or video.

Minimizes personal-image retention and offers deletion and appeal.

## 2. Evidence taxonomy

| Task | What a picture can show | What it cannot prove | Recommended mode |
| --- | --- | --- | --- |
| Make bed | Final arrangement; before/after difference | Who made it or precisely when | Optional pair of photos |
| Clean desk | Objects removed, relative cleanliness | Entire cleaning process | Before/after or still state |
| Water plants | Plant/pot identity; perhaps wet soil | Water was actually poured; quantity | Self-report or short live clip |
| Drink water | Presence/level of glass or bottle | Swallowing, hydration, fluid amount | Self-report / intake log |
| Take medication | Pill/container visible | Medicine taken safely | Do not demand photo proof; private log |
| Push-ups | Body position in frame | Accurate repetitions from one still | On-device motion tracking |
| Code exercise | Screenshot of code | Program actually passes tests | Sandboxed tests |

## 3. Why SHA-256 and visual fingerprints both matter

| Technique | What it answers | Failure mode |
| --- | --- | --- |
| SHA-256 file digest | Are these bytes exactly the same? | Compressed or resized same photo changes digest |
| Perceptual hash (pHash/dHash) | Is the overall image visually near-identical? | May miss edits/crops or confuse visually similar scenes |
| Local feature matching | Is the same distinctive object/scene present? | Angles, texture and lighting can break matches |
| Image embedding similarity | Are images semantically related? | Similar is not same and may be misleading |
| Task-specific before/after model | Did the observable target state change? | May not correlate with actual action |
| Challenge-linked live capture | Was the image gathered in the assigned session? | Does not fully rule out spoofing |
| C2PA provenance, if available | What signed creation/edit history accompanies the file? | Provenance does not prove the underlying chore |

Cryptographic hashes are designed to detect byte-level changes. Perceptual hashing is designed to survive minor visual changes, but peer-reviewed evaluation notes important failures under manipulation. Treat all scores as supporting evidence, not an infallible cheating detector. [T4][T5][T6][T7]

## 4. Proposed Smart Fingerprint Builder

### 4.1 Per-task fingerprint

For each task, construct a compact, versioned baseline from a limited set of opt-in photos: SHA-256 digest; pHash/dHash; a normalized image embedding; detected target objects and their bounding boxes; limited local features or segmentation mask; camera session ID; and confidence metadata. Store no global persistent identity embedding of the user, and avoid faces where not needed.

### 4.2 Compare against last N captures

Default design hypothesis: compare the new capture to the last 3–5 accepted or appealed captures for that same task, plus any explicitly pinned reference image. This is a tunable engineering default and must be tested. A recurring plant task may legitimately show almost no visual changes across days; the algorithm must not require difference for every activity.

### 4.3 Capture-to-decision algorithm

1. Load the task’s evidence policy and obtain just-in-time camera consent.

2. Create an expiring server nonce and device session ID; prefer in-app live capture over arbitrary gallery upload for stronger provenance.

3. Compute SHA-256 of original bytes on device and reject or flag exact replay from the same task history.

4. Compute perceptual hash and compare Hamming distance to recent hashes; flag suspicious near-duplicates, not visually unchanged real-world scenes.

5. Detect target object(s), compare location/scene embeddings, and assess whether the requested state is visible.

6. If the task requires an action over time, ask for a short video or a before/after pair; do not pretend a still proves motion.

7. Aggregate typed signals under a task-specific policy to return verified/supported/self-reported/needs-retry; keep reason codes.

8. Discard raw evidence by default after an agreed window; persist task-linked derived features only if needed and consented.

## 5. Proof decision policy (example, not calibrated)

Do not use one fixed weighted sum for all tasks. Use a rules-first policy with separate score components: capture_provenance, replay_risk, target_visibility, target_state, action_observability, temporal_consistency. Define policies per task family. Uncertainty triggers a retry or alternative completion path rather than a punishment.

| Condition | Possible result | Explanation shown |
| --- | --- | --- |
| Byte-identical submission | Rejected evidence; allow redo | “This appears to be the same photo used earlier.” |
| Near-identical scene, task allows unchanged appearance | Supported, not rejected | “Same plant found; watering action not visible.” |
| Clear before/after tidy room | Verified visible state change | “The target area is visibly tidier.” |
| Watering clip shows pour near plant | Supported action observation | “A pouring action is visible; quantity is uncertain.” |
| Poor light or obstructed view | Needs retry or self-report | “The item is difficult to see.” |
| Glass is full, user claims drank | Self-reported only | “The photo does not establish drinking.” |

## 6. Task-specific verification designs

### 6.1 Watering plants

Preferred low-friction experience: recurring check-in plus optional photograph. A weekly baseline photo can support the plant journal (growth/condition) but does not establish daily watering. If the user wants stronger evidence, offer a 3–7 second live clip showing water application, with no promise of precise quantity or plant health judgment. Weather, plant species and soil moisture may matter more than daily uniform schedules; the Director should ask what kind of plant it is before making care recommendations, and avoid over-watering guidance by default.

### 6.2 Drinking water

An image can detect a glass and perhaps liquid level, but cannot establish consumption. Keep private self-report and numeric habit logs. Avoid forcing facial recording or making health claims from observed container levels. An optional linked smart bottle can offer better quantitative information if the user explicitly connects it, but do not assume it is available.

### 6.3 Cleaning or tidying

Capture the same bounded surface before and after. Match the scene, estimate object clutter and changed regions, and explain that the visible outcome changed rather than that the chore’s every step was verified. Allow lighting/angle tolerance and manual correction.

### 6.4 Exercise

Still image fingerprints are not sufficient. Use a streaming pose model (33 landmarks supported by MediaPipe), exercise state machine (top/bottom transitions), temporal consistency, and minimum tracking confidence. Rep-counting must be evaluated on diverse body types, lighting, clothing and camera positions. Fall back gracefully if tracking fails. [T1]

## 7. Threat model and anti-abuse tiers

| Threat | Defence | Residual limitation |
| --- | --- | --- |
| Reuse an identical image | SHA-256 match + historical lookup | Can re-encode or crop |
| Resize / re-encode an old photo | Perceptual hash + image embedding | Can evade with enough edits |
| Show photo/video to camera | Live challenge and screen/moire heuristics | No perfect spoof defence |
| Fake EXIF timestamp | Server nonce and ingest timestamp | Neither proves the actual action |
| Synthetic/generated image | Optional provenance + anomaly signals | Detection unreliable; do not overclaim |
| Collect excessive household imagery | On-device preprocessing + expiry | Derived features may still be sensitive |
| Model bias / false rejection | Task-specific evaluation + user appeal | Calibration required |

## 8. Data model and API contract

EvidenceSession {id, task_id, nonce, created_at, expires_at, capture_policy_version, device_attestation_if_available}; ImageFingerprint {sha256, phash, dhash, embedding_model_version, object_tags, region_features, prior_task_refs}; ProofResult {status, reason_codes, verified_observations, unsupported_claims, confidence_by_signal, evaluator_version, expiry}.

POST /evidence/session → {nonce, capture_constraints}; POST /evidence/submit → {receipt_id, status: pending}; GET /evidence/{receipt_id} → ProofResult; POST /evidence/{id}/appeal → {user_explanation, alternative_proof}. All endpoints require user-authenticated task access and explicit retention choices.

## 9. Pseudocode: evidence assessment

policy = load_evidence_policy(task.type, task.user_preferences)

capture = verify_capture_session(nonce, expiring_session, user_consent)

sha = SHA256(capture.original_bytes)

if sha in prior_exact_hashes(task): return REPLAY_FLAG + RETRY_OPTION

near_duplicate = phash_distance(capture, recent_task_images) < calibrated_threshold

scene = match_target_scene(capture, task.references)

observations = task_specific_visual_checks(capture, scene)

if policy.requires_motion and not capture.has_temporal_evidence: return SUPPORTED_OR_SELF_REPORT

return apply_policy(provenance, near_duplicate, observations, confidence, appeal_path)

The similarity threshold and action classifier must be calibrated against task-labeled examples; the pseudocode does not define production-safe thresholds or a universal proof of authenticity.

## 10. Validation dataset and evaluation plan

Build a consented evaluation set for each supported chore with different phone cameras, lighting, backgrounds, image compression, near-identical genuine scenes, gallery replays, edited photos, before/after pairs, and difficult visual cases. Include explicit “cannot infer from photo” examples (plant present, water glass present). Do not use private customer imagery to train by default.

| Metric | Measurement | Failure implication |
| --- | --- | --- |
| False acceptance rate | % invalid evidence treated as verified | Unfair XP/mastery inflation |
| False rejection rate | % valid evidence rejected | Frustration and churn |
| Uncertainty routing accuracy | Correctly requests alternate evidence | Calibrated trust |
| Latency p95 | Capture to decision on supported devices | Friction and battery |
| Retention footprint | Bytes and derived features per task | Privacy and cost |
| User override satisfaction | Resolution of appeal/fallback | Trust and control |

## 11. Data minimization and consent

Default: process on device and store a signed result with minimal features, not the whole household image.

Obtain consent for each evidence modality; do not use gallery contents or camera in the background.

Explain retention and offer a per-task “delete photo history” control.

For cloud analysis, encrypt evidence in transit and at rest; implement time-bound deletion and access logging.

Provide an alternative to image capture for users with accessibility, privacy or camera constraints.

Avoid gathering faces, children, IDs, medications or sensitive documents when verifying chores.

C2PA can provide cryptographic provenance where supported, but cannot prove that a real-world action happened. [T7]

Treat video and image-derived embeddings as potentially identifying data even if originals are deleted. [T10]

## 12. Scope and build milestones

| Release | Deliverable | Proof of completion |
| --- | --- | --- |
| M0 | Self-report + SHA-256 duplicate prevention | Repeat exact image reliably flagged |
| M1 | Task-scoped pHash and scene similarity | Calibration dataset with error rates |
| M2 | Before/after validation for tidy/clean chores | Transparent observable-state labels |
| M3 | Motion evidence for watering and workouts | Temporal evidence, controlled capture, evaluation |
| M4 | Personalized evidence policy | User-adjustable friction and confident fallback |

## 13. Explicit non-goals

No claim that a still photo proves drinking, medication intake, or watering.

No permanent covert camera operation or full-gallery indexing.

No “fraud” accusation from a perception score alone.

No automatic medical advice based on plant, body or hydration image.

No reliance on EXIF or SHA-256 as sole anti-replay controls.

## Sources and traceability

Sources are included for reproducibility. Product features are based on public descriptions and may change; store thresholds are cumulative downloads, not active users. Claims and estimates are labeled as such.

[T1] MediaPipe Pose Landmarker https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker

[T4] NIST SHA-256 glossary https://csrc.nist.gov/glossary/term/SHA_256

[T5] OpenCV image hashing module https://docs.opencv.org/4.12.0/d4/d93/group__img__hash.html

[T6] Perceptual hashing manipulation limitations https://www.sciencedirect.com/science/article/pii/S1877050921011030

[T7] C2PA Content Credentials specification https://spec.c2pa.org/specifications/specifications/2.2/specs/ContentCredentials.html

[T10] ICO data protection by design https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default
