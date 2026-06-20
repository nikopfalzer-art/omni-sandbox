import random
import torch

from torchvision import datasets
from torchvision import transforms

from .model import EyesCNN
from .labels import LABELS


class Eyes:

    def __init__(self):

        self.device = torch.device(
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        )

        self.model = EyesCNN().to(
            self.device
        )

        self.model.load_state_dict(
            torch.load(
                "organs/eyes/eyes.pt",
                map_location=self.device
            )
        )

        self.model.eval()

        self.dataset = datasets.EMNIST(
            root="datasets",
            split="byclass",
            train=False,
            download=False,
            transform=transforms.ToTensor()
        )

    def observe(self):

        index = random.randint(
            0,
            len(self.dataset) - 1
        )

        image, actual = (
            self.dataset[index]
        )

        with torch.no_grad():

            output = self.model(
                image.unsqueeze(0).to(
                    self.device
                )
            )

            probs = torch.softmax(
                output,
                dim=1
            )

            confidence, prediction = (
                probs.max(dim=1)
            )

        return {
            "predicted":
                LABELS[
                    prediction.item()
                ],
            "confidence":
                float(
                    confidence.item()
                )
        }