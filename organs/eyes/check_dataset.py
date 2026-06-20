from torchvision import datasets

dataset = datasets.EMNIST(
    root="datasets",
    split="byclass",
    train=True,
    download=False
)

print(
    "Samples:",
    len(dataset)
)

image, label = dataset[0]

print(
    "Size:",
    image.size
)

print(
    "Label:",
    label
)