import torch

from model import EyesCNN

model = EyesCNN()

x = torch.randn(
    1,
    1,
    28,
    28
)

y = model(x)

print(
    "Output shape:",
    y.shape
)