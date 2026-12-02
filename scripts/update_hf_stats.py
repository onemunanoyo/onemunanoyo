"""Refresh public Hugging Face statistics in the profile README."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from huggingface_hub import HfApi

AUTHOR = "onemunanoyo"
START = "<!-- HF-STATS:START -->"
END = "<!-- HF-STATS:END -->"
README = Path(__file__).resolve().parents[1] / "README.md"
JST = timezone(timedelta(hours=9))


def count(model, field):
    value = getattr(model, field, None)
    if not isinstance(value, int) or value < 0:
        raise ValueError(f"Missing or invalid {field} for {model.id}")
    return value


def render():
    api = HfApi(endpoint="https://huggingface.co", token=False)
    models = [m for m in api.list_models(
        author=AUTHOR, token=False,
        expand=["private", "downloads", "downloadsAllTime"],
    ) if not m.private]
    if not models:
        raise RuntimeError("No public models returned; retaining existing statistics.")

    downloads = sum(count(m, "downloads") for m in models)
    all_time = [getattr(m, "downloads_all_time", None) for m in models]
    summary = f"**{len(models):,}** public models"
    if all(isinstance(v, int) and v >= 0 for v in all_time):
        summary += f" · **{sum(all_time):,}** total downloads · **{downloads:,}** in the last 30 days"
    else:
        summary += f" · **{downloads:,}** downloads in the last 30 days"

    updated = datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")
    lines = [
        summary,
        "",
        f"<sub>Updated {updated}</sub>",
    ]
    return "\n".join(lines)


def main():
    original = README.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1:
        raise RuntimeError("Expected exactly one pair of HF-STATS markers.")
    before, rest = original.split(START, 1)
    if END not in rest:
        raise RuntimeError("HF-STATS markers are out of order.")
    _, after = rest.split(END, 1)
    # Fetch and validate all data before replacing the previous successful snapshot.
    updated = before + START + "\n\n" + render() + "\n\n" + END + after
    README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
