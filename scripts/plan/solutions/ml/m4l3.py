"""Patchify an image for a Vision Transformer

Approach:
A ViT turns a 224×224 image into a sequence of 16×16 patches: (224/16)² = 196 patches, each flattened to 3·16·16 = 768 numbers, so the image becomes a (196, 768) "sentence". Two equivalent ways: `reshape` + `permute` (split height and width into grid × patch, move the grid axes first), or `unfold` twice. The check compares patch number 17 (row 1, column 3 of the 14×14 grid) with a manual slice of the image.
The second part, running the pretrained `google/vit-base-patch16-224` on car photos, needs a Hugging Face download, so it's behind `RUN_VIT = False` and wasn't run here. When you run it, expect ImageNet labels like "sports car", "convertible", "car wheel" or "grille"; ImageNet has no "number plate" class, which is a good reminder of what a pretrained label set can and can't tell you.

Expected output:
patches shape: (196, 768)
patch 17 (row 1, col 3) matches manual slice: True
unfold version identical: True
"""
import torch

PATCH = 16
IMAGE_SIZE = 224
SEED = 0
RUN_VIT = False  # needs `pip install transformers pillow` and a Hugging Face download
CAR_PHOTOS = ["car1.jpg", "car2.jpg", "car3.jpg"]


def patchify(img: torch.Tensor, patch: int = PATCH) -> torch.Tensor:
    """(C, H, W) -> (num_patches, C * patch * patch), patches in row-major order."""
    c, h, w = img.shape
    assert h % patch == 0 and w % patch == 0
    x = img.reshape(c, h // patch, patch, w // patch, patch)  # C, gh, p, gw, p
    x = x.permute(1, 3, 0, 2, 4)                              # gh, gw, C, p, p
    return x.reshape(-1, c * patch * patch)


def patchify_unfold(img: torch.Tensor, patch: int = PATCH) -> torch.Tensor:
    c = img.shape[0]
    x = img.unfold(1, patch, patch).unfold(2, patch, patch)  # C, gh, gw, p, p
    return x.permute(1, 2, 0, 3, 4).reshape(-1, c * patch * patch)


torch.manual_seed(SEED)
img = torch.randn(3, IMAGE_SIZE, IMAGE_SIZE)
patches = patchify(img)
print("patches shape:", tuple(patches.shape))
grid = IMAGE_SIZE // PATCH
idx = 17
row, col = divmod(idx, grid)
manual = img[:, row * PATCH:(row + 1) * PATCH, col * PATCH:(col + 1) * PATCH].reshape(-1)
print(f"patch {idx} (row {row}, col {col}) matches manual slice:", torch.equal(patches[idx], manual))
print("unfold version identical:", torch.equal(patches, patchify_unfold(img)))

if RUN_VIT:
    from transformers import pipeline
    classify = pipeline("image-classification", model="google/vit-base-patch16-224")
    for path in CAR_PHOTOS:
        top = classify(path, top_k=3)
        print(path, [(p["label"], round(p["score"], 3)) for p in top])
