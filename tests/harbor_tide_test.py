"""Activity over time on the Harbor Activity page: voyage sparks, story pin lines, and the page wiring."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import harbor_activity  # noqa: E402
import harbor_activity_text  # noqa: E402
import strings  # noqa: E402

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")


def test_spark_keeps_short_curves_and_thins_long_ones_to_the_last_point():
    assert harbor_activity._spark([3, 4]) == [3, 4]
    thin = harbor_activity._spark(list(range(100)))
    assert len(thin) == 24 and thin[0] == 0 and thin[-1] == 99
    assert thin == sorted(thin)


def test_every_pin_has_a_house_line_and_a_clean_one_without_figures():
    for family in (False, True):
        lines = harbor_activity._pins(family)
        assert set(lines) == set(harbor_activity_text.PINS)
        for line in lines.values():
            assert line and not re.search(r"\d", line)
    assert harbor_activity._pins(False) != harbor_activity._pins(True)
    for kind in harbor_activity_text.PINS:
        assert strings.EN["ha.pin." + kind] == harbor_activity_text.EN["ha.pin." + kind]
        assert strings.FAMILY["ha.pin." + kind] == harbor_activity_text.FAMILY["ha.pin." + kind]


def test_page_loads_the_tide_before_the_page_script_and_keeps_colours_in_the_theme():
    with open(os.path.join(WEB, "harbor-activity.html"), encoding="utf-8") as page:
        html = page.read()
    assert html.index("/harbor-tide.js") < html.index("/harbor-activity.js")
    assert "/harbor-tide.css" in html and 'id="tide-replay"' in html and 'id="tide-view"' in html and 'data-metric="c"' in html
    with open(os.path.join(WEB, "harbor-tide.js"), encoding="utf-8") as script:
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", script.read())
    with open(os.path.join(WEB, "harbor-tide.css"), encoding="utf-8") as sheet:
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", sheet.read())
