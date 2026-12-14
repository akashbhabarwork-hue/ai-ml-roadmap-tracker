"""Minimal DDP training on CPU with the gloo backend

Approach:
Run with `torchrun --nproc_per_node=2 m10l1.py`, or just `python m10l1.py`, which starts 2 processes itself with `torch.multiprocessing.spawn`. On CPU it uses the gloo backend; on GPUs change `BACKEND` to "nccl" and move the model and batches to `cuda:rank`.
What each piece does:
- `DistributedSampler` gives each rank a different, non-overlapping shard of the data, and `sampler.set_epoch(epoch)` reshuffles differently each epoch (forgetting it means every epoch sees the same order).
- `DistributedDataParallel` all-reduces (averages) gradients during `backward()`, so after each step every rank holds identical weights.
- Only rank 0 saves the checkpoint, and `dist.barrier()` keeps the others from racing ahead. Save `model.module.state_dict()` (without the DDP wrapper) so it loads into a plain model.
- At the end each rank hashes its weights and the hashes are gathered: "identical on all ranks: True" confirms the replicas never diverged.
Random 32×32 images stand in for CIFAR-10 because this machine can't download it; with torchvision use `datasets.CIFAR10(root, train=True, download=True, transform=ToTensor())` instead of `TensorDataset`.
Batch size and learning rate: each rank uses `BATCH_PER_RANK`, so the effective batch is `BATCH_PER_RANK × world_size` (32 × 2 = 64 here). Doubling the GPUs doubles the effective batch and halves the steps per epoch. The usual starting point is the linear scaling rule (multiply the learning rate by the same factor) with a few hundred steps of warm-up; for very large batches, optimizers like LARS or LAMB, or square-root scaling, behave better.

Expected output:
world size 2, batch per rank 32, effective batch 64, lr 0.02
epoch 0: 16 steps per rank, checkpoint saved by rank 0
epoch 1: 16 steps per rank, checkpoint saved by rank 0
weights identical on all ranks: True
"""
import hashlib
import os
import tempfile

import torch
import torch.distributed as dist
import torch.multiprocessing as mp
import torch.nn as nn
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.utils.data import DataLoader, TensorDataset
from torch.utils.data.distributed import DistributedSampler

WORLD_SIZE = 2
BACKEND = "gloo"            # "nccl" on GPUs
EPOCHS = 2
BATCH_PER_RANK = 32
BASE_LR = 0.01              # tuned for one process
N_SAMPLES = 1024
SEED = 0
CHECKPOINT_DIR = os.path.join(tempfile.gettempdir(), "ddp_demo")


def make_model():
    return nn.Sequential(nn.Conv2d(3, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                         nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool2d(1),
                         nn.Flatten(), nn.Linear(32, 10))


def run(rank, world_size):
    os.environ.setdefault("MASTER_ADDR", "127.0.0.1")
    os.environ.setdefault("MASTER_PORT", "29512")
    dist.init_process_group(BACKEND, rank=rank, world_size=world_size)
    torch.manual_seed(SEED)                                  # same initial weights on every rank
    torch.set_num_threads(1)
    gen = torch.Generator().manual_seed(SEED)                # same synthetic dataset on every rank
    data = TensorDataset(torch.randn(N_SAMPLES, 3, 32, 32, generator=gen), torch.randint(0, 10, (N_SAMPLES,), generator=gen))
    sampler = DistributedSampler(data, num_replicas=world_size, rank=rank, shuffle=True, seed=SEED)
    loader = DataLoader(data, batch_size=BATCH_PER_RANK, sampler=sampler)

    model = DDP(make_model())
    lr = BASE_LR * world_size                                # linear scaling rule
    opt = torch.optim.SGD(model.parameters(), lr=lr, momentum=0.9)
    if rank == 0:
        os.makedirs(CHECKPOINT_DIR, exist_ok=True)
        print(f"world size {world_size}, batch per rank {BATCH_PER_RANK}, effective batch {BATCH_PER_RANK * world_size}, lr {lr}")

    for epoch in range(EPOCHS):
        sampler.set_epoch(epoch)
        for x, y in loader:
            opt.zero_grad()
            nn.functional.cross_entropy(model(x), y).backward()   # gradients are averaged across ranks here
            opt.step()
        if rank == 0:
            path = os.path.join(CHECKPOINT_DIR, f"epoch{epoch}.pt")
            torch.save({"epoch": epoch, "model": model.module.state_dict(), "opt": opt.state_dict()}, path)
            print(f"epoch {epoch}: {len(loader)} steps per rank, checkpoint saved by rank 0")
        dist.barrier()

    digest = hashlib.sha256(b"".join(p.detach().numpy().tobytes() for p in model.module.parameters())).hexdigest()
    hashes = [None] * world_size
    dist.all_gather_object(hashes, digest)
    if rank == 0:
        print("weights identical on all ranks:", len(set(hashes)) == 1)
    dist.destroy_process_group()


if __name__ == "__main__":
    if "RANK" in os.environ:                                 # started by torchrun
        run(int(os.environ["RANK"]), int(os.environ["WORLD_SIZE"]))
    else:
        mp.spawn(run, args=(WORLD_SIZE,), nprocs=WORLD_SIZE, join=True)
