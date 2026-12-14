"""Project stories and STAR outlines

Approach:
Project story structure (about two minutes each): 1. context and why it mattered, 2. your role, 3. the hardest technical decision and the option you rejected, 4. the result with a number, 5. what you'd do differently. Fill the brackets with your real numbers; cut any sentence that isn't your decision or a result.

1. Plate detection on Android. Context: [who uses it, what it replaced]. Role: I built the training pipeline and the on-device integration. Decision: [model size and input resolution] instead of [the larger model], because [latency budget on a mid-range phone]; I verified pre-processing parity between Python and Android with a tensor-comparison test. Result: mAP50 [x] at [y] ms per frame on [device], [z]% smaller after INT8. Next time: build the parity test on day one.
2. Floor-plan pipeline. Context: [input documents and output]. Role: [what you owned]. Decision: [segmentation or detection approach] over [rule-based alternative] because [reason]. Result: [accuracy or time saved]. Next time: [lesson].
3. Car-damage segmentation. Context: [insurance or inspection use]. Role: [labelling guideline, model, evaluation]. Decision: [how you handled reflections vs scratches]. Result: [IoU or review-time saving]. Next time: [lesson].
4. VerifyChain or your current project. Context, role, decision, result, next time, as above.

STAR outlines (Situation, Task, Action, Result), one line each, then fill in:
- Technical disagreement. S: a teammate wanted [approach]. T: pick a direction before [deadline]. A: I proposed a small experiment on the validation set and agreed the metric up front. R: [which won, by how much], and we kept the experiment as a regression test.
- Deadline nearly missed. S: [what slipped and why]. T: deliver [scope] by [date]. A: I cut scope to [core], said so early to [manager], and automated [slow step]. R: shipped on [date]; [what followed].
- Model failed in production. S: accuracy dropped on [night images / new phones]. T: find the cause and fix it. A: I sliced the errors, found [pre-processing mismatch / drift], fixed it and added a monitor. R: recovered to [x]; the monitor has caught [y] since.
- Learning something new fast. S: needed [TFLite / ONNX / FastAPI] for [project]. T: get it working in [time]. A: I built a minimal end-to-end version first, then improved it. R: [what shipped].
- Explaining to a non-technical manager. S: [manager] asked why the model "misses plates". T: explain the precision-recall trade-off. A: I showed ten example images at two thresholds and the cost of each type of error. R: we agreed on [threshold or policy].
- Unclear requirements. S: the request was "[vague ask]". T: turn it into something testable. A: I wrote three questions and a draft metric, and confirmed them in a short meeting. R: [a clear spec, what it prevented].

Questions to ask the interviewer: How does a model get from a notebook to production here? How do you monitor models after release? What would success look like for this role in six months?
"""
