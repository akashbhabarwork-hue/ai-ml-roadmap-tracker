"""Back-of-the-envelope sizing for state-wide toll plate recognition

Approach:
Every number is computed from the assumptions at the top, so you can change one and rerun. The assumptions are deliberately round; say them out loud in an interview and invite the interviewer to correct them.
Reading the result: peak load is about 160 vehicles a second, which is about 480 images a second at 3 images per vehicle. At 300 images a second per GPU that needs 2 GPUs at the bare minimum; with 50% headroom for spikes and one spare per zone for failover, plan for 4. Keeping only plate crops (2 per vehicle, about 15 KB each) is around 200 GB a day, roughly 19 TB for 90 days of retention, which is cheap compared with keeping full frames (about 15× more).
The 300 ms budget leaves a 50 ms buffer after five stages. If a stage can't fit, change the design: for example run detection on an edge box in the lane, so only crops cross the network and the upload stage shrinks.

Expected output:
peak vehicles/s: 160
peak images/s:   480
GPUs: 2 minimum, 4 planned (1.5x headroom + 1 spare)
vehicles/day:    6.9 million
storage, crops only: 207 GB/day, 18.7 TB for 90 days
storage, full frames instead: 3110 GB/day (15x more)
  capture and upload            60 ms
  pre-processing                20 ms
  plate detection               60 ms
  OCR                           60 ms
  rules, database, response     50 ms
  buffer                        50 ms  (total 300 ms)
"""
LANES = 960                        # 120 toll plazas x 8 lanes on average
PEAK_VEHICLES_PER_LANE_HOUR = 600  # one vehicle every 6 s at rush hour
AVG_VEHICLES_PER_LANE_HOUR = 300   # averaged over the whole day
IMAGES_PER_VEHICLE = 3             # front, rear, one retry
CROPS_KEPT_PER_VEHICLE = 2
CROP_KB = 15
FULL_FRAME_KB = 150                # for comparison only
RETENTION_DAYS = 90
GPU_IMAGES_PER_SEC = 300
HEADROOM = 1.5
SPARE_GPUS = 1                     # one spare per zone for failover
ZONES = 1
LATENCY_BUDGET_MS = {
    "capture and upload": 60,
    "pre-processing": 20,
    "plate detection": 60,
    "OCR": 60,
    "rules, database, response": 50,
}
TOTAL_BUDGET_MS = 300

peak_vps = LANES * PEAK_VEHICLES_PER_LANE_HOUR / 3600
peak_ips = peak_vps * IMAGES_PER_VEHICLE
gpus_min = -(-peak_ips // GPU_IMAGES_PER_SEC)
gpus_plan = int(-(-peak_ips * HEADROOM // GPU_IMAGES_PER_SEC)) + SPARE_GPUS * ZONES
vehicles_per_day = LANES * AVG_VEHICLES_PER_LANE_HOUR * 24
crops_gb_day = vehicles_per_day * CROPS_KEPT_PER_VEHICLE * CROP_KB / 1e6
frames_gb_day = vehicles_per_day * IMAGES_PER_VEHICLE * FULL_FRAME_KB / 1e6

print(f"peak vehicles/s: {peak_vps:.0f}")
print(f"peak images/s:   {peak_ips:.0f}")
print(f"GPUs: {gpus_min:.0f} minimum, {gpus_plan} planned ({HEADROOM}x headroom + {SPARE_GPUS * ZONES} spare)")
print(f"vehicles/day:    {vehicles_per_day / 1e6:.1f} million")
print(f"storage, crops only: {crops_gb_day:.0f} GB/day, {crops_gb_day * RETENTION_DAYS / 1000:.1f} TB for {RETENTION_DAYS} days")
print(f"storage, full frames instead: {frames_gb_day:.0f} GB/day ({frames_gb_day / crops_gb_day:.0f}x more)")
used = sum(LATENCY_BUDGET_MS.values())
for stage, ms in LATENCY_BUDGET_MS.items():
    print(f"  {stage:<28}{ms:>4} ms")
print(f"  {'buffer':<28}{TOTAL_BUDGET_MS - used:>4} ms  (total {TOTAL_BUDGET_MS} ms)")
