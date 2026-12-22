"""Run with python tests/browser.py [URL] [directory]. Requires Playwright Chromium."""
import os
import sys
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8000'
out = Path(sys.argv[2] if len(sys.argv)>2 else 'evidence')
out.mkdir(exist_ok=True,parents=True)

with sync_playwright() as p:
    opts = {}
    if os.getenv('BROWSER_PATH'):
        opts['executable_path'] = os.environ['BROWSER_PATH']
    if url.startswith('https') and os.getenv('HTTPS_PROXY'):
        opts['proxy'] = {'server': os.environ['HTTPS_PROXY']}
    browser = p.chromium.launch(**opts)
    page = browser.new_page(viewport=dict(width=1440,height=940),reduced_motion='reduce',
                            ignore_https_errors=bool(os.getenv('TEST_PROXY_TLS')))
    page.set_default_timeout(45000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    def shot(target, name):
        target.screenshot(path=str(out/(name+'.png')),animations='disabled')
    def click(name):
        page.get_by_role('button',name=name,exact=True).click()
    def wait(t):
        page.get_by_text(t,exact=False).first.wait_for()
    page.goto(url,timeout=120000)
    wait('Factory playback · solver-driven')
    page.evaluate('document.fonts.ready')
    shot(page,'planner')
    shot(page.locator('#plan'),'schedule')
    shot(page.locator('#risk'),'risk')
    click('FIFO')
    wait('Reference plan')
    click('Risk-aware')
    wait('₹30.49')
    click('Nominal MILP')
    wait('9.7% below FIFO')
    print('PASS six-job schedules, costs and uncertainty')
    page.get_by_text('Disruption Lab',exact=False).first.click()
    click('Simulate outage')
    wait('Recovered makespan: 45 min')
    wait('J1 moves from M2 at 20 min to M3')
    shot(page.locator('#recovery-result'),'recovery')
    page.get_by_label('Start (min)').fill('10')
    assert not page.locator('#recovery-result').count()
    click('Simulate outage')
    wait('intersects running job')
    print('PASS recovery, stale state clearing and rejected interruption')
    page.get_by_text('Custom Order Studio',exact=False).first.click()
    click('Run custom optimization')
    wait('Solver status: Optimal')
    page.locator('textarea').fill('J1,1,4\nJ1,2,5')
    click('Run custom optimization')
    wait('unique job IDs')
    print('PASS custom solve and duplicate ID rejection')
    click('Play')
    page.wait_for_function("Number(document.querySelector('input[aria-label=\"Playback time\"]').value)>0")
    click('Pause')
    click('Reset')
    page.get_by_label('Playback time').press('ArrowRight')
    wait('Minute 1 /')
    page.get_by_label('Assumed grid intensity').fill('3')
    wait('Enter a factor')
    print('PASS playback, keyboard control and factor limits')
    click('CNC overview')
    wait('Solver: OPTIMAL')
    wait('5 / 5')
    shot(page,'workshop')
    click('Breakdown scenario')
    wait('3 / 3')
    wait('290 min')
    click('Energy analytics')
    wait('Energy distribution')
    print('PASS CP-SAT normal, breakdown and energy')
    for width in [320,390,768]:
        page.set_viewport_size(dict(width=width,height=844))
        click('Shift planner')
        wait('9.7% below FIFO')
        if width==390:
            shot(page,'mobile')
        page.get_by_text('Disruption Lab',exact=False).first.click()
        click('Simulate outage')
        wait('Recovered makespan: 45 min')
        assert page.evaluate("Array.from(document.querySelectorAll('.planner,.main,#plan,#risk,#recovery-result')).every(e=>e.scrollWidth<=e.clientWidth+1)")
        click('CNC overview')
        wait('3 / 3')
        print('PASS',width,'px planner and recovery')
    assert not errors,errors
    print('PASS no uncaught page errors')
    browser.close()
