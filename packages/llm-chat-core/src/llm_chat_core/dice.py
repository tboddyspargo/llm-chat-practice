import random
from typing import Any


def roll_dice(num_dice: int = 1, num_sides: int = 6) -> dict[str, Any]:
    """Roll one or more dice with specified number of sides.

    Args:
        num_dice: Number of dice to roll (1-20)
        num_sides: Number of sides on each die (2-100)

    Returns:
        Dictionary with roll results and statistics
    """
    # Validate inputs
    num_dice = max(1, min(20, int(num_dice)))
    num_sides = max(2, min(100, int(num_sides)))

    # Roll the dice
    rolls = [random.randint(1, num_sides) for _ in range(num_dice)]

    return {
        "rolls": rolls,
        "total": sum(rolls),
        "num_dice": num_dice,
        "num_sides": num_sides,
        "min_possible": num_dice,
        "max_possible": num_dice * num_sides,
        "average": sum(rolls) / len(rolls) if rolls else 0,
    }
