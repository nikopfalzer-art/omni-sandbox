import torch

from torchvision import datasets
from torchvision import transforms

from model import EyesCNN
from labels import LABELS


device = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else "cpu"
)

model = EyesCNN().to(device)

model.load_state_dict(
    torch.load(
        "organs/eyes/eyes.pt",
        map_location=device
    )
)

model.eval()


transform = transforms.ToTensor()

dataset = datasets.EMNIST(
    root="datasets",
    split="byclass",
    train=False,
    download=False,
    transform=transform
)


import random

index = random.randint(
    0,
    len(dataset) - 1
)

image, actual = dataset[index]

with torch.no_grad():

    output = model(
        image.unsqueeze(0).to(device)
    )

    probs = torch.softmax(
        output,
        dim=1
    )

    confidence, prediction = (
        probs.max(dim=1)
    )

actual_symbol = LABELS[actual]
predicted_symbol = LABELS[
    prediction.item()
]

observation = {
    "symbol": predicted_symbol,
    "confidence": confidence.item()
}
print(observation)

print()
print(
    f"Actual: {actual_symbol}"
)

print(
    f"Predicted: {predicted_symbol}"
)

print(
    f"Confidence: "
    f"{confidence.item():.4f}"
)