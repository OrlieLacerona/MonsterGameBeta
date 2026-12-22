class ExperienceSystem:
    def __init__(self) -> None:
        self.level = 1
        self.exp = 0
        self.exp_to_next = 55

    def set_preview_level(self, level: int = 20) -> None:
        self.level = level
        self.exp = 0
        self.exp_to_next = int(55 * (1.15 ** (self.level - 1)))

    def add_exp(self, amount: int) -> bool:
        self.exp += amount
        leveled_up = False
        while self.exp >= self.exp_to_next:
            self.exp -= self.exp_to_next
            self.level += 1
            self.exp_to_next = int(55 * (1.15 ** (self.level - 1)))
            leveled_up = True
        return leveled_up
