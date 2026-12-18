const assert = require('node:assert/strict');
const fs = require('node:fs');
const {chromium} = require(process.env.QA_PLAYWRIGHT);
const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000','8001'].includes(new URL(origin).port));
const output = process.argv[2];
fs.mkdirSync(output, {recursive:true});

(async () => {
  const browser = await chromium.launch({executablePath:process.env.QA_CHROME});
  const results = [];
  try {
    for (const width of [1440,834,390]) {
      const page = await browser.newPage({viewport:{width,height:900}, extraHTTPHeaders:{DNT:'1'}});
      page.setDefaultTimeout(6000);
      page.on('console', m=>{if(m.text().includes('Workspace navigation')) console.log(m.text());});
      const errors = [];
      page.on('pageerror', err => { console.error(err.message); errors.push(err.message); });
      await page.route('**/*', r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort());
      await page.goto(origin+'/ops/admin/');
      await page.fill('[name=username]', 'nav-manager');
      await page.fill('[name=password]', 'Synthetic-Nav-Only-492!');
      await page.getByRole('button',{name:'Log in',exact:true}).click();
      await page.locator('main').waitFor();
      await page.goto(origin+'/ops/workboard/');
      await page.locator('main').waitFor();
      const start = await page.evaluate(()=>performance.timeOrigin);
      const reloads = [];
      page.on('request', req => { if(req.isNavigationRequest()) {console.log('reload',req.url()); reloads.push(req.url());} });
      async function check(path) {
        console.log(width,path);
        await page.waitForURL(url=>url.pathname===path);
        await page.waitForFunction(()=>document.querySelector('main')?.innerText.trim().length > 10);
        assert.equal(await page.evaluate(()=>performance.timeOrigin),start);
        assert.equal(await page.locator('.dashboard-error').count(),0);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
        results.push({width,path});
      }
      async function sidebar(name) {
        const path = '/ops/'+name+'/';
        await page.mouse.move(width-10,600);
        const toggle = page.locator('.v4-commandbar button[aria-controls]');
        if(await toggle.getAttribute('aria-expanded')!=='true') await toggle.press('Enter');
        await page.locator('.v4-command-sidebar nav a[href="'+path+'"]').click();
        await check(path);
      }
      await check('/ops/workboard/');
      await sidebar('dashboard');
      await sidebar('reservations');
      await page.locator('.v4-new-button').click();
      await check('/ops/reservations/new/');
      await sidebar('calendar');
      for (const id of ['list','rooms','analytics']) {
        const path = '/ops/calendar/'+id+'/';
        await page.locator('a[href^="'+path+'"]').first().click();
        await check(path);
      }
      for (const id of ['customers','maintenance','payments','deposits','reports','agent','properties','settings']) {
        await sidebar(id);
        if (id==='customers') await page.locator('.ops-cx-tab').nth(1).click();
        if (id==='payments') await page.locator('.ops-pay-toolbar button[type=submit]').click();
        if (id==='properties') await page.locator('a[href^="?tab="]').nth(1).click();
        if (['customers','payments','properties'].includes(id)) await page.waitForURL(u=>!!u.search);
      }
      const sections = page.locator('.settings-v4-tabs button');
      await sections.nth(5).waitFor();
      assert.equal(await sections.count(),6);
      assert.ok(await page.locator('.settings-v4-tabs').evaluate(el=>el.scrollWidth<=el.clientWidth+2));
      const form = page.locator('.profile-layout form');
      const name = form.getByLabel('Business name');
      const original = await name.inputValue();
      const updated = 'Test profile ' + width;
      await name.fill(updated);
      await sections.nth(1).click();
      await sections.first().click();
      assert.equal(await name.inputValue(),updated);
      await form.getByText('Discard').click();
      assert.equal(await name.inputValue(),original);
      await name.fill(updated);
      await form.getByText('Save changes').click();
      await form.getByText('Business profile saved.').waitFor();
      assert.equal((await (await page.request.get(origin+'/api/site/summary/')).json()).site_name,updated);
      assert.ok(await page.locator('.profile-layout').evaluate(el=>el.scrollWidth<=el.clientWidth+2));
      await page.screenshot({path:output+'/profile-'+width+'.png'});
      await sidebar('admin');
      await sidebar('settings');
      await form.waitFor();
      assert.equal(await name.inputValue(),updated);
      await sections.nth(1).click();
      const editor = page.locator('.brand-editor');
      const hex = editor.locator('#hex-primary');
      const priorColor = await hex.inputValue();
      await hex.fill('#164478');
      await editor.getByText('Discard').click();
      assert.equal(await hex.inputValue(),priorColor);
      const selectedColor = '#123' + String(width).padStart(4, '0').slice(1);
      await hex.fill(selectedColor);
      await editor.getByLabel('heading font').selectOption('Georgia');
      const png = await page.locator('.brand-editor .art-logo img').screenshot();
      for (const slot of ['Primary logo','Favicon','Dark mode logo']) {
        await editor.getByLabel('Upload '+slot).setInputFiles({name:'sample.png',mimeType:'image/png',buffer:png});
        await editor.locator('[aria-label="Remove '+slot+'"]').waitFor();
        await page.waitForFunction(()=>document.querySelector('.brand-editor').ariaBusy==='false');
      }
      await editor.getByText('Save changes').click();
      await editor.getByText('Branding saved.').waitFor();
      await page.locator('main').evaluate(el=>{el.scrollTop=0;});
      assert.ok(await editor.evaluate(el=>el.scrollWidth<=el.clientWidth+2));
      await page.screenshot({path:output+'/branding-'+width+'.png'});
      const publicPage = await browser.newPage({viewport:{width,height:900},extraHTTPHeaders:{DNT:'1'}});
      publicPage.setDefaultTimeout(9000);
      await publicPage.route('**/*', r => new URL(r.request().url()).origin===origin ? r.continue() : r.abort());
      await publicPage.emulateMedia({colorScheme:'dark'});
      await publicPage.goto(origin+'/');
      await publicPage.waitForFunction(()=>document.querySelector('.public-brand img')?.currentSrc.includes('/site/branding/'));
      assert.ok(await publicPage.locator('link[rel=icon]').getAttribute('href').then(s=>s.includes('/site/branding/')));
      await publicPage.waitForFunction(()=>document.querySelector('.public-brand img')?.naturalWidth>0);
      const actual = await publicPage.locator('.public-hero__actions a').first().evaluate(el=>getComputedStyle(el).backgroundColor);
      assert.equal(actual, 'rgb(' + selectedColor.slice(1).match(/../g).map(c=>parseInt(c,16)).join(', ') + ')');
      assert.ok((await publicPage.locator('.public-hero__copy h1').first().evaluate(el=>getComputedStyle(el).fontFamily)).includes('Georgia'));
      await publicPage.close();
      await sidebar('admin');
      await sidebar('settings');
      await sections.nth(1).click();
      assert.equal(await hex.inputValue(),selectedColor);
      await editor.getByRole('button',{name:'Remove Favicon'}).click();
      await editor.getByText('Save changes').click();
      await editor.getByText('Branding saved.').waitFor();
      assert.equal(await editor.getByRole('button',{name:'Remove Favicon'}).count(),0);
      await sections.nth(2).click();
      const defaults = page.locator('.booking-defaults');
      const notify = defaults.getByRole('switch');
      const previous = await notify.isChecked();
      await notify.click();
      await defaults.getByText('Discard').click();
      assert.equal(await notify.isChecked(), previous);
      await notify.click();
      await defaults.getByText('Save changes').click();
      await defaults.getByText('Booking defaults saved.').waitFor();
      await sidebar('admin');
      await sidebar('settings');
      await sections.nth(2).click();
      assert.equal(await notify.isChecked(), !previous);
      assert.ok(await defaults.evaluate(el=>el.scrollWidth<=el.clientWidth+2));
      await page.locator('main').evaluate(el=>{el.scrollTop=0;});
      await page.screenshot({path:output+'/booking-defaults-'+width+'.png'});
      for (const section of await sections.all()) await section.click();
      await sidebar('admin');
      await page.locator('.admin-metric-card').first().waitFor();
      const y = await page.locator('main').evaluate(el=>{el.scrollTop=500;return el.scrollTop;});
      await sidebar('maintenance');
      await page.goBack();
      await check('/ops/admin/');
      await page.locator('.admin-metric-card').first().waitFor();
      console.log('back',y,await page.locator('main').evaluate(el=>[el.scrollTop,el.scrollHeight,el.clientHeight]));
      await page.waitForFunction(y=>document.querySelector('main')?.scrollTop===y,y);
      await page.goForward();
      await check('/ops/maintenance/');
      assert.deepEqual(reloads,[]);
      assert.deepEqual(errors,[]);
      await page.close();
    }
    fs.writeFileSync(output+'/navigation.json', JSON.stringify(results));
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
