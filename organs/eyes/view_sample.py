from torchvision import datasets
from PIL import Image
import matplotlib.pyplot as plt

dataset = datasets.EMNIST(
    root="datasets",
    split="byclass",
    train=True,
    download=False
)

for i in range(10):

    image, label = dataset[i]
    image = image.transpose(Image.TRANSPOSE)

    plt.figure()

    plt.imshow(
        image,
        cmap="gray"
    )

    plt.title(
        f"Label={label}"
    )

    plt.savefig(
        f"sample_{i}.png"
    )

    plt.close()

    print(
        f"sample_{i}.png -> {label}"
    )