// Playwright CLI run-code fixture. Use only with an isolated Django database and local email backend.
async page => {
  const assert = (condition, reason) => { if (!condition) throw new Error(reason); };
  const origin = 'http://127.0.0.1:8000';
  const summary = await (await page.request.get(origin + '/api/site/summary/')).json();
  const detail = summary.stays.find(stay => stay.id !== summary.homepage_featured_stay_id);
  assert(detail, 'Select a detail stay distinct from the homepage default');
  await page.context().setExtraHTTPHeaders({'DNT': '1'});
  const consoleErrors = [];
  page.on('pageerror', error => consoleErrors.push(error.message));
  const output = [];
  const dateIn = new Date(Date.now() + 90 * 86400000).toISOString().slice(0, 10);
  const dateOut = new Date(Date.now() + 92 * 86400000).toISOString().slice(0, 10);
  const posts = response => response.request().method() === 'POST' && response.url() === origin + '/inquiries/';

  for (const [viewport, width, height] of [['desktop', 1440, 900], ['mobile', 390, 844]]) {
    await page.setViewportSize({width, height});
    for (const [surface, path, stayId] of [
      ['home', '/', summary.homepage_featured_stay_id],
      ['detail', new URL(detail.detail_url).pathname, detail.id],
    ]) {
      const key = viewport + '-' + surface;
      const email = 'inquiry-qa-' + key + '@example.test';
      await page.goto(origin + path);
      const form = page.locator('#booking form.public-booking-form');
      const field = name => form.locator('[name=' + name + ']');
      await field('item').waitFor();
      const dismiss = page.getByRole('button', {name: 'Necessary only'});
      if (await dismiss.isVisible()) await dismiss.click();
      assert(await field('item').inputValue() === String(stayId), key + ' wrong stay default');
      await field('guest_name').fill('Local QA Guest');
      await field('email').fill(email);
      await field('check_in').fill(dateIn);
      await field('check_out').fill(dateIn);
      await field('guests').fill('2');
      await field('message').fill('Local QA only');
      const rejected = page.waitForResponse(posts);
      await form.getByRole('button', {name: 'Send request'}).click();
      assert((await rejected).status() === 400, key + ' expected validation error');
      await form.locator('.public-error-list').waitFor();
      for (const [name, value] of Object.entries({
        item: String(stayId), guest_name: 'Local QA Guest', email, check_in: dateIn,
        check_out: dateIn, guests: '2', message: 'Local QA only',
      })) {
        assert(await field(name).inputValue() === value, key + ' lost ' + name);
      }
      const available = page.waitForResponse(r => new URL(r.url()).pathname === '/api/public/stay-availability/');
      await field('check_out').fill(dateOut);
      assert((await available).ok(), key + ' availability check failed');
      let submitted = 0;
      const countPost = request => { if (request.method() === 'POST' && request.url() === origin + '/inquiries/') submitted++; };
      page.on('request', countPost);
      const accepted = page.waitForResponse(posts);
      // Two submit events in one tick exercise the synchronous in-flight guard.
      await form.locator('button[type=submit]').evaluate(button => {
        button.form.requestSubmit(button);
        button.form.requestSubmit(button);
      });
      const response = await accepted;
      const payload = await response.json();
      assert(response.status() === 201 && payload.inquiry?.request_key, key + ' missing server receipt');
      const completion = page.locator('#booking .public-booking-form');
      await completion.getByRole('heading', {name: 'Request received'}).waitFor();
      assert((await completion.innerText()).includes(payload.inquiry.request_key), key + ' wrong visible reference');
      assert(await form.count() === 0, key + ' completed form still available');
      assert(submitted === 1, key + ' duplicate network submission');
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), key + ' overflow');
      await completion.screenshot({path: key + '-receipt.png', animations: 'disabled'});
      await completion.getByRole('button', {name: 'Start another request'}).click();
      await field('item').waitFor();
      assert(await field('item').inputValue() === String(stayId), key + ' restart lost page default');
      assert(await field('email').inputValue() === '' && await field('check_in').inputValue() === '', key + ' restart retained guest fields');
      assert(await completion.getByText(payload.inquiry.request_key, {exact:true}).count() === 0, key + ' restart retained receipt');
      page.off('request', countPost);
      output.push({key, stayId, reference: payload.inquiry.request_key, posts: submitted, restarted: true, correctable: true});
    }
  }
  assert(consoleErrors.length === 0, consoleErrors.join('\n'));
  return {cases: output, pageErrors: consoleErrors.length};
}
