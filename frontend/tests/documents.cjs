const { chromium } = require(process.env.QA_PLAYWRIGHT);
const assert = require('node:assert/strict');
const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000','8001'].includes(new URL(origin).port));
(async () => {
  const browser = await chromium.launch({executablePath:process.env.QA_CHROME});
  try {
    for (const width of [1440,834,390]) {
      const page = await browser.newPage({viewport:{width,height:900}});
      await page.context().addCookies([{name:'sessionid',value:process.env.QA_SESSION,url:origin}]);
      await page.route('**/*', route => new URL(route.request().url()).origin===origin ? route.continue() : route.abort());
      const errors = [];
      page.on('pageerror', e=>errors.push(e.message));
      page.setDefaultTimeout(15000);
      page.on('pageerror', e=>console.log(e.message));
      await page.goto(origin+'/ops/settings/');
      const click = name => page.getByRole('button',{name,exact:true}).click();
      const check = async id => {
        assert(await page.evaluate(()=> document.documentElement.scrollWidth <= innerWidth+1));
        await page.screenshot({path:process.env.QA_DOCUMENTS+'/'+id+'-'+width+'.png',fullPage:true});
      };
      const smtp = page.locator('.profile-line').filter({hasText:'SMTP backend and host'}).locator('strong');
      await click('Providers & Access');
      assert.equal(await smtp.textContent(),'Missing');
      await page.getByText('SMTP backend and host',{exact:true}).waitFor();
      await check('providers');
      const docs = () => click('Rules & Guest Documents');
      await docs();
      const field = name => page.locator('[name="'+name+'"]');
      await field('property_rules_body').fill('Discard me');
      await click('Discard');
      assert.notEqual(await field('property_rules_body').inputValue(),'Discard me');
      await field('property_rules_body').fill('Synthetic rules '+width);
      await click('Publish documents');
      await page.locator('.guest-documents [role=alert]').waitFor();
      await field('property_rules_version').fill('rules-'+width);
      await field('damage_terms_version').fill('terms-'+width);
      await field('damage_terms_body').fill('Synthetic terms '+width);
      await check('documents');
      await click('Preview');
      await page.getByText('Synthetic rules '+width,{exact:true}).waitFor();
      await click('Publish documents');
      await page.getByText('Documents published.').waitFor();
      await page.reload();
      if (!await page.locator('.guest-documents').count()) await docs();
      assert.equal(await field('damage_terms_body').inputValue(),'Synthetic terms '+width);
      assert.deepEqual(errors,[]);
      await page.close();
      console.log(width,'PASS');
    }
  } finally { await browser.close(); }
})();
