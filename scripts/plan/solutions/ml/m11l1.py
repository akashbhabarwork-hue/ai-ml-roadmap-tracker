"""Design: recommending accessories to car owners in a dealership app

Approach:
Clarifying questions (assumed answers): Who sees it? Car owners in the app, about 500,000 monthly users. Where? Home screen carousel, a "for your car" page and after a service booking. Catalogue size? About 20,000 accessories, a few hundred new each month. What do we optimise? Purchases and revenue, without hurting trust (no irrelevant or incompatible items). Signals? Views, add-to-cart, purchases, service history, car model and age, location. Latency? Under 200 ms for the carousel.

Metrics: offline recall@50 for candidate generation, NDCG@10 for ranking, measured on the next week's purchases; online purchase rate per session, revenue per user, add-to-cart rate and click-through; guardrails: share of incompatible items shown (target zero), return rate, app uninstalls, latency p95.

Architecture with item counts:
1. Candidate generation (20,000 → about 500): a compatibility filter first (only items that fit the owner's make, model and year), then a union of sources: a two-tower model (user tower: car, history, recent views; item tower: category, text, image embedding) with approximate nearest neighbour search, "bought together" co-purchase lists, seasonal and popular-in-your-city items, and items related to the last service (new tyres → wheel locks).
2. Ranking (500 → 50): gradient-boosted trees or a small neural ranker predicting purchase probability, using user features, item features, cross features (price vs past spend, car age vs item type) and context (time since last service, season).
3. Re-ranking (50 → 10 shown): remove owned or recently bought items, enforce category diversity, apply business rules (stock, promotions, margin floor) and keep a small exploration slot.

Cold start: new users get items driven only by their car (the most popular compatible accessories for that model and year, plus an onboarding question "what do you use your car for?"); new items use content embeddings (text, image, category, price) in the item tower so they can be retrieved on day one, plus a small exploration budget in the re-ranker until they have interactions.

Position bias: log the position of every impression; train the ranker with position as a feature during training and set it to a fixed value at serving, or weight examples by inverse propensity estimated from a small randomised slot; evaluate new rankers with interleaving.

Diagram:
```
user + car ──► compatibility filter ──► candidate sources ─────────► ranker ──► re-ranker ──► 10 items
               (catalogue 20k)          two-tower ANN | co-purchase   (500→50)   (rules,
                                        | popular | service-related             diversity,
                                        (→ ~500)                                exploration)
events (views, carts, purchases, position) ──► logs ──► daily training ──► model registry
```
"""
