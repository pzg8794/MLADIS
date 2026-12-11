const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const origin = 'http://127.0.0.1:8173';
const out = process.argv[2];
const report = {cases:[], errors:[], staff:{}};
const nextDay = offset => new Date(Date.now() + offset * 864e5).toISOString().slice(0, 10);
const secret = 'Local-fixture-583935';
let browser;
async function run(key, operation) {
  try {
    const evidence = await operation();
    report.cases.push({key, result:'PASS', evidence});
    console.log('PASS', key, JSON.stringify(evidence ?? {}));
    return evidence ?? true;
  } catch (err) {
    const error = String(err.message).slice(0,900).replaceAll(/\/quote-link\/[^/\s<]+/g, '/quote-link/[redacted]');
    report.cases.push({key, result:'FAIL', error});
    console.log('FAIL', key, error);
  }
}
async function setup(width, height) {
  const c = await browser.newContext({viewport:{width,height}, extraHTTPHeaders:{DNT:'1'}, acceptDownloads:true, serviceWorkers:'block'});
  await c.route('**/*', r => r.request().url().startsWith(origin + '/') ? r.continue() : r.abort());
  const page = await c.newPage();
  page.setDefaultTimeout(7000);
  page.on('pageerror', e => report.errors.push(e.message));
  return page;
}
async function get(page, endpoint) {
  const res = await page.request.get(origin + endpoint);
  assert.equal(res.status(), 200, endpoint);
  return res.json();
}
async function visual(page, key) {
  await page.screenshot({path:path.join(out,key+'.png'), animations:'disabled'});
  const dimensions=await page.evaluate(()=>({viewport:innerWidth, document:document.documentElement.scrollWidth}));
  if (dimensions.document>dimensions.viewport+1) {
    const error=key+' horizontal overflow: '+JSON.stringify(dimensions);
    report.cases.push({key:key+'.layout',result:'FAIL',error});
    console.log('FAIL',key+'.layout',error);
  }
}
async function login(page, username, next = '/accounts/') {
  await page.goto(origin+'/accounts/login/?next='+encodeURIComponent(next));
  const form = page.locator('.modern-auth-form');
  await form.locator('[name=username]').fill(username);
  await form.locator('[name=password]').fill(secret);
  await Promise.all([page.waitForURL(origin+next),form.getByRole('button',{name:'Log in'}).click()]);
}
async function draft(guest, label, slug, dates) {
  const email = 'quote-' + label + '@example.test';
  await guest.goto(origin+'/accounts/signup/');
  const form = guest.locator('.modern-auth-form');
  const data = {username:'quote-'+label, email, first_name:'Fixture', last_name:label, password1:secret, password2:secret};
  for (const [key, value] of Object.entries(data)) await form.locator('[name='+key+']').fill(value);
  await Promise.all([guest.waitForURL('**/accounts/'),form.getByRole('button',{name:'Create account'}).click()]);
  await Promise.all([guest.waitForResponse(r=>r.url()===origin+'/api/account/summary/' && r.ok()),
    guest.goto(origin+'/stays/'+slug+'/')]);
  const consent = guest.getByRole('button',{name:'Necessary only'});
  if (await consent.isVisible()) await consent.click();
  const inquiry = guest.locator('#booking form.public-booking-form');
  for (const [key,value] of Object.entries({guest_name:'Fixture '+label,email,phone:'2025550114',check_in:dates[0],check_out:dates[1],guests:'2'})) {
    await inquiry.locator('[name='+key+']').fill(value);
  }
  await inquiry.getByText(/no conflict appears in MLADIS records/i).waitFor();
  const submit = inquiry.getByRole('button',{name:'Send request'});
  const invalid = await inquiry.evaluate(f=>[...f.querySelectorAll(':invalid')].map(field=>[field.name,field.validationMessage]));
  assert.deepEqual(invalid,[],JSON.stringify(invalid));
  const [res] = await Promise.all([
    guest.waitForResponse(r => r.url() === origin+'/inquiries/' && r.request().method()==='POST'), submit.click(),
  ]);
  assert.equal(res.status(),201);
  const {inquiry:record} = await res.json();
  await guest.getByRole('heading',{name:'Request received'}).waitFor();
  const state = await get(guest,'/__fixture/state/'+record.id+'/');
  assert.equal(state.reservation,'new');
  assert.equal(state.holds.length+state.deposits.length,0);
  return {id:record.id,reference:record.request_key,email};
}
async function issue(staff, guest, record, label) {
  await staff.goto(origin+'/ops/reservations/');
  await staff.getByPlaceholder(/search by guest name/i).fill('Fixture '+label);
  await staff.locator('tbody tr').filter({hasText:'Fixture '+label}).click();
  await staff.getByRole('link',{name:'Send reviewed quote'}).click();
  const form = staff.locator('form.booking-form');
  await form.locator('[name=stay_amount]').fill('317.25');
  const notes = 'Fixture: 297.25 USD stay and 20.00 USD cleaning. No other charges.';
  await form.locator('[name=note]').fill(notes);
  await form.getByRole('button',{name:'Send reviewed quote'}).click();
  await staff.getByRole('status').filter({hasText:'Reviewed quote sent to the guest'}).waitFor();
  const {messages} = await get(guest,'/__fixture/mail/');
  const matches = messages.filter(m=>m.includes('To: '+record.email)&&m.includes('Your MLADIS quote is ready'));
  assert.equal(matches.length,1);
  const href = matches[0].match(/http:\/\/127\.0\.0\.1:8173\/accounts\/reservations\/quote-link\/[^\s]+/)[0];
  await guest.goto(origin+'/accounts/reservations/'+record.id+'/');
  await guest.getByRole('link',{name:'Review quote', exact:true}).waitFor();
  await guest.goto(href);
  await guest.getByRole('heading',{name:'Reviewed quote'}).waitFor();
  assert.match(await guest.locator('main').innerText(),/317\.25 USD[\s\S]*200\.00 USD[\s\S]*517\.25 USD/);
  await guest.getByText(notes,{exact:true}).waitFor();
  const state=await get(guest,'/__fixture/state/'+record.id+'/');
  assert.equal(state.reservation,'quoted');
  assert.equal(state.holds.length+state.deposits.length,0);
  assert.equal(state.accepted,false);
  return {quotePath:new URL(guest.url()).pathname, receipt:record.reference, stay:state.stay, deposit:state.deposit, quoteEmails:1};
}
async function quoteLayout(guest, label) {
  const rules=guest.locator('main details summary');
  const forms=guest.locator('main form.booking-form');
  const controls=[
    guest.locator('main h1'),
    guest.locator('main dl'),
    forms.getByRole('checkbox',{name:/property rules/i}),
    forms.getByRole('checkbox',{name:/deposit hold terms/i}),
    forms.getByRole('button',{name:'Continue to checkout'}),
  ];
  const measurements=()=>guest.evaluate(()=>{
    const viewport=document.documentElement.clientWidth;
    const overflow=[...document.querySelectorAll('header *, main *, footer *')].flatMap(element=>{
      const rect=element.getBoundingClientRect();
      if (rect.width===0 || (rect.right<=viewport+0.5 && rect.left>=-0.5)) return [];
      const style=getComputedStyle(element);
      return [{
        node: [element.localName,element.classList.value].filter(Boolean).join('.'),
        left:Math.round(rect.left), right:Math.round(rect.right),
        direction:style.flexDirection, wrap:style.flexWrap, shrink:style.flexShrink,
      }];
    }).slice(0,15);
    return {viewport, document:document.documentElement.scrollWidth, overflow};
  });
  const closed=await measurements();
  await guest.screenshot({path:path.join(out,label+'-reviewed-quote.png'), fullPage:true, animations:'disabled'});
  for (const summary of await rules.all()) {
    await summary.focus();
    await summary.press('Enter');
  }
  assert.equal(await guest.locator('main details[open]').count(),await rules.count());
  const expanded=await measurements();
  await guest.screenshot({path:path.join(out,label+'-reviewed-quote-expanded.png'), fullPage:true, animations:'disabled'});
  const evidence={closed,expanded};
  report.quoteLayout ??= {};
  report.quoteLayout[label]=evidence;
  for (const layout of [closed,expanded]) {
    assert.equal(layout.document,layout.viewport,JSON.stringify(layout));
    assert.deepEqual(layout.overflow,[],JSON.stringify(layout));
  }
  for (const control of controls) {
    assert.equal(await control.isVisible(),true);
    const box=await control.boundingBox();
    assert(box && box.x>=0 && box.x+box.width<=closed.viewport+0.5);
  }
  return evidence;
}
async function checkout(guest, quotePath) {
  await guest.goto(origin+quotePath);
  const form=guest.locator('form.booking-form');
  const submit=form.getByRole('button',{name:'Continue to checkout'});
  // No network for a native missing-consent submission.
  await submit.click({noWaitAfter:true});
  assert.equal(new URL(guest.url()).pathname,quotePath);
  assert.equal(await form.locator('[name=property_rules_accepted]').evaluate(e=>e.validity.valueMissing),true);
  await form.locator('[name=property_rules_accepted]').check();
  await form.locator('[name=damage_terms_accepted]').check();
  await Promise.all([guest.waitForURL('**/__fixture/provider/**'),submit.click()]);
  await guest.getByRole('heading',{name:'Synthetic payment sandbox'}).waitFor();
  return new URL(guest.url()).pathname;
}
async function callback(guest,id, kind='event') {
  const url=origin+'/__fixture/'+kind+'/'+id+'/';
  const res=kind==='capture'?await guest.request.post(url):await guest.request.get(url);
  const {payload,signature}=await res.json();
  const event=await guest.request.post(origin+'/stripe/webhook/',{data:payload,headers:{'Stripe-Signature':signature,'Content-Type':'application/json'}});
  assert.equal(event.status(),200);
}
async function complete(guest, button, expected) {
  await Promise.all([guest.waitForURL(expected),guest.getByRole('button',{name:button}).click()]);
}
function hasHolds(state) {
  assert.equal(state.holds.length,1);
  assert.equal(state.deposits.length,1);
  assert.equal(state.accepted,true);
  assert.deepEqual([state.holds[0].cents,state.deposits[0].cents],[31725,20000]);
  assert.deepEqual([state.holds[0].status,state.deposits[0].status],['requires_capture','requires_capture']);
}
async function receipt(guest, ref, label, heading, lines, total, absent = []) {
  const title=guest.locator('#confirmation-title');
  await title.waitFor();
  assert.equal(await title.innerText(),heading);
  const link=guest.getByRole('link',{name:'Download statement'});
  const promise=guest.waitForEvent('download');
  await link.click();
  const download=await promise;
  const content=fs.readFileSync(await download.path(),'utf8');
  assert(content.includes(ref) && content.includes('Reservation status: '+heading));
  const summary=await guest.locator('.summary-lines').innerText();
  for (const [name, status, amount] of lines) {
    assert(content.includes(name+': '+status+' | '+amount));
    const row=guest.locator('.summary-lines p').filter({hasText:name});
    const text=await row.innerText();
    assert(text.includes(status) && text.includes(amount),text);
  }
  if (total) {
    assert(content.includes(total[0]+': '+total[1]));
    assert(summary.includes(total[0]) && summary.includes(total[1]));
  }
  for (const value of ['Payment authorization confirmed!', ...absent]) {
    assert(!content.includes(value) && !summary.includes(value));
  }
  await visual(guest,label+'-receipt');
  return {referenceMatches:true, heading, lines, total:total ?? null};
}
async function cancel(guest, id) {
  await guest.goto(origin+'/accounts/reservations/'+id+'/');
  await guest.getByRole('link',{name:'Cancel request'}).click();
  await guest.locator('[name=reason]').fill('Synthetic sandbox completion');
  await guest.getByRole('button',{name:'Confirm cancellation'}).click();
  await guest.getByRole('status').filter({hasText:/cancellation request was recorded/i}).waitFor();
  return get(guest,'/__fixture/state/'+id+'/');
}
async function verifyStaff(page, ref, label, canceled = false) {
  const phase = canceled ? label+'.after-cancel' : label;
  for (const [area,title] of [['reservations','Reservations Workspace'],['payments','Payments & Transactions'],['deposits','Deposits & Holds']]) {
    await run(phase+'.staff.'+area,async()=>{
      await page.goto(origin+'/ops/'+area+'/?search='+encodeURIComponent(area==='payments'?'Fixture '+label:ref));
      await page.getByRole('heading',{name:title,exact:false}).first().waitFor();
      if (area==='reservations') await page.getByPlaceholder(/search by guest name/i).fill('Fixture '+label);
      if (area==='deposits') await page.getByRole('textbox',{name:'Search deposits'}).fill('Fixture '+label);
      const row=page.getByRole('row').filter({hasText:'Fixture '+label});
      await row.first().waitFor();
      const texts = await row.allTextContents();
      report.staff[phase+':'+area] = texts;
      if (area==='reservations') {
        if (canceled) assert.match(await row.first().innerText(),/cancel(?:ed|led)/i);
        await row.first().click();
        await page.locator('.ops-res-v4-detail').waitFor();
      }
      if (area==='payments') {
        const payment = row.filter({hasText:'317.25'}).first();
        await payment.waitFor();
        assert.match(await payment.innerText(),canceled?(label==='tablet'?/captured/i:/released/i):/authorized|captured|hold/i);
        await payment.click();
        const confirmation=page.getByRole('link',{name:'View payment confirmation'});
        if (!canceled || label==='tablet') {
          await confirmation.click();
          const staffReceipt=await page.locator('main').innerText();
          assert(staffReceipt.includes(ref) && /317\.25/.test(staffReceipt) && /200\.00/.test(staffReceipt));
          if (canceled) assert.match(staffReceipt,/canceled/i);
        } else {
          assert.equal(await confirmation.count(),0);
        }
      }
      if (area==='deposits') {
        const deposit = row.filter({hasText:'200.00'}).first();
        await deposit.waitFor();
        assert.match(await deposit.innerText(),canceled?/canceled/i:/authorization recorded/i);
        if (canceled) {
          const stay = row.filter({hasText:'317.25'}).first();
          assert.match(await stay.innerText(),label==='tablet'?/marked captured/i:/canceled/i);
        }
      }
      await visual(page,phase+'-staff-'+area);
      return {matchingRow:true};
    });
  }
}
(async()=>{
  browser=await chromium.launch(process.env.MLADIS_CHROMIUM ? {executablePath:process.env.MLADIS_CHROMIUM} : {});
  try {
    const staff=await setup(1440,1000);
    await login(staff,'qa-admin','/ops/reservations/');
    const products=[
      ['desktop',1440,1000,'mladis-santo-domingo-guest-home','complete'],
      ['tablet',834,1112,'mladis-three-bedroom-vacation-home','decline-once'],
      ['mobile',390,844,'mladis-santo-domingo-vacation-home','partial-once'],
      ['collision',1440,1000,'mladis-santo-domingo-guest-home','collision'],
    ];
    for (const [i,[label,width,height,slug,kind]] of products.entries()) {
      const guest=await setup(width,height);
      const record=await run(label+'.inquiry',()=>draft(guest,label,slug,[nextDay(61+i*7),nextDay(63+i*7)]));
      if (!record) continue;
      const issued=await run(label+'.quote',()=>issue(staff,guest,record,label));
      if (!issued) continue;
      if (kind!=='collision') await run(label+'-reviewed-quote.layout',()=>quoteLayout(guest,label));
      const fixtureState=()=>get(guest,'/__fixture/state/'+record.id+'/');
      let sess=await run(label+'.explicit-consent',()=>checkout(guest,issued.quotePath));
      if (!sess) continue;
      if (label==='desktop') await run(label+'.interrupt-and-retry',async()=>{
        await complete(guest,'Interrupt checkout','**/#booking');
        const resumed=await checkout(guest,issued.quotePath);
        assert.equal(resumed,sess);
        const st=await fixtureState();
        assert.equal(st.holds[0].intent||st.deposits[0].intent,false);
        assert.equal(st.holds.length+st.deposits.length,2);
        return {sameProviderSession:true, noAuthorizations:true};
      });
      if (kind==='collision') {
        await run(label+'.no-conflicting-authorization',async()=>{
          const blocked=await guest.request.post(origin+'/__fixture/block/'+record.id+'/');
          assert.equal(blocked.status(),200);
          await complete(guest,'Complete sandbox checkout','**/#booking');
          await callback(guest,record.id);
          const st=await fixtureState();
          assert.equal(st.holds[0].intent||st.deposits[0].intent,false);
          return {noAuthorization:true};
        });
        continue;
      }
      let confirmationPath;
      const paid=await run(label+'.sandbox-authorization',async()=>{
        if (kind!=='complete') {
          await complete(guest,kind==='decline-once'?'Decline first authorization':'Decline stay after deposit','**/#booking');
          const st=await fixtureState();
          assert.equal(st.holds[0].intent,false);
          assert.equal(st.deposits[0].intent,kind==='partial-once');
          await callback(guest,record.id);
          await guest.goto(origin+'/payments/combined/success/?session_id='+sess.split('/').at(-2));
          await guest.waitForURL('**/payments/confirmation/**');
        } else await complete(guest,'Complete sandbox checkout','**/payments/confirmation/**');
        confirmationPath=new URL(guest.url()).pathname;
        const before=await fixtureState();
        hasHolds(before);
        report[label]={before};
        const messagesBefore=(await get(guest,'/__fixture/mail/')).messages.length;
        await callback(guest,record.id);
        await callback(guest,record.id);
        assert.deepEqual(await fixtureState(),before);
        assert.equal((await get(guest,'/__fixture/mail/')).messages.length,messagesBefore);
        return {separateAuthorizations:true, preservedQuoteAmounts:true, duplicateCallbackNoop:true, state:before.reservation};
      });
      if (!paid) continue;
      const openLines = [['Stay payment','Authorized (hold open)','$317.25 USD'],['Damage deposit','Authorized (hold open)','$200.00 USD']];
      const openTotal = ['Total currently authorized','$517.25 USD'];
      await run(label+'.guest-receipt',()=>receipt(guest,record.reference,label,'Reservation pending confirmation',openLines,openTotal));
      await run(label+'.reservation-confirmation-consistency',async()=>{
        const st=await fixtureState();
        const query=new URLSearchParams({slug,check_in:nextDay(61+i*7),check_out:nextDay(63+i*7),guests:'2'});
        const availability=await get(guest,'/api/public/stay-availability/?'+query);
        report[label].beforeManualConfirmationAvailability=availability.availability_status;
        assert.equal(st.reservation,'quoted');
        assert.equal(availability.availability_status,'confirmation_required');
        assert.equal(await guest.locator('#confirmation-title').innerText(),'Reservation pending confirmation');
        return {status:st.reservation,availability:availability.availability_status};
      });
      if (label==='tablet') await run(label+'.captured-stay-authorization',async()=>{
        await callback(guest,record.id,'capture');
        const st=await fixtureState();
        assert.deepEqual([st.holds[0].status,st.deposits[0].status],['captured','requires_capture']);
        return {stay:st.holds[0].status,deposit:st.deposits[0].status};
      });
      await verifyStaff(staff,record.reference,label);
      await run(label+'.manual-staff-confirmation',async()=>{
        await staff.goto(origin+'/admin/bookings/bookinginquiry/'+record.id+'/change/');
        await staff.locator('#id_status').selectOption('confirmed');
        await Promise.all([staff.waitForURL('**/admin/bookings/bookinginquiry/'),staff.locator('[name=_save]').click()]);
        const row=await fixtureState();
        assert.equal(row.reservation,'confirmed');
        const query=new URLSearchParams({slug,check_in:nextDay(61+i*7),check_out:nextDay(63+i*7),guests:'2'});
        assert.equal((await get(guest,'/api/public/stay-availability/?'+query)).availability_status,'unavailable');
        return {staffConfirmation:true,overlapUnavailable:true};
      });
      await run(label+'.confirmed-guest-receipt',async()=>{
        await guest.goto(origin+confirmationPath);
        const captured = label==='tablet';
        return receipt(guest,record.reference,label+'-confirmed','Reservation confirmed',
          captured ? [['Stay payment','Captured','$317.25 USD'],openLines[1]] : openLines,
          captured ? ['Total recorded as captured','$317.25 USD'] : openTotal);
      });
      await run(label+'.cancel-and-reconcile',async()=>{
        const state=await cancel(guest,record.id);
        report[label].afterCancel=state;
        assert.equal(state.reservation,'canceled');
        assert.equal(state.canceled,true);
        assert.deepEqual([state.holds[0].status,state.deposits[0].status],[label==='tablet'?'captured':'canceled','canceled']);
        return {stay:state.holds[0].status,deposit:state.deposits[0].status, reservation:state.reservation};
      });
      await run(label+'.canceled-guest-receipt',async()=>{
        await guest.goto(origin+confirmationPath);
        const captured = label==='tablet';
        return receipt(guest,record.reference,label+'-canceled','Reservation canceled',[
          ['Stay payment',captured?'Captured':'Authorization canceled or released','$317.25 USD'],
          ['Damage deposit','Authorization canceled or released','$200.00 USD'],
        ],captured?['Total recorded as captured','$317.25 USD']:null,
        ['Total currently authorized','$517.25 USD','refunded',...(!captured?['Total recorded as captured']:[])]);
      });
      await verifyStaff(staff,record.reference,label,true);
    }
  } finally {
    fs.writeFileSync(path.join(out,'paid.json'),JSON.stringify(report,null,2)+'\n');
    await browser.close();
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
