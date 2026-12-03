class Context:
    """
    Define the interface of interest to clients.
    Maintain a reference to a Strategy object.
    """
    def __init__(self, strategy):
        self._strategy = strategy

    def set_strategy(self, strategy):
        self._strategy = strategy

    def context_interface(self):
        self._strategy.algorithm_interface()


class Strategy:
    """
    Declare an interface common to all supported algorithms.
    """
    def algorithm_interface(self):
        pass


class ConcreteStrategyA(Strategy):
    def algorithm_interface(self):
        print("Executing algorithm using ConcreteStrategyA")


class ConcreteStrategyB(Strategy):
    def algorithm_interface(self):
        print("Executing algorithm using ConcreteStrategyB")


def main():
    concrete_strategy_a = ConcreteStrategyA()
    context = Context(concrete_strategy_a)
    context.context_interface()

    concrete_strategy_b = ConcreteStrategyB()
    context.set_strategy(concrete_strategy_b)
    context.context_interface()


if __name__ == "__main__":
    main()