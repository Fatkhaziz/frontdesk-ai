"""Check the isolated rehearsal started with python -m scripts.rehearse."""
import os
import base64
import re
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


BASE = 'http://127.0.0.1:8002'
screenshots = Path(os.getenv('FRONTDESK_SCREENSHOTS', '/tmp/frontdesk-business-screenshots'))
screenshots.mkdir(exist_ok=True)

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True, executable_path=os.getenv('FRONTDESK_BROWSER_EXECUTABLE') or None)
    context = browser.new_context(viewport={'width': 1365, 'height': 900})
    page = context.new_page()
    errors = []
    context.on('page', lambda new_page: new_page.on('pageerror', lambda error: errors.append(str(error))))
    page.on('pageerror', lambda error: errors.append(str(error)))

    def login(email, password="rehearsal"):
        page.goto(BASE + '/operator')
        page.get_by_label('Email', exact=True).fill(email)
        page.get_by_label('Password', exact=True).fill(password)
        page.get_by_role('button', name='Sign in', exact=True).click()
        expect(page.get_by_role('navigation', name='Dashboard sections')).to_be_visible()
        expect(page.get_by_role('button', name='Business settings', exact=True)).to_be_visible()

    login('owner-ridgeway@example.invalid')
    expect(page.get_by_role('button', name='Bolt EV 1LT', exact=False)).to_be_visible()
    expect(page.get_by_role('button', name='Toyota Camry', exact=False)).to_have_count(0)
    expect(page.get_by_role('link', name='Open customer site')).to_have_attribute('href', '/shop/frontdesk-demo-ridgeway')
    login('owner-motors@example.invalid')
    page.get_by_role('button', name='Business settings', exact=True).click()
    expect(page.get_by_label('Business name', exact=True)).to_have_value('Lakefront Motors')
    page.get_by_label('FAQ answer').fill('Rehearsal updated policy. Contact staff for changes.')
    page.get_by_role('button', name='Save private settings', exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Private business settings saved')
    public = context.new_page()
    public.goto(BASE + '/business/rehearsal-motors')
    public.get_by_role('button', name='What is your cancellation policy?', exact=True).click()
    public.get_by_role('button', name='Check approved answer').click()
    expect(public.get_by_role('status')).to_contain_text('For this dealership example')
    expect(public.get_by_text('Exact FAQ matching · no AI call', exact=True)).to_be_visible()
    page.get_by_role('checkbox', name='I reviewed the saved settings').check()
    page.get_by_role('button', name='Publish approved settings').click()
    expect(page.get_by_role('status')).to_contain_text('Approved business settings published')
    public.reload()
    public.get_by_role('button', name='What is your cancellation policy?', exact=True).click()
    public.get_by_role('button', name='Check approved answer').click()
    expect(public.get_by_role('status')).to_contain_text('Rehearsal updated policy')
    public.get_by_label('Service', exact=True).select_option('vehicle-service')
    expect(public.get_by_label('What is the year, make and model of your vehicle?', exact=False)).to_be_visible()
    public.get_by_label('What is the year, make and model of your vehicle?', exact=False).fill('2022 Toyota Camry')
    public.get_by_label('Message', exact=True).fill('Rehearsal service request')
    public.get_by_label('Your email or phone', exact=True).fill('rehearsal-customer@example.invalid')
    public.get_by_role('button', name='Send inquiry to staff', exact=True).click()
    expect(public.get_by_role('status').filter(has_text='Your inquiry is saved')).to_be_visible()
    page.get_by_role('button', name='Inquiries', exact=False).click()
    page.get_by_role('button', name='Refresh inquiries', exact=True).click()
    expect(page.get_by_text('Rehearsal service request', exact=True)).to_be_visible()
    expect(page.get_by_text('2022 Toyota Camry', exact=True)).to_be_visible()
    page.get_by_label('Status for Vehicle service inquiry inquiry').select_option('pending')
    expect(page.get_by_role('status')).to_contain_text('Inquiry status saved')
    page.screenshot(path=str(screenshots / 'motors-inbox.png'), full_page=True)
    page.get_by_role('button', name='Sign out', exact=True).click()

    login('owner-salon@example.invalid')
    expect(page.get_by_label('Business name', exact=True)).to_have_value('Willow Salon')
    expect(page.get_by_role('button', name='Listings', exact=True)).to_have_count(0)
    page.get_by_role('button', name='Inquiries', exact=False).click()
    page.get_by_role('button', name='Refresh inquiries', exact=True).click()
    expect(page.get_by_text('Rehearsal service request', exact=True)).to_have_count(0)
    page.get_by_role('button', name='Business settings', exact=True).click()
    page.screenshot(path=str(screenshots / 'salon-settings.png'), full_page=True)
    public.goto(BASE + '/business/rehearsal-salon')
    public.get_by_role('button', name='What is your cancellation policy?', exact=True).click()
    public.get_by_role('button', name='Check approved answer').click()
    expect(public.get_by_role('status')).to_contain_text('24 hours ahead')
    public.get_by_label('Service', exact=True).select_option('haircut')
    expect(public.get_by_label('Which stylist would you prefer?', exact=False)).to_be_visible()
    expect(public.get_by_label('What is the year, make and model of your vehicle?', exact=False)).to_have_count(0)
    public.screenshot(path=str(screenshots / 'salon-public.png'), full_page=True)
    public.get_by_label('Which stylist would you prefer?', exact=False).fill('Any available stylist')
    public.get_by_label('Message', exact=True).fill('Rehearsal salon request')
    public.get_by_label('Your email or phone', exact=True).fill('salon-customer@example.invalid')
    public.get_by_role('button', name='Send inquiry to staff', exact=True).click()
    expect(public.get_by_role('status').filter(has_text='Your inquiry is saved')).to_be_visible()
    page.get_by_role('button', name='Sign out', exact=True).click()

    login('staff-salon@example.invalid')
    expect(page.get_by_role('button', name='Save private settings', exact=True)).to_be_disabled()
    page.get_by_role('button', name='Inquiries', exact=False).click()
    page.get_by_role('button', name='Refresh inquiries', exact=True).click()
    expect(page.get_by_text('Rehearsal salon request', exact=True)).to_be_visible()
    page.get_by_label('Status for Haircut consultation inquiry').select_option('resolved')
    expect(page.get_by_role('status')).to_contain_text('Inquiry status saved')
    page.reload()
    expect(page.get_by_role('button', name='Sign in', exact=True)).to_be_visible()
    login('owner-salon@example.invalid')
    page.get_by_role('button', name='Inquiries', exact=False).click()
    page.get_by_role('button', name='Refresh inquiries', exact=True).click()
    expect(page.get_by_label('Status for Haircut consultation inquiry')).to_have_value('resolved')

    for target in [page, public]:
        target.set_viewport_size({'width': 390, 'height': 844})
        assert target.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    page.get_by_role('button', name='Business settings', exact=True).click()
    expect(page.get_by_label('Business name', exact=True)).to_have_value('Willow Salon')
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    public.screenshot(path=str(screenshots / 'salon-mobile.png'), full_page=True)

    page.goto(BASE + '/operator')
    page.get_by_role('button', name='Register a new business').click()
    page.get_by_label('Business name', exact=True).fill('Faculty Test Motors')
    page.get_by_label('Email', exact=True).fill('faculty-test@example.invalid')
    page.get_by_label('Password', exact=True).fill('rehearsal')
    page.get_by_role('button', name='Create account', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('meets all four requirements')
    page.get_by_label('Password', exact=True).fill('Rehearsal9!')
    page.get_by_role('button', name='Create account', exact=True).click()
    expect(page.get_by_label('Business name', exact=True)).to_have_value('Faculty Test Motors')
    shop = page.get_by_role('link', name='Open customer site')
    shop_path = shop.get_attribute('href')
    assert shop_path.startswith('/shop/') and shop_path != '/shop/rehearsal-motors'
    assert 'Faculty Test Motors' not in page.request.get(BASE + '/api/shop').text()
    page.get_by_role('button', name='Listings', exact=True).click()
    expect(page.get_by_role('button', name='Toyota Camry', exact=False)).to_have_count(0)
    # Simulate EPA responses so CI can exercise catalog selection without depending on internet access.
    catalog = {
        'makes': [{'value': 'Honda', 'text': 'Honda'}],
        'models': [{'value': 'Accord Hybrid', 'text': 'Accord Hybrid'}],
        'options': [{'id': 44568, 'label': 'Auto, 4 cyl, 2.0 L'}],
        '44568': {'catalog_year': 2022, 'catalog_make': 'Honda', 'catalog_model': 'Accord Hybrid',
                  'epa_vehicle_id': 44568, 'mpg_combined': 47, 'mpge_combined': None,
                  'fuel_type': 'hybrid', 'drivetrain': 'fwd', 'transmission': 'automatic'},
    }
    page.route('**/api/vehicle-specs/**', lambda route: route.fulfill(
        json=catalog[route.request.url.split('?')[0].rsplit('/', 1)[1]]))
    page.get_by_role('button', name='+ New listing', exact=True).click()
    expect(page.get_by_label('Make', exact=True)).to_have_value('')
    expect(page.get_by_label('Price (USD)', exact=True)).to_have_value('')
    page.get_by_label('Catalog year').select_option('2022')
    page.get_by_label('Catalog make').select_option('Honda')
    page.get_by_label('Catalog model').select_option('Accord Hybrid')
    page.get_by_label('Trim or EPA configuration').select_option('44568')
    expect(page.get_by_label('Documented combined MPG', exact=True)).to_have_value('47')
    expect(page.get_by_role('img', name='2022 Honda Accord Hybrid')).to_be_visible()
    page.get_by_label('Upload photo', exact=False).set_input_files({
        'name': 'vehicle.png', 'mimeType': 'image/png',
        'buffer': base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAEAAAAAoCAIAAADBrGu+AAAAWUlEQVR4nO3PUQkAIBTAwBfJSEYysiH8OITBAtxm7fN1wwUNaEEDWtCAFjSgBQ1oQQNa0IAWNKAFDWhBA1rQgBY0oAUNaEEDWtCAFjSgBQ1oQQNa0IAWPHYBTvFApmlQAYIAAAAASUVORK5CYII='),
    })
    expect(page.get_by_text('Photo added. Save the listing to keep it.', exact=True)).to_be_visible()
    expect(page.get_by_role('img', name='2022 Honda Accord Hybrid')).to_have_attribute('src', re.compile(r'^data:image/jpeg;base64,'))
    page.get_by_label('Price (USD)', exact=True).fill('22100')
    page.get_by_label('Mileage (miles)', exact=True).fill('43000')
    page.get_by_role('button', name='Save vehicle details').click()
    page.get_by_role('button', name='Review and publish').click()
    page.get_by_label('I reviewed the saved revision', exact=False).check()
    page.get_by_role('button', name='Publish approved revision').click()
    page.get_by_role('link', name='View public page').wait_for()
    public.goto(BASE + shop_path)
    public.reload()
    expect(public.get_by_role('img', name='2022 Honda Accord Hybrid')).to_be_visible()
    expect(public.get_by_role('img', name='2022 Honda Accord Hybrid')).to_have_attribute('src', re.compile(r'^data:image/jpeg;base64,'))
    public.wait_for_function("""() => [...document.images].some(image =>
        image.alt === '2022 Honda Accord Hybrid' && image.complete && image.naturalWidth > 0)""")
    login('faculty-test@example.invalid', 'Rehearsal9!')
    expect(page.get_by_role('link', name='Open customer site')).to_have_attribute('href', shop_path)

    assert not errors, errors
    print('PASS: business settings, approval and publication isolation, distinct FAQs and intake, saved inquiries, tenant isolation, staff permissions, reload persistence, mobile layout and self-service registration. Synthetic data and simulated Auth, no paid requests.')
    browser.close()

# Studio uses the same public page and explicit inquiry path. Paid AI stays disabled.
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True, executable_path=os.getenv('FRONTDESK_BROWSER_EXECUTABLE') or None)
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.goto(BASE + '/business/rehearsal-studio')
    expect(page.get_by_role('heading', name='Northlight Studio', exact=True)).to_be_visible()
    page.get_by_label('Service', exact=True).select_option('portrait-session')
    page.get_by_label('How many participants and which location?', exact=False).fill('Two participants at the studio')
    page.get_by_label('Message', exact=True).fill('Rehearsal portrait inquiry')
    page.get_by_label('Your email or phone', exact=True).fill('studio@example.invalid')
    page.get_by_role('button', name='Send inquiry to staff', exact=True).click()
    expect(page.get_by_role('status').filter(has_text='Your inquiry is saved')).to_be_visible()
    page.screenshot(path=str(screenshots / 'studio-mobile.png'), full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    browser.close()
