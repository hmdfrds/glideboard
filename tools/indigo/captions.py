"""Compare native readings with literal captions on the same host and font."""

from check_art_svg import PALETTE
from check_print_view import close, rgb
from check_questions import reject

from .pixels import pixels
from .readings import EN, GREY, INKS, MS, edition, prepared, replace


def _caption(tile, width, theme):
    # The teal setting follows the question and precedes the caption. Work
    # back from the measured paper edge, allowing both texts to wrap.
    teal = rgb(PALETTE[theme]["teal"])
    ink = rgb(PALETTE[theme]["ink"])
    mask = set()
    for y in reversed(range(int(tile.top) - 1)):
        for x in range(width):
            colour = tile.pixel(x, y)
            if close(colour, teal, 16):
                assert len(mask) > 100, "missing caption ink"
                return mask
            if close(colour, ink, 40):
                mask.add((x, y))
    raise AssertionError("missing setting above caption")


def _match(rows, literal):
    assert rows == literal, "native caption differs from literal reading"


def check_captions(run, data, width, theme, english, malay, grey):
    def literal(caption, inks, value):
        # Change only the words. Even the false reading must still show
        # the question, seam and scale for the original 42 cm setting.
        source = edition(data, prepared(caption, value), inks)
        image = run.capture(source, "--question", "reach", "change", width=width, height=1600, theme=theme)
        return pixels(image, width, 42, inks)

    masks, references = [], []
    for tile, caption, inks in ((english, EN, INKS), (malay, MS, INKS), (grey, MS, GREY)):
        reference = literal(caption, inks, 42)
        _match(tile.rows, reference.rows)
        references.append(reference.rows)
        mask = _caption(tile, width, theme)
        masks.append(mask)

        # A common truncation could pass the literal comparison. Changing
        # just the last digit must change ink in the last line of text.
        wrong = literal(caption, inks, 47)
        end = int(tile.top) - 1
        assert wrong.top == tile.top and wrong.rows[end:] == tile.rows[end:], "moved drawing"
        other = _caption(wrong, width, theme)
        occupied = {y for _, y in mask | other}
        bottom = start = max(occupied)
        while start - 1 in occupied:
            start -= 1
        changed = mask ^ other
        assert len(changed) > 4 and all(y >= start for _, y in changed), "missing final measurement"
        reject("native caption differs from literal reading", _match, wrong.rows, reference.rows)

        # Erase the lower half of the last line in a copy. Keep the page
        # height, question, setting and every row of the cloth untouched.
        cut = (bottom + start) // 2
        cropped = tile.rows.copy()
        cropped[cut:end] = [tile.rows[end - 1]] * (end - cut)
        reject("native caption differs from literal reading", _match, cropped, reference.rows)

    reject("native caption differs from literal reading", _match, english.rows, references[1])
    reject("native caption differs from literal reading", _match, malay.rows, references[0])
    en, ms, neutral = masks
    assert len(en ^ ms) > min(len(en), len(ms)) // 10, "unchanged caption language"
    assert ms == neutral, "grey cloth changed the caption"


def check_endpoint(run, data, width, theme, high, tile):
    """Keep the seam at 46. Spell out the caption and the two limits independently."""
    words = replace(data, EN.encode(), prepared(EN, 46, high=high).encode())

    def literal(upper):
        source = replace(words, b"reading.low .. reading.high", f"38 cm .. {upper} cm".encode())
        image = run.capture(source, "--sample", "seam", "46", width=width, height=1600, theme=theme)
        return pixels(image, width, 46, INKS)

    _match(tile.rows, literal(high).rows)
    if high == 45:
        # Leave the new caption and the table in place. Only the classification
        # reads the old upper bound, so even a perfect caption cannot pass this.
        stale = literal(46)
        assert tile.rows != stale.rows, "missing change to the Start reading"
