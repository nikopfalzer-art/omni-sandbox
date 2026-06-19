class Memory:

    def __init__(self):

        self.events = []

    def remember(
        self,
        event
    ):

        self.events.append(
            event
        )

    def recent(self):

        return self.events
