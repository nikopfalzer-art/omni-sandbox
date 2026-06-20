from torchvision import datasets


def build_labels():

    dataset = datasets.EMNIST(
        root="datasets",
        split="byclass",
        train=True,
        download=False
    )

    return dataset.classes


LABELS = build_labels()