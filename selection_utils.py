import re
from typing import List


class FlexibleSelection:
    """Parses single, list, range, mixed-range, and all-option CLI selections."""

    ALL_TOKENS = {"all", "a", "*"}

    @classmethod
    def parse(cls, raw_value: str, option_count: int, all_option: int = None) -> List[int]:
        if option_count < 1:
            return []

        raw = str(raw_value or "").strip().lower()
        if not raw:
            raise ValueError("Enter at least one option.")

        if raw in cls.ALL_TOKENS:
            return list(range(option_count))

        normalized = raw.replace("–", "-").replace("—", "-")
        normalized = re.sub(r"\s*-\s*", "-", normalized)
        parts = [part for part in re.split(r"[\s,;]+", normalized) if part]
        selected = []

        for part in parts:
            if part in cls.ALL_TOKENS:
                return list(range(option_count))

            if re.fullmatch(r"\d+", part):
                values = [int(part)]
            else:
                match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", part)
                if not match:
                    raise ValueError(
                        f"'{part}' is invalid. Use 2, 1-4, 1,3,5, 1-3,6, or all."
                    )
                start, end = int(match.group(1)), int(match.group(2))
                step = 1 if start <= end else -1
                values = list(range(start, end + step, step))

            for value in values:
                if all_option is not None and value == all_option:
                    return list(range(option_count))
                if value < 1 or value > option_count:
                    raise ValueError(
                        f"Option {value} is outside the allowed range 1-{option_count}."
                    )
                index = value - 1
                if index not in selected:
                    selected.append(index)

        if not selected:
            raise ValueError("No valid options were selected.")
        return selected
