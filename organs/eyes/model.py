import torch.nn as nn


class EyesCNN(nn.Module):

    def __init__(self):

        super().__init__()

        self.net = nn.Sequential(

            nn.Conv2d(
                1,
                32,
                3,
                padding=1
            ),

            nn.ReLU(),

            nn.MaxPool2d(2),

            nn.Conv2d(
                32,
                64,
                3,
                padding=1
            ),

            nn.ReLU(),

            nn.MaxPool2d(2),

            nn.Flatten(),

            nn.Linear(
                64 * 7 * 7,
                256
            ),

            nn.ReLU(),

            nn.Linear(
                256,
                62
            )
        )

    def forward(
        self,
        x
    ):
        return self.net(x)