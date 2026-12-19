const {chromium} = require(process.env.QA_PLAYWRIGHT);
const assert = require('node:assert/strict');
const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000','8001'].includes(new URL(origin).port));

(async()=>{
  const browser = await chromium.launch({executablePath:process.env.QA_CHROME});
  const visited=new Set();
  try {
    for (const width of [1440,834,390]) {
      const page = await browser.newPage({viewport:{width,height:950},permissions:['clipboard-read','clipboard-write']});
      await page.context().addCookies([{name:'sessionid',value:process.env.QA_SESSION,url:origin}]);
      await page.context().route('**/*', r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      page.setDefaultTimeout(12000);
      const main=page.getByRole('main',{name:'Settings'});
      const click=name=>main.getByRole('button',{name,exact:true}).click();
      const expect=text=>main.getByText(text,{exact:true}).waitFor();
      const check=async name=>{
        await main.evaluate(el=>el.scrollTop=0);
        assert(await main.evaluate(el=>el.scrollWidth<=el.clientWidth+1), name+' overflow '+width);
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
        await page.screenshot({path:process.env.QA_SETTINGS+'/'+name+'-'+width+'.png'});
        for (const url of await main.locator('a:visible').evaluateAll(links=>links.map(link=>link.href))) {
          if (visited.has(url) || new URL(url).origin!==origin) continue;
          const result=await page.request.get(url,{maxRedirects:0});
          assert.equal(result.status(),200,'Broken Settings destination: '+url);
          visited.add(url);
        }
      };
      await page.goto(origin+'/ops/settings/');
      await expect('Business Information');
      await check('business');
      for (const [section,selector] of [['Branding','.brand-editor'],['Booking Defaults','.booking-defaults'],
          ['Finance & Deposits','.finance-settings'],['Integrations','.integration-settings']]) {
        await click(section);
        const panel=main.locator(selector);
        const flags=panel.locator('.profile-line').filter({hasText:'Stripe key'}).locator('strong');
        assert.equal(await flags.innerText(),'Missing');
        if(section==='Branding'){
          await click('Copy primary');
          assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),await panel.locator('#hex-primary').inputValue());
        }
        if(section==='Finance & Deposits') await panel.locator('a[download]').waitFor();
        if(section==='Integrations') {await click('Refresh status');await expect('Configuration refreshed.');}
        await check(section.split(' ')[0].toLowerCase());
      }
      for(const section of ['Rules & Guest Documents','Providers & Access','FairAgent']) {
        await click(section);
        await check(section.split(' ')[0].toLowerCase());
        const panel=main.locator('.settings-v4-panel:visible').first();
        assert((await panel.boundingBox()).y<650,section+' starts below the fold');
      }
      await click('Knowledge Base');
      const search = main.getByRole('searchbox');
      await search.fill('Desk fixture');
      await click('Search');
      await expect('10 records');
      await click('Next records');await expect('Page 2 of 2');
      await click('Previous records');await expect('Page 1 of 2');
      await main.getByLabel('Record status').selectOption('inactive');
      await expect('Desk fixture 0');
      assert.equal(await main.locator('.directory-record').count(),1);
      await click('Refresh records');
      await expect('Desk fixture 0');
      await check('knowledge');
      const openEditor=async (link, fields)=>{
        const pending=page.waitForEvent('popup');
        await main.getByRole('link',{name:link,exact:true}).click();
        const editor=await pending;
        await editor.locator('#content').waitFor();
        assert(new URL(editor.url()).pathname.startsWith('/admin/'));
        if (fields) {
          for (const [key,value] of Object.entries(fields)) await editor.locator('#id_'+key).fill(value);
          await editor.locator('input[name="_save"]').click();
          await editor.locator('.messagelist .success').waitFor({timeout:5000});
        }
        await editor.close();
      };
      await openEditor('Desk fixture 0',{answer:'Edited answer '+width});
      await openEditor('Add record',{question:'New FAQ '+width,answer:'QA only'});
      await openEditor('Manage records');
      await click('Knowledge sources');await expect('Sample source');
      await check('sources');
      await openEditor('Sample source',{body:'Updated body '+width});
      await click('Guest FAQs');await expect('New FAQ '+width);
      await click('Roles & Access');
      await expect('desk');
      await check('staff');
      await click('Permission groups');await expect('Housekeeping');
      await check('groups');
      await openEditor('Add record',{name:'Desk team '+width});
      await click('Refresh records');await expect('Desk team '+width);
      await click('Access rules');await expect('Reception');
      await check('access');
      await click('Staff accounts');
      await search.fill('not-a-user');await click('Search');await expect('No matching records.');
      await page.reload();
      await expect('desk');
      assert.deepEqual(errors,[]);
      console.log(width,'PASS',visited.size,'distinct same-origin destinations');
      await page.close();
    }
  } finally {await browser.close();}
})();
