"""Independent closed-form reference; no calls to either simulation loop."""
from decimal import Decimal, localcontext


class Oracle:
    def __init__(self, height, gravity, restitution):
        self.h, self.g, self.e = map(lambda x: Decimal(str(x)), (height, gravity, restitution))

    def hit(self, index):
        if index < 1 or (self.e == 0 and index > 1):
            raise ValueError("the requested physical impact does not exist")
        with localcontext() as ctx:
            ctx.prec = 60
            drop = (2 * self.h / self.g).sqrt()
            if self.e == 1:
                time = (2 * index - 1) * drop
            elif index == 1:
                time = drop
            else:
                time = drop * (1 + 2 * self.e * (1 - self.e ** (index - 1)) / (1 - self.e))
            energy = self.g * self.h * self.e ** (2 * index)
            return float(time), float(energy)

    def apex_height(self, index):
        """Height in metres for the physical rebound after this ordinal hit."""
        if index < 1 or self.e == 0:
            return None
        with localcontext() as ctx:
            ctx.prec = 60
            return self.h * self.e ** (2 * index)

    def rest(self):
        if self.e == 1:
            return None
        with localcontext() as ctx:
            ctx.prec = 60
            return float((2 * self.h / self.g).sqrt() * (1 + self.e) / (1 - self.e))
