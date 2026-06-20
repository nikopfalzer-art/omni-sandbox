from pathlib import Path

from PIL import Image
from PIL import ImageOps
import torch
from torchvision import transforms
import numpy as np

from model import EyesCNN


def segment_word(image_path, debug=False):

    image = (
        Image.open(image_path)
        .convert("L")
    )

    pixels = np.array(image)

    ink_columns = []

    width = pixels.shape[1]

    for x in range(width):

        column = pixels[:, x]

        has_ink = (
            column < 200
        ).any()

        ink_columns.append(
            has_ink
        )

    regions = []

    in_region = False
    start = None

    for x, has_ink in enumerate(
        ink_columns
    ):

        if has_ink and not in_region:

            start = x
            in_region = True

        elif (
            not has_ink
            and in_region
        ):

            regions.append(
                (
                    start,
                    x
                )
            )

            in_region = False

    if in_region:

        regions.append(
            (
                start,
                width
            )
        )

    chars = []

    for i, (
        left,
        right
    ) in enumerate(regions):

        if (right - left) < 2:

            continue

        if debug:
            print(
                f"region {i}: "
                f"width={right-left}"
            )

        char = image.crop(
            (
                left,
                0,
                right,
                image.height
            )
        )

        chars.append(char)

        char.save(
            f"raw_{i}.png"
        )

        char.save(
            f"char_{i}.png"
        )

        if debug:
            print(
                f"saved char_{i}.png "
                f"({left}, {right})"
            )

    return chars


device = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else "cpu"
)

# Global default model (loaded on import)
_default_model = EyesCNN().to(device)

_default_model.load_state_dict(
    torch.load(
        "organs/eyes/models/digital_text/weights.pt",
        map_location=device
    )
)

_default_model.eval()

# Load class labels from file
_default_classes = (
    Path(
        "organs/eyes/models/digital_text/classes.txt"
    )
    .read_text()
    .splitlines()
)

transform = transforms.ToTensor()


def load_model(model_path=None):
    """
    Load a model from path.
    If None, returns default model.
    
    Returns (model, classes)
    """
    if model_path is None:
        return _default_model, _default_classes

    model = EyesCNN().to(device)
    model.load_state_dict(
        torch.load(
            model_path,
            map_location=device
        )
    )
    model.eval()

    # Try to load classes from same dir
    classes_path = Path(model_path).parent / "classes.txt"
    if classes_path.exists():
        classes = (
            classes_path
            .read_text()
            .splitlines()
        )
    else:
        classes = _default_classes

    return model, classes


def predict_char(
    char,
    model=None,
    classes=None
):
    """Predict character from image.
    If model is None, uses default model."""
    
    if model is None:
        model = _default_model
    if classes is None:
        classes = _default_classes

    char = ImageOps.expand(
        char,
        border=10,
        fill=255
    )

    char = ImageOps.pad(
        char,
        (28, 28),
        color=255
    )

    tensor = transform(
        char
    ).unsqueeze(0).to(device)

    with torch.no_grad():

        output = model(
            tensor
        )

        prediction = (
            output.argmax(dim=1)
            .item()
        )

    return classes[
        prediction
    ]


def read_word(
    image_path,
    debug=False,
    model_path=None
):
    """
    Read word from image.
    
    Args:
        image_path: Path to image file
        debug: Print debug info
        model_path: Optional path to custom model
        
    Returns:
        Recognized word string
    """
    chars = segment_word(
        image_path,
        debug=debug
    )

    # Load model if custom path provided
    if model_path is not None:
        model, classes = load_model(
            model_path
        )
    else:
        model = None
        classes = None

    word = ""

    for char in chars:
        symbol = predict_char(
            char,
            model=model,
            classes=classes
        )
        word += symbol

    return word
