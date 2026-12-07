"""Execute every ```python block of docs/reading-guide/80-library-api.md in order."""

import pathlib
import re
import warnings

warnings.filterwarnings("ignore")

DOC = pathlib.Path(__file__).parents[1] / "docs" / "reading-guide" / "80-library-api.md"


def test_api_doc_examples_run():
    blocks = re.findall(r"```python\n(.*?)```", DOC.read_text(), re.S)
    assert len(blocks) >= 6
    ns: dict = {}
    for b in blocks:
        exec(compile(b, str(DOC), "exec"), ns)  # noqa: S102 - our own documentation
    assert ns["fc"].events and "## Placements" in ns["text"] and ns["lines"]
