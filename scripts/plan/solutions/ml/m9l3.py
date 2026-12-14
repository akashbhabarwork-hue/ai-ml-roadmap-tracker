"""Data plan for a car-damage segmentation model

Approach:
Sources: inspection photos from rental returns and insurance claims (with repair invoices as weak labels), pickup and return pairs of the same car, a small set of photos taken on purpose in hard conditions (rain, night, dark paint, garage lighting), and public car-damage datasets only for pre-training, after checking their licences.

Labelling guideline (one page):
- Classes: scratch, dent, crack (glass, lights), broken or missing part. Dirt, stickers, reflections and panel gaps are not damage.
- Scratch vs reflection: a scratch stays in place on the panel when you compare two angles; a reflection moves or follows light sources. If you can't tell from the photos available, label it "uncertain" instead of guessing.
- Minimum size: label damage at least 2 cm long on the car (roughly 10 pixels at the standard capture distance). Smaller marks are ignored.
- Polygons: follow the visible damage edge with about 1 cm of tolerance; one polygon per separate damage; a dent includes the deformed area, not the whole panel.
- Occlusion: label only the visible part.

Agreement: 10% of images go to two labellers. Measure mask IoU between their polygons (target ≥ 0.6 for scratches, ≥ 0.75 for dents and broken parts) and Cohen's kappa on the image-level "damaged or not" label. Review disagreements weekly and update the guideline with examples.

Active learning loop: train, run the model on new unlabelled photos, and send for labelling (a) the images with the most uncertain pixels (mean entropy in predicted damage regions), (b) images where the return photo disagrees with the pickup photo, and (c) a 10% random sample so the data doesn't drift toward only hard cases. Retrain when 1,000 new labels arrive.

Split strategy: split by car (vehicle ID), so photos of the same car never appear in both train and test, and keep the test set's mix of branches and seasons close to production. Keep a golden test set of about 1,000 carefully reviewed images that changes rarely and is versioned.

Three slices to track: small scratches (under 5 cm), dark paint colours, and photos taken in garage or night lighting.
"""
