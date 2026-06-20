from pathlib import Path
import sys

import torch

from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets
from torchvision import transforms

from model import EyesCNN


# Parse command line arguments
output_name = "weights.pt"
if len(sys.argv) > 1:
    output_name = sys.argv[1]

device = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else "cpu"
)

dataset = datasets.ImageFolder(
    "datasets/digital_text",
    transform=transforms.Compose(
        [
            transforms.Grayscale(),
            transforms.Resize(
                (28, 28)
            ),
            transforms.ToTensor()
        ]
    )
)

loader = DataLoader(
    dataset,
    batch_size=64,
    shuffle=True
)

model = EyesCNN().to(device)

loss_fn = nn.CrossEntropyLoss()

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.001
)

print(
    "Device:",
    device
)

print(
    "Samples:",
    len(dataset)
)

print(
    "Classes:",
    len(dataset.classes)
)

for epoch in range(40):

    running_loss = 0.0

    for images, labels in loader:

        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()

        outputs = model(images)

        loss = loss_fn(
            outputs,
            labels
        )

        loss.backward()

        optimizer.step()

        running_loss += (
            loss.item()
        )

    print(
        f"Epoch {epoch+1}: "
        f"loss={running_loss/len(loader):.4f}"
    )

output_dir = Path(
    "organs/eyes/models/digital_text"
)

output_dir.mkdir(
    parents=True,
    exist_ok=True
)

torch.save(
    model.state_dict(),
    output_dir / output_name
)

(
    output_dir
    / "classes.txt"
).write_text(
    "\n".join(
        dataset.classes
    )
)

print()
print(
    f"Saved digital_text eye "
    f"to {output_name}."
)