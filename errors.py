import re
from dataclasses import dataclass
from typing import Optional


class Color:
    RED = "\033[91m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"
    GRAY = "\033[90m"

    @staticmethod
    def disable():
        Color.RED = Color.YELLOW = Color.CYAN = ""
        Color.BOLD = Color.RESET = Color.GRAY = ""


@dataclass
class CompileError:
    message: str
    line: Optional[int] = None
    column: Optional[int] = None
    source_line: Optional[str] = None
    file: str = "<input>"

    def format(self, show_source: bool = True) -> str:
        location = self.file
        if self.line is not None:
            location += f":{self.line}"
            if self.column is not None:
                location += f":{self.column}"

        out = (
            f"{Color.RED}{Color.BOLD}error{Color.RESET}"
            f"{Color.BOLD}[{location}]{Color.RESET}: {self.message}"
        )

        if show_source and self.source_line is not None and self.line is not None:
            line_num = str(self.line)
            gutter = " " * len(line_num)
            out += f"\n{Color.CYAN}{gutter} |{Color.RESET}"
            out += f"\n{Color.CYAN}{line_num} |{Color.RESET} {self.source_line.rstrip()}"
            if self.column is not None:
                caret_pad = " " * max(0, self.column - 1)
                out += f"\n{Color.CYAN}{gutter} |{Color.RESET} {caret_pad}{Color.RED}^{Color.RESET}"
        return out


def get_source_line(source: str, line_no: int) -> Optional[str]:
    lines = source.splitlines()
    if 1 <= line_no <= len(lines):
        return lines[line_no - 1]
    return None


def extract_line_from_message(message: str) -> Optional[int]:
    m = re.search(r"\bline\s+(\d+)", message, flags=re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


def print_errors(errors: list[str], source: str, file_name: str = "<input>") -> None:
    if not errors:
        return

    formatted: list[CompileError] = []
    for raw in errors:
        location = re.search(
            r"\bline\s+(\d+)(?:\s*,\s*pos\s+(\d+))?",
            raw,
            flags=re.IGNORECASE,
        )
        line_no = int(location.group(1)) if location else None
        column_no = None
        if location and location.group(2) and line_no:
            absolute_pos = int(location.group(2))
            lines_with_endings = source.splitlines(keepends=True)
            line_start = sum(len(line) for line in lines_with_endings[: line_no - 1])
            column_no = max(1, absolute_pos - line_start + 1)
        source_line = get_source_line(source, line_no) if line_no else None
        formatted.append(
            CompileError(
                message=raw,
                line=line_no,
                column=column_no,
                source_line=source_line,
                file=file_name,
            )
        )

    print()
    for err in formatted:
        print(err.format())
        print()
    print(
        f"{Color.RED}{Color.BOLD}error{Color.RESET}: could not compile `{file_name}` "
        f"due to {len(formatted)} previous error{'s' if len(formatted) != 1 else ''}"
    )
