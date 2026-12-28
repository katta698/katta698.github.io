"""Use the same archive controls as a reader, including the date picker."""
from playwright.sync_api import expect


def panel(page, name):
    trigger = page.locator('#river .rock', has_text=name)
    if trigger.get_attribute('aria-expanded') != 'true':
        trigger.click(timeout=30000)
    return page.locator('#river-panel')


def topic(page, value):
    options = page.locator('#f-topic option').evaluate_all('os => os.map(o => o.value)')
    panel(page, 'Topics').locator('.wide').nth(options.index(value)).click(timeout=30000)
    expect(page.locator('#f-topic')).to_have_value(value)


def year(page, value):
    picker = panel(page, 'Date')
    years = page.locator('#f-year option').evaluate_all('os => os.map(o => o.value)')
    for _ in years:
        heading = picker.locator('.year button').nth(1)
        current = heading.inner_text()
        if value == current:
            heading.click()
            expect(page.locator('#f-year')).to_have_value(value)
            return
        direction = 'Previous year' if value < current else 'Next year'
        picker.get_by_label(direction).click(timeout=30000)
    raise AssertionError(f'Year {value} unavailable')


def oldest(page):
    panel(page, 'Sort').get_by_text('Oldest first', exact=True).click(timeout=30000)
