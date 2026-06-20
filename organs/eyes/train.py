import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from model import EyesCNN

BATCH_SIZE = 128
EPOCHS = 3

device = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else "cpu"
)

print("Device:", device)

transform = transforms.ToTensor()
dataset = datasets.EMNIST(
    root="datasets",
    split="byclass",
    train=True,
    download=False,
    transform=transform
)

loader = DataLoader(
    dataset,
    batch_size=BATCH_SIZE,
    shuffle=True
)

print(
    "Samples:",
    len(dataset)
)
print(
    "Batches:",
    len(loader)
)

model = EyesCNN().to(device)
loss_fn = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.001
)

for epoch in range(EPOCHS):
    model.train()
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
        running_loss += loss.item()
    avg_loss = (
        running_loss
        / len(loader)
    )
    print(
        f"Epoch {epoch+1}: "
        f"loss={avg_loss:.4f}"
    )

torch.save(
    model.state_dict(),
    "organs/eyes/eyes.pt"
)
print(
    "Saved organs/eyes/eyes.pt"
)
