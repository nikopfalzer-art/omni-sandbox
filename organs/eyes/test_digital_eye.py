import random

import torch

from torchvision import datasets
from torchvision import transforms

from model import EyesCNN


device = torch.device(
    "cpu"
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

classes = dataset.classes

model = EyesCNN()

model.load_state_dict(
    torch.load(
        "organs/eyes/models/digital_text/weights.pt",
        map_location=device
    )
)

model.eval()

for _ in range(10):

    index = random.randint(
        0,
        len(dataset) - 1
    )

    image, actual = dataset[
        index
    ]

    with torch.no_grad():

        output = model(
            image.unsqueeze(0)
        )

        predicted = (
            output.argmax(
                dim=1
            )
            .item()
        )

    print(
        "Actual:",
        classes[actual],
        "|",
        "Predicted:",
        classes[predicted]
    )