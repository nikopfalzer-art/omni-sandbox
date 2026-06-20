from organs.eyes.observe import Eyes
from organs.eyes.memory import VisualMemory

eyes = Eyes()
memory = VisualMemory()

for _ in range(5):

    observation = eyes.observe()

    memory.remember(
        observation["predicted"],
        observation["confidence"]
    )

    print(observation)