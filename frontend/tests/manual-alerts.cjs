const {chromium} = require(process.env.QA_PLAYWRIGHT);
const assert = require('node:assert/strict');
const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000','8001'].includes(new URL(origin).port));

(async()=>{
  const browser = await chromium.launch({executablePath:process.env.QA_CHROME});
  try {
    for (const width of [1440,834,390]) {
      const page = await browser.newPage({viewport:{width,height:960},permissions:['clipboard-read','clipboard-write']});
      await page.context().addCookies([{name:'sessionid',value:process.env.QA_SESSION,url:origin}]);
      await page.route('**/*', r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      page.setDefaultTimeout(9000);
      const panel=page.locator('.personal-alerts');
      const button=name=>panel.getByRole('button',{name,exact:true});
      const control=name=>panel.getByRole('switch',{name,exact:true});
      const open=async()=>{
        await page.goto(origin+'/ops/settings/');
        await page.getByRole('button',{name:'Notifications',exact:true}).click();
        await control('SMS').waitFor();
      };
      await open();
      for(const name of ['SMS','WhatsApp']) {
        assert(await control(name).isEnabled());
        await control(name).check();
      }
      await button('Save my alerts').click();
      await panel.getByText('Preferences saved.').waitFor();
      await open();
      for(const name of ['SMS','WhatsApp']) {
        assert(await control(name).isChecked());
        await panel.getByText(name+' preview',{exact:true}).click();
      }
      await panel.locator('.team-routing summary').click();
      await panel.getByLabel('sms template',{exact:true}).fill('Desk '+width+': {topic}');
      await button('Save team routing').click();
      await panel.getByText('Team routing saved.').waitFor();
      await panel.locator('.team-routing summary').click();
      await panel.locator('.notification-options').getByText('Desk '+width+': reservations',{exact:true}).waitFor();
      await control('SMS').scrollIntoViewIfNeeded();
      await page.screenshot({path:process.env.QA_MANUAL+'/switches-'+width+'.png'});
      await button('Test my alerts').click();
      const queue=panel.locator('.manual-queue');
      await queue.getByText('Manual send queue (2)').waitFor();
      assert.equal(await queue.getByText('Open SMS · Office').getAttribute('href'),'sms:+12125550123');
      assert.equal(await queue.getByText('Open WhatsApp · Office').getAttribute('href'),'https://wa.me/12125550123');
      await queue.scrollIntoViewIfNeeded();
      await page.screenshot({path:process.env.QA_MANUAL+'/queue-'+width+'.png'});
      assert(await panel.evaluate(el=>el.scrollWidth<=el.clientWidth+1));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      await button('Copy text').first().click();
      assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),'MLADIS test notification');
      page.on('dialog',dialog=>dialog.accept());
      await button('Mark sent').first().click();
      await queue.getByText('Manual send queue (1)').waitFor();
      await button('Dismiss').click();
      await queue.getByText('No drafts waiting.').waitFor();
      for(const name of ['SMS','WhatsApp']) await control(name).uncheck();
      await button('Save my alerts').click();
      await panel.getByText('Preferences saved.').waitFor();
      await open();
      for(const name of ['SMS','WhatsApp']) assert(!await control(name).isChecked());
      assert.deepEqual(errors,[]);
      await page.close();
      console.log(width,'PASS');
    }
  } finally {await browser.close();}
})();
